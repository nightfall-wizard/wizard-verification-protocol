#!/usr/bin/env python3
"""Transactional witness state machine with signed checkpoints."""

import argparse
import os
import sqlite3

from pathlib import Path

import auneya_proof_v20 as proof

VERSION = "2.1"


def connect(path):
    uri = Path(path).resolve().as_uri() + "?mode=rw"

    db = sqlite3.connect(
        uri,
        uri=True,
        timeout=15,
        isolation_level=None,
    )

    db.execute("PRAGMA busy_timeout=15000")
    db.execute("PRAGMA synchronous=FULL")

    return db


def initialize(path, policy, pin, private_key):
    keys = proof.validate_policy(policy, pin)
    signer = proof.signer_id(proof.public_key(private_key))

    proof.need(signer in keys, "Unauthorized local key")

    proof.write_new(path, b"")

    db = connect(path)

    try:
        db.execute("BEGIN IMMEDIATE")

        db.execute(
            "CREATE TABLE identity "
            "(id INTEGER PRIMARY KEY CHECK(id=1), "
            "policy TEXT NOT NULL, signer TEXT NOT NULL)"
        )

        db.execute(
            "CREATE TABLE votes "
            "(sequence INTEGER PRIMARY KEY, "
            "checkpoint TEXT NOT NULL, "
            "statement BLOB NOT NULL, vote BLOB NOT NULL)"
        )

        db.execute(
            "INSERT INTO identity VALUES (1, ?, ?)",
            (pin, signer),
        )

        db.commit()

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()

    return {
        "status": "WITNESS_INITIALIZED",
        "policy": pin,
        "signer": signer,
        "sequence": 0,
    }


def checked_identity(db, pin, signer):
    row = db.execute(
        "SELECT policy, signer FROM identity WHERE id=1"
    ).fetchone()

    proof.need(
        row == (pin, signer),
        "Database identity mismatch",
    )


def tip(db):
    row = db.execute(
        "SELECT sequence, checkpoint FROM votes "
        "ORDER BY sequence DESC LIMIT 1"
    ).fetchone()

    return row or (0, proof.ZERO)


def state_pin(pin, signer, sequence, checkpoint):
    return proof.digest("AUNEYA-WITNESS-STATE-V2", {
        "policy": pin,
        "signer": signer,
        "sequence": sequence,
        "checkpoint": checkpoint,
    })


def status(path, policy, pin, private_key):
    keys = proof.validate_policy(policy, pin)
    signer = proof.signer_id(proof.public_key(private_key))

    proof.need(signer in keys, "Unauthorized local key")

    db = connect(path)

    try:
        db.execute("BEGIN")

        checked_identity(db, pin, signer)

        sequence, checkpoint = tip(db)

        return {
            "status": "WITNESS_STATE",
            "sequence": sequence,
            "checkpoint": checkpoint,
            "state": state_pin(
                pin, signer, sequence, checkpoint
            ),
        }

    finally:
        db.close()


def sign_once(
    path,
    policy,
    pin,
    private_key,
    body,
    expected_state,
    parent_certificate=None,
):
    keys = proof.validate_policy(policy, pin)
    proof.validate_statement(body, pin)

    signer = proof.signer_id(proof.public_key(private_key))

    proof.need(signer in keys, "Unauthorized local key")
    proof.hash_field(expected_state)

    sequence = body["sequence"]
    checkpoint = proof.checkpoint_id(body)

    if sequence == 1:
        proof.need(
            parent_certificate is None,
            "Unexpected genesis parent",
        )

    else:
        proof.need(
            parent_certificate is not None,
            "Parent quorum certificate required",
        )

        parent = proof.verify_certificate(
            parent_certificate, policy, pin
        )

        proof.need(
            parent["sequence"] == sequence - 1
            and parent["checkpoint"] == body["previous"],
            "Invalid parent quorum certificate",
        )

    db = connect(path)

    try:
        db.execute("BEGIN IMMEDIATE")

        checked_identity(db, pin, signer)

        last_sequence, last_checkpoint = tip(db)

        current_state = state_pin(
            pin, signer, last_sequence, last_checkpoint
        )

        proof.need(
            current_state == expected_state,
            "Witness state commitment mismatch",
        )

        existing = db.execute(
            "SELECT checkpoint, statement, vote "
            "FROM votes WHERE sequence=?",
            (sequence,),
        ).fetchone()

        if existing:
            proof.need(
                sequence == last_sequence
                and existing[0] == checkpoint
                and existing[1] == proof.canon(body),
                "Conflicting or obsolete checkpoint",
            )

            vote = proof.decode(existing[2])

            proof.need(
                proof.verify_vote(body, vote, keys) == signer,
                "Stored signature identity mismatch",
            )

            db.commit()

            return vote

        proof.need(
            sequence == last_sequence + 1,
            "Sequence rollback or gap",
        )

        proof.need(
            body["previous"] == last_checkpoint,
            "Checkpoint chain mismatch",
        )

        vote = proof.sign_raw(body, private_key)

        proof.need(
            proof.verify_vote(body, vote, keys) == signer,
            "Local signing identity mismatch",
        )

        db.execute(
            "INSERT INTO votes VALUES (?, ?, ?, ?)",
            (
                sequence,
                checkpoint,
                proof.canon(body),
                proof.canon(vote),
            ),
        )

        db.commit()

        return vote

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    for command in ("init", "status", "sign"):
        p = sub.add_parser(command)

        for name in ("db", "policy", "pin", "private_key"):
            p.add_argument(name)

        if command == "sign":
            p.add_argument("statement")
            p.add_argument("expected_state")
            p.add_argument("--parent")

    args = parser.parse_args()
    policy = proof.load(args.policy)

    common = (
        args.db, policy, args.pin, args.private_key
    )

    if args.command == "init":
        result = initialize(*common)

    elif args.command == "status":
        result = status(*common)

    else:
        result = sign_once(
            *common,
            proof.load(args.statement),
            args.expected_state,
            proof.load(args.parent) if args.parent else None,
        )

    proof.output(result)


if __name__ == "__main__":
    main()
