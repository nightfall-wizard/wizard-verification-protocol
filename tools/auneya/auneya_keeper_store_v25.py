#!/usr/bin/env python3
"""AUNEYA v2.5 persistent authenticated keeper retention.

Experimental non-value protocol research.
External trust pins must be obtained independently.
"""

import argparse
import os
import sqlite3
import subprocess
from pathlib import Path

import auneya_proof_v20 as proof
import auneya_catchup_v23 as catchup
import auneya_keeper_v24 as keeper


VERSION = "2.5"
FORMAT = "auneya-keeper-retention-report-v25"
MAX_BATCH = catchup.MAX_BATCH
MAX_DOCUMENT = proof.MAX_DOCUMENT


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_context(policy, pin, keeper_id):
    proof.validate_policy(policy, pin)
    proof.hash_field(keeper_id)


def bounded(value):
    raw = proof.canon(value)

    require(
        0 < len(raw) <= MAX_DOCUMENT,
        "Document size exceeded",
    )

    return raw


def decode_stored(raw):
    require(
        type(raw) is bytes,
        "Invalid stored document",
    )
    return proof.decode(raw)


def connect(path):
    db = catchup.connect(path)

    try:
        db.execute("PRAGMA foreign_keys=ON")

        if hasattr(db, "setlimit"):
            db.setlimit(
                sqlite3.SQLITE_LIMIT_LENGTH,
                2 * MAX_DOCUMENT + 16384,
            )

        return db

    except BaseException:
        db.close()
        raise


def report(pin, keeper_id, sequence, checkpoint,
           status, head=None, certificate=None):

    result = {
        "format": FORMAT,
        "research_version": VERSION,
        "status": status,
        "policy": pin,
        "keeper": keeper_id,
        "sequence": sequence,
        "checkpoint": checkpoint,
        "floor": catchup.floor_id(
            pin, sequence, checkpoint
        ),
        "persistent_local_retention": sequence > 0,
        "external_retention_proven": False,
        "physical_independence_proven": False,
        "freshness_proven": False,
        "evidence_truth_proven": False,
        "global_consensus_proven": False,
        "independent_audit_proven": False,
        "production_ready": False,
        "economic_activation": False,
    }

    if head is not None:
        result["head"] = head
        result["certificate"] = certificate

    return result


def initialize(path, policy, pin, keeper_id):

    validate_context(policy, pin, keeper_id)

    path = catchup.checked_db_path(
        path, existing=False
    )

    proof.write_new(path, b"")

    db = connect(path)

    try:
        db.execute("BEGIN IMMEDIATE")

        db.execute("""
            CREATE TABLE keeper_state (
                id INTEGER PRIMARY KEY CHECK(id=1),
                policy TEXT NOT NULL,
                keeper TEXT NOT NULL,
                sequence INTEGER NOT NULL
                    CHECK(sequence >= 0),
                checkpoint TEXT NOT NULL,
                head BLOB,
                certificate BLOB,

                CHECK(
                    (
                        sequence = 0
                        AND head IS NULL
                        AND certificate IS NULL
                    )
                    OR
                    (
                        sequence > 0
                        AND head IS NOT NULL
                        AND certificate IS NOT NULL
                    )
                )
            )
        """)

        db.execute(
            """
            INSERT INTO keeper_state
            VALUES (1, ?, ?, 0, ?, NULL, NULL)
            """,
            (pin, keeper_id, proof.ZERO),
        )

        db.commit()

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()

    directory_fd = os.open(
        path.parent,
        os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
    )

    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)

    return report(
        pin,
        keeper_id,
        0,
        proof.ZERO,
        "KEEPER_INITIALIZED",
    )


def read_state(
    db,
    policy,
    pin,
    keeper_id,
    expected_floor,
):
    proof.hash_field(expected_floor)

    rows = db.execute("""
        SELECT policy, keeper, sequence,
               checkpoint, head, certificate
        FROM keeper_state
        LIMIT 2
    """).fetchall()

    require(
        len(rows) == 1,
        "Invalid keeper database state",
    )

    stored_pin, stored_keeper, sequence, checkpoint, \
        head_raw, cert_raw = rows[0]

    require(
        stored_pin == pin
        and stored_keeper == keeper_id,
        "Keeper or policy identity mismatch",
    )

    catchup.validate_position(sequence, checkpoint)

    actual_floor = catchup.floor_id(
        pin, sequence, checkpoint
    )

    require(
        actual_floor == expected_floor,
        "External floor mismatch or rollback",
    )

    if sequence == 0:

        require(
            head_raw is None and cert_raw is None,
            "Invalid genesis state",
        )

        return sequence, checkpoint, None, None

    head = decode_stored(head_raw)
    certificate = decode_stored(cert_raw)

    verification = keeper.verify_head(
        head,
        certificate,
        policy,
        pin,
        keeper_id,
        expected_floor,
    )

    require(
        verification["sequence"] == sequence
        and verification["checkpoint"] == checkpoint,
        "Stored certificate state mismatch",
    )

    return sequence, checkpoint, head, certificate


def status(path, policy, pin, keeper_id,
           expected_floor):

    validate_context(policy, pin, keeper_id)

    db = connect(path)

    try:
        db.execute("BEGIN")

        sequence, checkpoint, head, certificate = (
            read_state(
                db,
                policy,
                pin,
                keeper_id,
                expected_floor,
            )
        )

        result = report(
            pin,
            keeper_id,
            sequence,
            checkpoint,
            "KEEPER_RETENTION_VERIFIED",
            head,
            certificate,
        )

        db.commit()

        return result

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()


def advance(
    path,
    policy,
    pin,
    keeper_id,
    expected_floor,
    target_floor,
    certificates,
    signed_head,
):
    validate_context(policy, pin, keeper_id)

    proof.hash_field(expected_floor)
    proof.hash_field(target_floor)

    require(
        expected_floor != target_floor,
        "Target must advance keeper state",
    )

    require(
        type(certificates) is list
        and 1 <= len(certificates) <= MAX_BATCH,
        "Invalid certificate batch size",
    )

    bounded(signed_head)

    for certificate in certificates:
        bounded(certificate)

    # Authenticate the proposed final head before
    # acquiring the SQLite write lock.

    target = certificates[-1]

    verified_head = keeper.verify_head(
        signed_head,
        target,
        policy,
        pin,
        keeper_id,
        target_floor,
    )

    head_raw = bounded(signed_head)
    cert_raw = bounded(target)

    db = connect(path)

    try:
        db.execute("BEGIN IMMEDIATE")

        old_sequence, old_checkpoint, _, _ = (
            read_state(
                db,
                policy,
                pin,
                keeper_id,
                expected_floor,
            )
        )

        sequence, checkpoint, verified = (
            catchup.verify_batch(
                policy,
                pin,
                old_sequence,
                old_checkpoint,
                certificates,
                target_floor,
            )
        )

        require(
            sequence == verified_head["sequence"]
            and checkpoint
                == verified_head["checkpoint"],
            "Keeper head does not match verified chain",
        )

        result = db.execute(
            """
            UPDATE keeper_state
            SET sequence=?,
                checkpoint=?,
                head=?,
                certificate=?
            WHERE id=1
              AND policy=?
              AND keeper=?
              AND sequence=?
              AND checkpoint=?
            """,
            (
                sequence,
                checkpoint,
                head_raw,
                cert_raw,
                pin,
                keeper_id,
                old_sequence,
                old_checkpoint,
            ),
        )

        require(
            result.rowcount == 1,
            "Atomic keeper transition failed",
        )

        output = report(
            pin,
            keeper_id,
            sequence,
            checkpoint,
            "KEEPER_HEAD_RETAINED",
            signed_head,
            target,
        )

        output["previous_floor"] = expected_floor
        output["accepted_certificates"] = len(verified)

        db.commit()

        return output

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--version",
        action="version",
        version="AUNEYA " + VERSION,
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    for name in ("init", "status", "advance"):

        command = commands.add_parser(name)

        for option in (
            "db",
            "policy",
            "pin",
            "keeper",
        ):
            command.add_argument(
                "--" + option,
                required=True,
            )

        if name != "init":
            command.add_argument(
                "--expected-floor",
                required=True,
            )

        if name == "advance":

            command.add_argument(
                "--target-floor",
                required=True,
            )

            command.add_argument(
                "--head",
                required=True,
            )

            command.add_argument(
                "certificates",
                nargs="+",
            )

    args = parser.parse_args()

    try:
        policy = catchup.load_document(args.policy)

        common = (
            args.db,
            policy,
            args.pin,
            args.keeper,
        )

        if args.command == "init":

            result = initialize(*common)

        elif args.command == "status":

            result = status(
                *common,
                args.expected_floor,
            )

        else:

            require(
                1 <= len(args.certificates)
                <= MAX_BATCH,
                "Invalid certificate batch size",
            )

            certificates = [
                catchup.load_document(path)
                for path in args.certificates
            ]

            result = advance(
                *common,
                args.expected_floor,
                args.target_floor,
                certificates,
                catchup.load_document(args.head),
            )

        proof.output(result)

    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        RecursionError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ) as exc:

        parser.exit(
            1,
            "REJECTED: " + str(exc) + "\n",
        )


if __name__ == "__main__":
    main()
