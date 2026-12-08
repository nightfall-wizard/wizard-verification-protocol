#!/usr/bin/env python3
"""AUNEYA v2.6.0 authenticated keeper challenge protocol."""

import argparse
import contextlib
import json
import os
import re
import secrets
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time

from pathlib import Path

import auneya_proof_v20 as proof
import auneya_catchup_v23 as catchup
import auneya_keeper_v24 as keeper
import auneya_keeper_store_v25 as store

VERSION = "2.6.0"

CHALLENGE_FORMAT = "auneya-keeper-challenge-v26"
RESPONSE_FORMAT = "auneya-keeper-response-v26"
DOMAIN = b"AUNEYA-KEEPER-RESPONSE-V26\x00"

MAX_TTL = 300
MAX_PENDING = 1024
MAX_CHALLENGE = 4096
MAX_RESPONSE = 2 * proof.MAX_DOCUMENT + 16384

HEX256 = re.compile(r"[0-9a-f]{64}")
HEX512 = re.compile(r"[0-9a-f]{128}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def hex256(value):
    require(
        type(value) is str and HEX256.fullmatch(value),
        "Expected canonical 256-bit hex value",
    )
    return value


def exact(value, fields):
    require(
        type(value) is dict and set(value) == set(fields),
        "Unexpected or missing fields",
    )


def canonical(value):
    return proof.canon(value)


def clock_now():
    return int(time.time())


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON member")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Non-finite JSON number")


def decode(raw, limit):
    require(len(raw) <= limit, "Document too large")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=unique_pairs,
        parse_constant=reject_constant,
    )


def load_document(path, limit):
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    fd = os.open(path, flags)

    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        require(
            stat.S_ISREG(info.st_mode),
            "Input must be a regular file",
        )
        require(info.st_size <= limit, "Input too large")
        raw = stream.read(limit + 1)

    return decode(raw, limit)


def private_path(path, directory=False):
    path = Path(path)
    info = path.lstat()

    valid_type = (
        stat.S_ISDIR(info.st_mode)
        if directory
        else stat.S_ISREG(info.st_mode)
    )

    require(valid_type, "Invalid private path type")
    require(info.st_uid == os.getuid(), "Wrong path owner")
    require(info.st_mode & 0o077 == 0, "Insecure permissions")

    if not directory:
        require(info.st_nlink == 1, "Hard-linked private file")

    return path


def validate_challenge(challenge, now):
    exact(
        challenge,
        (
            "format",
            "nonce",
            "policy",
            "keeper",
            "floor",
            "issued",
            "expires",
        ),
    )

    require(
        challenge["format"] == CHALLENGE_FORMAT,
        "Unsupported challenge format",
    )

    for field in ("nonce", "policy", "keeper", "floor"):
        hex256(challenge[field])

    issued = challenge["issued"]
    expires = challenge["expires"]

    require(
        type(issued) is int and type(expires) is int,
        "Invalid time fields",
    )

    require(0 <= issued < expires, "Invalid time interval")
    require(expires - issued <= MAX_TTL, "TTL exceeds limit")
    require(issued <= now < expires, "Expired or future challenge")

    require(
        len(canonical(challenge)) <= MAX_CHALLENGE,
        "Challenge exceeds size budget",
    )

    return challenge


def initialize_journal(path):
    path = Path(path).absolute()
    private_path(path.parent, directory=True)

    fd = os.open(
        path,
        os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
        0o600,
    )
    os.close(fd)

    db = sqlite3.connect(str(path), timeout=10)

    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA journal_mode=DELETE")

        db.executescript(
            """
            CREATE TABLE metadata(
                id INTEGER PRIMARY KEY CHECK(id=1),
                version INTEGER NOT NULL,
                highwater INTEGER NOT NULL
            );

            INSERT INTO metadata VALUES(1, 26, 0);

            CREATE TABLE challenges(
                nonce TEXT PRIMARY KEY,
                document BLOB NOT NULL,
                expires INTEGER NOT NULL,
                used INTEGER NOT NULL DEFAULT 0
                    CHECK(used IN (0,1))
            );
            """
        )
        db.commit()

    finally:
        db.close()

    return {
        "status": "JOURNAL_INITIALIZED",
        "version": VERSION,
    }


@contextlib.contextmanager
def transaction(path):
    path = Path(path).absolute()
    private_path(path.parent, directory=True)
    private_path(path)

    db = sqlite3.connect(
        path.as_uri() + "?mode=rw",
        uri=True,
        timeout=10,
        isolation_level=None,
    )

    try:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA busy_timeout=10000")

        if hasattr(db, "setlimit"):
            db.setlimit(
                sqlite3.SQLITE_LIMIT_LENGTH,
                65536,
            )

        db.execute("BEGIN IMMEDIATE")

        meta = db.execute(
            "SELECT version,highwater FROM metadata WHERE id=1"
        ).fetchone()

        require(
            meta is not None and meta[0] == 26,
            "Unsupported or damaged challenge journal",
        )

        now = clock_now()
        require(now >= meta[1], "Local clock rollback detected")

        db.execute(
            "UPDATE metadata SET highwater=? WHERE id=1",
            (now,),
        )

        yield db, now
        db.commit()

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()


def issue(journal, pin, keeper_id, floor, ttl=120):
    for value in (pin, keeper_id, floor):
        hex256(value)

    require(
        type(ttl) is int and 1 <= ttl <= MAX_TTL,
        "Invalid challenge lifetime",
    )

    with transaction(journal) as (db, now):
        db.execute(
            "DELETE FROM challenges WHERE expires<=?",
            (now,),
        )

        count = db.execute(
            "SELECT COUNT(*) FROM challenges"
        ).fetchone()[0]

        require(count < MAX_PENDING, "Challenge budget exhausted")

        challenge = {
            "format": CHALLENGE_FORMAT,
            "nonce": secrets.token_hex(32),
            "policy": pin,
            "keeper": keeper_id,
            "floor": floor,
            "issued": now,
            "expires": now + ttl,
        }

        validate_challenge(challenge, now)

        db.execute(
            """
            INSERT INTO challenges(
                nonce,document,expires,used
            ) VALUES(?,?,?,0)
            """,
            (
                challenge["nonce"],
                canonical(challenge),
                challenge["expires"],
            ),
        )

    return challenge


def message(payload):
    raw = canonical(payload)
    require(len(raw) <= MAX_RESPONSE, "Response too large")
    return DOMAIN + raw


def sign_payload(payload, private_key):
    private_key = keeper.validate_private_key(private_key)

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "message"
        path.write_bytes(message(payload))

        signature = proof.openssl(
            "pkeyutl",
            "-sign",
            "-rawin",
            "-inkey",
            private_key,
            "-in",
            path,
        )

    require(len(signature) == 64, "Invalid signature length")
    return signature.hex()


def verify_signature(payload, signature, public_key):
    require(
        type(signature) is str and HEX512.fullmatch(signature),
        "Malformed Ed25519 signature",
    )

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        key = root / "public.der"
        data = root / "message"
        sig = root / "signature"

        key.write_bytes(bytes.fromhex(public_key))
        data.write_bytes(message(payload))
        sig.write_bytes(bytes.fromhex(signature))

        try:
            proof.openssl(
                "pkeyutl",
                "-verify",
                "-rawin",
                "-pubin",
                "-keyform",
                "DER",
                "-inkey",
                key,
                "-in",
                data,
                "-sigfile",
                sig,
            )

        except subprocess.CalledProcessError:
            raise ValueError(
                "Invalid challenge response signature"
            ) from None


def respond(database, policy, challenge, private_key):
    validate_challenge(challenge, clock_now())

    private_key = keeper.validate_private_key(private_key)

    public = proof.public_key(private_key)

    require(
        proof.signer_id(public) == challenge["keeper"],
        "Unauthorized keeper signing key",
    )

    retained = store.status(
        database,
        policy,
        challenge["policy"],
        challenge["keeper"],
        challenge["floor"],
    )

    require(
        retained["sequence"] > 0,
        "No authenticated retained checkpoint",
    )

    require(
        "head" in retained and "certificate" in retained,
        "Missing retained evidence",
    )

    require(
        retained["head"]["public_key"] == public,
        "Keeper key differs from retained head",
    )

    payload = {
        "format": RESPONSE_FORMAT,
        "challenge": challenge,
        "head": retained["head"],
        "certificate": retained["certificate"],
    }

    signature = sign_payload(payload, private_key)

    response = {
        "payload": payload,
        "signature": signature,
    }

    validate_challenge(challenge, clock_now())

    require(
        len(canonical(response)) <= MAX_RESPONSE,
        "Response exceeds size budget",
    )

    return response


def verify_payload(challenge, response, policy, now):
    validate_challenge(challenge, now)

    exact(response, ("payload", "signature"))

    require(
        len(canonical(response)) <= MAX_RESPONSE,
        "Response exceeds size budget",
    )

    payload = response["payload"]

    exact(
        payload,
        ("format", "challenge", "head", "certificate"),
    )

    require(
        payload["format"] == RESPONSE_FORMAT,
        "Unsupported response format",
    )

    validate_challenge(payload["challenge"], now)

    require(
        canonical(payload["challenge"]) == canonical(challenge),
        "Unexpected challenge or trust context",
    )

    result = keeper.verify_head(
        payload["head"],
        payload["certificate"],
        policy,
        challenge["policy"],
        challenge["keeper"],
        challenge["floor"],
    )

    require(
        result["sequence"] > 0,
        "Genesis is not authenticated retained evidence",
    )

    public_key = payload["head"]["public_key"]

    verify_signature(
        payload,
        response["signature"],
        public_key,
    )

    return result


def accept(journal, nonce, response, policy):
    hex256(nonce)

    with transaction(journal) as (db, now):
        row = db.execute(
            """
            SELECT document,expires,used
            FROM challenges WHERE nonce=?
            """,
            (nonce,),
        ).fetchone()

        require(row is not None, "Unknown challenge")
        require(row[2] == 0, "Challenge replay rejected")
        require(now < row[1], "Challenge expired")

        challenge = decode(row[0], MAX_CHALLENGE)

        require(challenge["nonce"] == nonce, "Journal mismatch")
        require(challenge["expires"] == row[1], "Expiry mismatch")

        verified = verify_payload(
            challenge,
            response,
            policy,
            now,
        )

        final_now = clock_now()

        require(final_now >= now, "Clock rollback during verification")
        validate_challenge(challenge, final_now)

        update = db.execute(
            """
            UPDATE challenges SET used=1
            WHERE nonce=? AND used=0
            """,
            (nonce,),
        )

        require(
            update.rowcount == 1,
            "Atomic challenge consumption failed",
        )

        db.execute(
            "UPDATE metadata SET highwater=? WHERE id=1",
            (final_now,),
        )

        result = {
            "version": VERSION,
            "status": "KEEPER_CHALLENGE_VERIFIED",
            "nonce": nonce,
            "policy": challenge["policy"],
            "keeper": challenge["keeper"],
            "floor": challenge["floor"],
            "sequence": verified["sequence"],
            "checkpoint": verified["checkpoint"],
            "challenge_signature_verified": True,
            "challenge_consumed": True,
            "external_retention_proven": False,
            "physical_independence_proven": False,
            "trusted_global_time_proven": False,
            "evidence_truth_proven": False,
            "independent_audit_proven": False,
            "global_consensus_proven": False,
            "production_network_ready": False,
            "economic_activation": False,
        }

    return result


def main():
    os.umask(0o077)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        action="version",
        version="AUNEYA " + VERSION,
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    init = commands.add_parser("init")
    init.add_argument("--journal", required=True)

    create = commands.add_parser("issue")

    for name in ("journal", "pin", "keeper", "floor"):
        create.add_argument("--" + name, required=True)

    create.add_argument("--ttl", type=int, default=120)

    answer = commands.add_parser("respond")

    for name in ("db", "policy", "challenge", "private-key"):
        answer.add_argument("--" + name, required=True)

    verify = commands.add_parser("verify")

    for name in ("journal", "nonce", "policy", "response"):
        verify.add_argument("--" + name, required=True)

    args = parser.parse_args()

    try:
        if args.command == "init":
            result = initialize_journal(args.journal)

        elif args.command == "issue":
            result = issue(
                args.journal,
                args.pin,
                args.keeper,
                args.floor,
                args.ttl,
            )

        elif args.command == "respond":
            result = respond(
                args.db,
                catchup.load_document(args.policy),
                load_document(args.challenge, MAX_CHALLENGE),
                args.private_key,
            )

        else:
            result = accept(
                args.journal,
                args.nonce,
                load_document(args.response, MAX_RESPONSE),
                catchup.load_document(args.policy),
            )

        print(json.dumps(result, sort_keys=True))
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
        print("REJECTED: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
