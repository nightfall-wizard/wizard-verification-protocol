"""Bounded transactional offline transport queue."""

import hashlib
import os
import sqlite3

from contextlib import contextmanager
from pathlib import Path

import auneya_catchup_v23 as c
import auneya_wire_framing_v212 as wire

VERSION = "2.14.0"
MAX_ENTRIES = 128
MAX_BYTES = 32 * 1024 * 1024
MAX_DB_BYTES = 64 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(raw):
    return hashlib.sha256(
        b"AUNEYA-OUTBOX-V214\x00" + raw
    ).hexdigest()


def configure(db):
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA trusted_schema=OFF")

    page_size = db.execute(
        "PRAGMA page_size"
    ).fetchone()[0]

    db.execute(
        "PRAGMA max_page_count="
        + str(MAX_DB_BYTES // page_size)
    )


def initialize(path):
    path = c.checked_db_path(path, existing=False)

    fd = os.open(
        path, os.O_CREAT | os.O_EXCL |
        os.O_WRONLY | os.O_NOFOLLOW, 0o600
    )

    os.close(fd)

    db = sqlite3.connect(str(path))

    try:
        configure(db)

        db.executescript("""
            CREATE TABLE queue(
                seq INTEGER PRIMARY KEY,
                id TEXT NOT NULL UNIQUE,
                frame BLOB NOT NULL
            );
            PRAGMA user_version=214;
        """)

        db.commit()
    finally:
        db.close()


@contextmanager
def transaction(path):
    db = c.connect(path)

    try:
        configure(db)

        require(
            db.execute("PRAGMA user_version").fetchone()[0] == 214,
            "Invalid outbox database"
        )

        db.execute("BEGIN IMMEDIATE")

        yield db

        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def put(path, raw):
    wire.decode(raw)
    item = identity(raw)

    with transaction(path) as db:
        prior = db.execute(
            "SELECT frame FROM queue WHERE id=?",
            (item,)
        ).fetchone()

        if prior is not None:
            require(prior[0] == raw, "Outbox integrity error")
            return item

        count, used = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(length(frame)),0)"
            " FROM queue"
        ).fetchone()

        require(
            count < MAX_ENTRIES
            and used + len(raw) <= MAX_BYTES,
            "Outbox capacity exceeded"
        )

        db.execute(
            "INSERT INTO queue(id,frame) VALUES(?,?)",
            (item, raw)
        )

    return item


def get(path, item):
    with transaction(path) as db:
        row = db.execute(
            "SELECT frame FROM queue WHERE id=?",
            (item,)
        ).fetchone()

        require(row is not None, "Unknown outbox item")

        raw = row[0]

        require(
            identity(raw) == item,
            "Outbox data integrity failure"
        )

        wire.decode(raw)

        return raw


def peek(path):
    with transaction(path) as db:
        row = db.execute(
            "SELECT id,frame FROM queue ORDER BY seq LIMIT 1"
        ).fetchone()

        if row is None:
            return None

        require(
            identity(row[1]) == row[0],
            "Outbox integrity failure"
        )

        wire.decode(row[1])

        return row


def acknowledge(path, item):
    # This is a trusted application operation.
    # An unverified remote ACK must never invoke it.
    with transaction(path) as db:
        result = db.execute(
            "DELETE FROM queue WHERE id=?",
            (item,)
        )

        require(
            result.rowcount == 1,
            "Unknown or already acknowledged item"
        )
