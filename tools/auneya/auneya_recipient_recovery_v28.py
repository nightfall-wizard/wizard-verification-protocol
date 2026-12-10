#!/usr/bin/env python3
"""AUNEYA v2.8.0 authenticated recipient recovery."""

import argparse
import contextlib
import os
import secrets
import sqlite3
import subprocess
import sys

import auneya_catchup_v23 as recipient
import auneya_keeper_challenge_v26 as challenge
import auneya_keeper_quorum_v27 as quorum
import auneya_proof_v20 as proof


VERSION = "2.8.0"

MAX_PENDING = 128

require = quorum.require
hex256 = quorum.hex256
canonical = quorum.canonical


@contextlib.contextmanager
def transaction(path):
    db = recipient.connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize_schema(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS recovery_v28_clock (
            id INTEGER PRIMARY KEY CHECK(id=1),
            highwater INTEGER NOT NULL
                CHECK(highwater>=0)
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS recovery_v28_challenges (
            nonce TEXT PRIMARY KEY NOT NULL,
            document BLOB NOT NULL,
            expected_floor TEXT NOT NULL,
            target_floor TEXT NOT NULL,
            expires INTEGER NOT NULL,
            consumed INTEGER NOT NULL DEFAULT 0
                CHECK(consumed IN (0,1))
        )
    """)

    db.execute("""
        INSERT OR IGNORE INTO recovery_v28_clock
        VALUES(1,0)
    """)


def checked_clock(db):
    now = challenge.clock_now()

    row = db.execute("""
        SELECT highwater
        FROM recovery_v28_clock
        WHERE id=1
    """).fetchone()

    require(row is not None, "Missing recovery clock")

    require(
        type(row[0]) is int and 0 <= row[0] <= now,
        "Recovery clock rollback detected",
    )

    return now


def update_clock(db, now):
    result = db.execute("""
        UPDATE recovery_v28_clock
        SET highwater=?
        WHERE id=1
    """, (now,))

    require(result.rowcount == 1, "Clock update failed")


def validate_context(policy, policy_pin, roster, quorum_pin):
    proof.validate_policy(policy, policy_pin)
    quorum.verify_roster(roster, quorum_pin)

    require(
        roster["policy"] == policy_pin,
        "Keeper roster uses another certificate policy",
    )


def current_position(db, policy_pin, expected_floor):
    hex256(expected_floor)

    sequence, checkpoint = recipient.read_position(
        db, policy_pin
    )

    actual = recipient.floor_id(
        policy_pin, sequence, checkpoint
    )

    require(
        actual == expected_floor,
        "External recipient floor mismatch or rollback",
    )

    return sequence, checkpoint


def issue(
    path,
    policy,
    policy_pin,
    roster,
    quorum_pin,
    expected_floor,
    target_floor,
    ttl=120,
):
    validate_context(
        policy, policy_pin, roster, quorum_pin
    )

    hex256(target_floor)

    require(
        expected_floor != target_floor,
        "Recovery must advance recipient state",
    )

    require(
        type(ttl) is int
        and 1 <= ttl <= challenge.MAX_TTL,
        "Invalid recovery challenge TTL",
    )

    with transaction(path) as db:
        current_position(
            db, policy_pin, expected_floor
        )

        initialize_schema(db)

        now = checked_clock(db)

        db.execute("""
            DELETE FROM recovery_v28_challenges
            WHERE expires<=?
        """, (now,))

        count = db.execute("""
            SELECT COUNT(*)
            FROM recovery_v28_challenges
        """).fetchone()[0]

        require(
            count < MAX_PENDING,
            "Recovery challenge budget exhausted",
        )

        group = {
            "format": quorum.CHALLENGE_FORMAT,
            "nonce": secrets.token_hex(32),
            "quorum": quorum_pin,
            "policy": policy_pin,
            "floor": target_floor,
            "issued": now,
            "expires": now + ttl,
        }

        quorum.validate_group(
            group, roster, quorum_pin, now
        )

        db.execute("""
            INSERT INTO recovery_v28_challenges
            VALUES(?,?,?,?,?,0)
        """, (
            group["nonce"],
            canonical(group),
            expected_floor,
            target_floor,
            group["expires"],
        ))

        update_clock(db, now)

    return group


def recover(
    path,
    policy,
    policy_pin,
    roster,
    quorum_pin,
    expected_floor,
    target_floor,
    nonce,
    responses,
    certificates,
    *,
    expected_group=None,
):
    validate_context(
        policy, policy_pin, roster, quorum_pin
    )

    hex256(nonce)
    hex256(expected_floor)
    hex256(target_floor)

    require(
        expected_floor != target_floor,
        "Recovery must advance recipient state",
    )

    with transaction(path) as db:
        now = checked_clock(db)

        row = db.execute("""
            SELECT document,expected_floor,target_floor,
                   expires,consumed
            FROM recovery_v28_challenges
            WHERE nonce=?
        """, (nonce,)).fetchone()

        require(row is not None, "Unknown recovery nonce")

        require(row[4] == 0, "Recovery replay rejected")

        require(
            row[1] == expected_floor
            and row[2] == target_floor,
            "Recovery authorization context mismatch",
        )

        require(now < row[3], "Recovery expired")

        old_sequence, old_checkpoint = current_position(
            db, policy_pin, expected_floor
        )

        group = challenge.decode(
            row[0], quorum.MAX_GROUP
        )

        if expected_group is not None:
            require(
                canonical(expected_group) == canonical(group),
                "Portable bundle challenge mismatch",
            )

        quorum.validate_group(
            group, roster, quorum_pin, now
        )

        require(
            group["nonce"] == nonce
            and group["floor"] == target_floor
            and group["expires"] == row[3],
            "Recovery challenge commitment mismatch",
        )

        quorum_report = quorum.verify_bundle(
            group,
            roster,
            quorum_pin,
            policy,
            responses,
            now,
        )

        require(
            quorum_report["status"]
            == "KEEPER_QUORUM_VERIFIED",
            "Keeper quorum not verified",
        )

        sequence, checkpoint, verified = (
            recipient.verify_batch(
                policy,
                policy_pin,
                old_sequence,
                old_checkpoint,
                certificates,
                target_floor,
            )
        )

        require(
            sequence > old_sequence,
            "Non-advancing recovery",
        )

        require(
            quorum_report["sequence"] == sequence
            and quorum_report["checkpoint"] == checkpoint
            and quorum_report["floor"] == target_floor,
            "Keeper and recipient evidence disagree",
        )

        final_now = challenge.clock_now()

        require(
            final_now >= now,
            "Clock rollback during recovery",
        )

        quorum.validate_group(
            group, roster, quorum_pin, final_now
        )

        changed = db.execute("""
            UPDATE recipient
            SET sequence=?,checkpoint=?
            WHERE id=1 AND policy=?
              AND sequence=? AND checkpoint=?
        """, (
            sequence,
            checkpoint,
            policy_pin,
            old_sequence,
            old_checkpoint,
        ))

        require(
            changed.rowcount == 1,
            "Concurrent recipient state change",
        )

        consumed = db.execute("""
            UPDATE recovery_v28_challenges
            SET consumed=1
            WHERE nonce=? AND consumed=0
        """, (nonce,))

        require(
            consumed.rowcount == 1,
            "Atomic challenge consumption failed",
        )

        update_clock(db, final_now)

        report = {
            "format": "auneya-recipient-recovery-v28",
            "version": VERSION,
            "status": "RECIPIENT_RECOVERY_COMMITTED",
            "nonce": nonce,
            "policy": policy_pin,
            "quorum_policy": quorum_pin,
            "previous_floor": expected_floor,
            "floor": target_floor,
            "sequence": sequence,
            "checkpoint": checkpoint,
            "verified_checkpoints": verified,
            "verified_keepers":
                quorum_report["verified_keepers"],
            "accepted_certificates": len(verified),
            "challenge_consumed": True,
            "atomic_commit": True,
            "external_retention_proven": False,
            "physical_independence_proven": False,
            "global_consensus_proven": False,
            "trusted_global_time_proven": False,
            "evidence_truth_proven": False,
            "independent_audit_proven": False,
            "production_network_ready": False,
            "economic_activation": False,
        }

    return report


def main():
    os.umask(0o077)

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--version",
        action="version",
        version="AUNEYA " + VERSION,
    )

    commands = parser.add_subparsers(
        dest="command", required=True
    )

    for command in ("issue", "recover"):
        sub = commands.add_parser(command)

        for name in (
            "db",
            "policy",
            "policy-pin",
            "roster",
            "quorum-pin",
            "expected-floor",
            "target-floor",
        ):
            sub.add_argument(
                "--" + name, required=True
            )

        if command == "issue":
            sub.add_argument(
                "--ttl", type=int, default=120
            )
        else:
            sub.add_argument("--nonce", required=True)
            sub.add_argument("--bundle", required=True)
            sub.add_argument(
                "certificates", nargs="+"
            )

    args = parser.parse_args()

    try:
        policy = recipient.load_document(args.policy)
        roster = quorum.load_roster(args.roster)

        common = (
            args.db,
            policy,
            args.policy_pin,
            roster,
            args.quorum_pin,
            args.expected_floor,
            args.target_floor,
        )

        if args.command == "issue":
            output = issue(*common, ttl=args.ttl)
        else:
            require(
                1 <= len(args.certificates)
                <= recipient.MAX_BATCH,
                "Invalid certificate count",
            )

            responses = challenge.load_document(
                args.bundle, quorum.MAX_BUNDLE
            )

            certificates = [
                recipient.load_document(p)
                for p in args.certificates
            ]

            output = recover(
                *common,
                args.nonce,
                responses,
                certificates,
            )

        sys.stdout.buffer.write(
            canonical(output) + b"\n"
        )

        return 0

    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
        RecursionError,
        OverflowError,
    ) as exc:
        print(
            "RECOVERY REJECTED: " + str(exc),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
