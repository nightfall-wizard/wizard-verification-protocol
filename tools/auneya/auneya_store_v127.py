#!/usr/bin/env python3
"""Transactional challenge and high-water admission."""

import argparse
import os
import secrets
import sqlite3
import stat

from contextlib import contextmanager, closing
from pathlib import Path

import auneya_anchor_v126 as a

MAX_ROWS = 20000
MAX_DB = 32 * 1024 * 1024


def check_db(path):
    path = Path(path).absolute()
    a.private_dir(path.parent)

    info = path.lstat()

    a.need(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.getuid()
        and info.st_nlink == 1
        and info.st_mode & 0o077 == 0
        and 0 < info.st_size <= MAX_DB,
        "Unsafe database",
    )

    return path


def initialize(path):
    path = Path(path).absolute()

    path.parent.mkdir(
        mode=0o700,
        parents=True,
        exist_ok=True,
    )

    a.private_dir(path.parent)
    a.write_new(path, b"")

    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=DELETE")
        db.execute("PRAGMA synchronous=FULL")

        db.executescript("""
        BEGIN IMMEDIATE;

        CREATE TABLE challenges(
            nonce TEXT PRIMARY KEY,
            scope TEXT NOT NULL,
            evidence TEXT
        );

        CREATE TABLE floors(
            identity TEXT PRIMARY KEY,
            sequence TEXT NOT NULL,
            anchor TEXT NOT NULL,
            floor TEXT NOT NULL
        );

        PRAGMA user_version=127;
        COMMIT;
        """)

    check_db(path)

    return snapshot(path)


@contextmanager
def transaction(path):
    path = check_db(path)

    with closing(
        sqlite3.connect(path, timeout=15)
    ) as db:

        a.need(
            db.execute(
                "PRAGMA user_version"
            ).fetchone()[0] == 127,
            "Unexpected store version",
        )

        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA synchronous=FULL")

        page_size = db.execute(
            "PRAGMA page_size"
        ).fetchone()[0]

        db.execute(
            "PRAGMA max_page_count="
            + str(MAX_DB // page_size)
        )

        db.execute("BEGIN IMMEDIATE")

        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise


def state(db):
    result = {
        "format": "auneya-store-v1.27",
    }

    for table, order in (
        ("challenges", "nonce"),
        ("floors", "identity"),
    ):
        rows = db.execute(
            f"SELECT * FROM {table} "
            f"ORDER BY {order} "
            f"LIMIT {MAX_ROWS + 1}"
        ).fetchall()

        a.need(
            len(rows) <= MAX_ROWS,
            "Store capacity exceeded",
        )

        result[table] = rows

    return a.sha(a.canon(result))


def check_expected(db, expected):
    if expected is not None:
        a.hexstr(expected)
        a.equal(state(db), expected)


def snapshot(path, expected=None):
    with transaction(path) as db:
        check_expected(db, expected)

        return {
            "status": "STORE_SNAPSHOT",
            "state_sha256": state(db),
            **a.BOUNDARIES,
        }


def challenge(path, scope, expected=None):
    a.hexstr(scope)

    with transaction(path) as db:
        check_expected(db, expected)

        count = db.execute(
            "SELECT count(*) FROM challenges"
        ).fetchone()[0]

        a.need(
            count < MAX_ROWS,
            "Challenge capacity reached",
        )

        nonce = secrets.token_hex(32)

        db.execute(
            "INSERT INTO challenges "
            "VALUES(?,?,NULL)",
            (nonce, scope),
        )

        return {
            "challenge": nonce,
            "state_sha256": state(db),
        }


def decimal(value):
    a.need(
        type(value) is str
        and value.isascii()
        and value.isdecimal()
        and 0 < len(value) <= 20,
        "Invalid sequence",
    )

    number = int(value)

    a.need(
        str(number) == value
        and 0 <= number < 2**64,
        "Sequence outside uint64",
    )

    return number


def consume_verified(
    path, scope, body, evidence, expected=None
):
    """Internal admission after cryptographic verification."""

    a.hexstr(scope)
    a.hexstr(evidence)

    nonce = a.hexstr(body["challenge"])

    old = decimal(body["old_sequence"])
    new = decimal(body["new_sequence"])

    a.need(
        new == old + 1,
        "Non-contiguous recovery",
    )

    for name in (
        "old_anchor_sha256",
        "new_anchor_sha256",
        "old_floor_sha256",
        "new_floor_sha256",
        "trust_sha256",
        "recipient_pin",
    ):
        a.hexstr(body[name])

    identity = a.sha(a.canon([
        body["chain_id"],
        body["trust_sha256"],
        body["recipient_pin"],
    ]))

    with transaction(path) as db:
        check_expected(db, expected)

        row = db.execute(
            "SELECT scope,evidence "
            "FROM challenges WHERE nonce=?",
            (nonce,),
        ).fetchone()

        a.need(
            row == (scope, None),
            "Unknown, wrong-scope or consumed challenge",
        )

        floor = db.execute(
            "SELECT sequence,anchor,floor "
            "FROM floors WHERE identity=?",
            (identity,),
        ).fetchone()

        if floor is not None:
            a.need(
                floor == (
                    str(old),
                    body["old_anchor_sha256"],
                    body["old_floor_sha256"],
                ),
                "Stale, conflicting or skipped high-water state",
            )

        db.execute(
            "INSERT INTO floors VALUES(?,?,?,?) "
            "ON CONFLICT(identity) DO UPDATE SET "
            "sequence=excluded.sequence,"
            "anchor=excluded.anchor,"
            "floor=excluded.floor",
            (
                identity,
                str(new),
                body["new_anchor_sha256"],
                body["new_floor_sha256"],
            ),
        )

        updated = db.execute(
            "UPDATE challenges SET evidence=? "
            "WHERE nonce=? AND evidence IS NULL",
            (evidence, nonce),
        )

        a.need(
            updated.rowcount == 1,
            "Challenge consumption failed",
        )

        return {
            "status": "ADMITTED",
            "challenge": nonce,
            "sequence": str(new),
            "evidence_sha256": evidence,
            "state_sha256": state(db),
            **a.BOUNDARIES,
        }


def admit(path, cfg, nonce, raw, expected=None):
    body = a.verify(cfg, nonce, raw)

    return consume_verified(
        path,
        a.scope(cfg),
        body,
        a.sha(raw),
        expected,
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    sub = parser.add_subparsers(
        dest="command", required=True
    )

    sub.add_parser("init").add_argument("db")

    p = sub.add_parser("snapshot")
    p.add_argument("db")
    p.add_argument("--expected-state")

    p = sub.add_parser("challenge")
    p.add_argument("db")
    p.add_argument("config")
    p.add_argument("--expected-state")

    p = sub.add_parser("admit")
    for name in (
        "db", "config", "challenge", "receipt",
    ):
        p.add_argument(name)

    p.add_argument("--expected-state")

    args = parser.parse_args()

    if args.command == "init":
        return initialize(args.db)

    if args.command == "snapshot":
        return snapshot(
            args.db, args.expected_state
        )

    cfg = a.load_config(args.config)

    if args.command == "challenge":
        return challenge(
            args.db,
            a.scope(cfg),
            args.expected_state,
        )

    return admit(
        args.db,
        cfg,
        args.challenge,
        a.read(args.receipt, a.MAX_RECEIPT),
        args.expected_state,
    )


if __name__ == "__main__":
    a.cli(main)
