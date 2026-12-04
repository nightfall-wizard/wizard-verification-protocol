#!/usr/bin/env python3
"""AUNEYA v2.3: bounded persistent recipient catch-up.

Experimental non-value research.
No independent-device or production-security claim.
"""

import argparse
import os
import sqlite3
import stat
import subprocess
import sys
from pathlib import Path

import auneya_proof_v20 as proof


VERSION = "2.3"
MAX_BATCH = 8
DOMAIN = "AUNEYA-RECIPIENT-FLOOR-V23"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_position(sequence, checkpoint):
    require(
        type(sequence) is int
        and 0 <= sequence <= proof.MAX_SEQUENCE,
        "Invalid sequence",
    )
    proof.hash_field(checkpoint)
    require(
        (sequence == 0) == (checkpoint == proof.ZERO),
        "Invalid checkpoint position",
    )


def floor_id(pin, sequence, checkpoint):
    proof.hash_field(pin)
    validate_position(sequence, checkpoint)

    return proof.digest(
        DOMAIN,
        {
            "policy": pin,
            "sequence": sequence,
            "checkpoint": checkpoint,
        },
    )


def load_document(path):
    flags = (
        os.O_RDONLY
        | os.O_NONBLOCK
        | getattr(os, "O_NOFOLLOW", 0)
    )

    fd = os.open(path, flags)

    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())

        require(
            stat.S_ISREG(info.st_mode),
            "Only regular files are accepted",
        )

        require(
            0 < info.st_size <= proof.MAX_DOCUMENT,
            "Document size exceeded",
        )

        raw = stream.read(proof.MAX_DOCUMENT + 1)

        require(
            len(raw) == info.st_size,
            "Document changed during read",
        )

    return proof.decode(raw)


def checked_db_path(path, existing=True):
    path = Path(os.path.abspath(path))

    parent = path.parent.lstat()

    require(
        stat.S_ISDIR(parent.st_mode),
        "Database parent must be a directory",
    )

    require(
        parent.st_uid == os.getuid()
        and parent.st_mode & 0o077 == 0,
        "Database directory must be private",
    )

    if existing:
        info = path.lstat()

        require(
            stat.S_ISREG(info.st_mode),
            "Database must be a regular file",
        )

        require(
            info.st_uid == os.getuid()
            and info.st_mode & 0o077 == 0
            and info.st_nlink == 1,
            "Database must be private and unlinked",
        )

    return path


def connect(path):
    path = checked_db_path(path)

    db = sqlite3.connect(
        path.as_uri() + "?mode=rw",
        uri=True,
        timeout=30,
        isolation_level=None,
    )

    try:
        db.execute("PRAGMA busy_timeout=30000")
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA trusted_schema=OFF")
        return db

    except BaseException:
        db.close()
        raise


def report(pin, sequence, checkpoint, status):
    return {
        "format": "auneya-recipient-report-v23",
        "research_version": VERSION,
        "status": status,
        "policy": pin,
        "sequence": sequence,
        "checkpoint": checkpoint,
        "floor": floor_id(
            pin, sequence, checkpoint
        ),
        "physical_independence_proven": False,
        "external_retention_proven": False,
        "evidence_truth_proven": False,
        "global_consensus_proven": False,
        "independent_audit_proven": False,
        "economic_activation": False,
    }


def initialize(path, policy, pin):
    proof.validate_policy(policy, pin)

    path = checked_db_path(
        path, existing=False
    )

    proof.write_new(path, b"")

    db = connect(path)

    try:
        db.execute("BEGIN IMMEDIATE")

        db.execute(
            """
            CREATE TABLE recipient (
                id INTEGER PRIMARY KEY CHECK(id=1),
                policy TEXT NOT NULL,
                sequence INTEGER NOT NULL
                    CHECK(sequence >= 0),
                checkpoint TEXT NOT NULL
            )
            """
        )

        db.execute(
            "INSERT INTO recipient VALUES (1, ?, 0, ?)",
            (pin, proof.ZERO),
        )

        db.commit()

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()

    directory_fd = os.open(
        path.parent,
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0),
    )

    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)

    return report(
        pin, 0, proof.ZERO,
        "RECIPIENT_INITIALIZED",
    )


def read_position(db, pin):
    rows = db.execute(
        """
        SELECT policy, sequence, checkpoint
        FROM recipient
        """
    ).fetchall()

    require(
        len(rows) == 1,
        "Invalid recipient state",
    )

    stored_pin, sequence, checkpoint = rows[0]

    require(
        stored_pin == pin,
        "Recipient policy mismatch",
    )

    validate_position(sequence, checkpoint)

    return sequence, checkpoint


def status(path, policy, pin):
    proof.validate_policy(policy, pin)

    db = connect(path)

    try:
        sequence, checkpoint = read_position(
            db, pin
        )

        return report(
            pin,
            sequence,
            checkpoint,
            "LOCAL_STATE_ONLY",
        )

    finally:
        db.close()


def verify_batch(
    policy,
    pin,
    sequence,
    checkpoint,
    certificates,
    target_floor,
):
    proof.validate_policy(policy, pin)
    proof.hash_field(target_floor)

    validate_position(sequence, checkpoint)

    require(
        type(certificates) is list
        and 1 <= len(certificates) <= MAX_BATCH,
        "Invalid certificate batch size",
    )

    verified = []

    for certificate in certificates:
        require(
            len(proof.canon(certificate))
            <= proof.MAX_DOCUMENT,
            "Certificate size exceeded",
        )

        result = proof.verify_certificate(
            certificate,
            policy,
            pin,
        )

        require(
            result["sequence"] == sequence + 1,
            "Replay, fork or sequence gap",
        )

        require(
            certificate["statement"]["previous"]
            == checkpoint,
            "Checkpoint predecessor mismatch",
        )

        sequence = result["sequence"]
        checkpoint = result["checkpoint"]

        verified.append(checkpoint)

    require(
        floor_id(pin, sequence, checkpoint)
        == target_floor,
        "External target floor mismatch",
    )

    return sequence, checkpoint, verified


def admit(
    path,
    policy,
    pin,
    expected_floor,
    target_floor,
    certificates,
):
    proof.validate_policy(policy, pin)
    proof.hash_field(expected_floor)
    proof.hash_field(target_floor)

    require(
        expected_floor != target_floor,
        "Target must advance the recipient state",
    )

    db = connect(path)

    try:
        db.execute("BEGIN")

        old_sequence, old_checkpoint = (
            read_position(db, pin)
        )

        require(
            floor_id(
                pin,
                old_sequence,
                old_checkpoint,
            ) == expected_floor,
            "External floor mismatch or rollback",
        )

        db.commit()

        sequence, checkpoint, verified = (
            verify_batch(
                policy,
                pin,
                old_sequence,
                old_checkpoint,
                certificates,
                target_floor,
            )
        )

        db.execute("BEGIN IMMEDIATE")

        current = read_position(db, pin)

        require(
            current == (
                old_sequence,
                old_checkpoint,
            ),
            "Concurrent recipient state change",
        )

        result = db.execute(
            """
            UPDATE recipient
            SET sequence=?, checkpoint=?
            WHERE id=1
              AND policy=?
              AND sequence=?
              AND checkpoint=?
            """,
            (
                sequence,
                checkpoint,
                pin,
                old_sequence,
                old_checkpoint,
            ),
        )

        require(
            result.rowcount == 1,
            "Atomic state transition failed",
        )

        db.commit()

        output = report(
            pin,
            sequence,
            checkpoint,
            "QUORUM_BATCH_ADMITTED",
        )

        output["previous_floor"] = expected_floor
        output["accepted_certificates"] = len(
            verified
        )
        output["verified_checkpoints"] = verified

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

    for command in (
        "init", "status", "admit"
    ):
        sub = commands.add_parser(command)

        sub.add_argument(
            "--db", required=True
        )
        sub.add_argument(
            "--policy", required=True
        )
        sub.add_argument(
            "--pin", required=True
        )

        if command == "admit":
            sub.add_argument(
                "--expected-floor",
                required=True,
            )
            sub.add_argument(
                "--target-floor",
                required=True,
            )
            sub.add_argument(
                "certificates",
                nargs="+",
            )

    sub = commands.add_parser("floor")
    sub.add_argument(
        "--pin", required=True
    )
    sub.add_argument(
        "--sequence",
        type=int,
        required=True,
    )
    sub.add_argument(
        "--checkpoint",
        required=True,
    )

    args = parser.parse_args()

    if args.command == "floor":
        result = {
            "floor": floor_id(
                args.pin,
                args.sequence,
                args.checkpoint,
            )
        }

    else:
        policy = load_document(
            args.policy
        )

        if args.command == "init":
            result = initialize(
                args.db,
                policy,
                args.pin,
            )

        elif args.command == "status":
            result = status(
                args.db,
                policy,
                args.pin,
            )

        else:
            require(
                1 <= len(args.certificates)
                <= MAX_BATCH,
                "Invalid certificate batch size",
            )

            certificates = [
                load_document(path)
                for path in args.certificates
            ]

            result = admit(
                args.db,
                policy,
                args.pin,
                args.expected_floor,
                args.target_floor,
                certificates,
            )

    proof.output(result)


if __name__ == "__main__":
    try:
        main()

    except (
        ValueError,
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
        TypeError,
        KeyError,
        RecursionError,
    ) as exc:
        print(
            "FAIL CLOSED: " + str(exc),
            file=sys.stderr,
        )
        sys.exit(1)
