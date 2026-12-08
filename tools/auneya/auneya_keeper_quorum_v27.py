#!/usr/bin/env python3
"""AUNEYA v2.7.0 authenticated keeper quorum."""

import argparse
import hashlib
import json
import os
import secrets
import sqlite3
import subprocess
import sys

import auneya_keeper_challenge_v26 as v26
import auneya_proof_v20 as proof
import auneya_catchup_v23 as catchup

VERSION = "2.7.0"

POLICY_FORMAT = "auneya-keeper-quorum-policy-v27"
CHALLENGE_FORMAT = "auneya-keeper-quorum-challenge-v27"

MAX_KEEPERS = 16
MAX_PENDING = 128
MAX_GROUP = 4096
MAX_ROSTER = 4096

MAX_BUNDLE = MAX_KEEPERS * v26.MAX_RESPONSE + 4096

POLICY_DOMAIN = b"AUNEYA-KEEPER-QUORUM-POLICY-V27\x00"
NONCE_DOMAIN = b"AUNEYA-KEEPER-QUORUM-NONCE-V27\x00"
RESPONSE_DOMAIN = b"AUNEYA-KEEPER-QUORUM-RESPONSE-V27\x00"

require = v26.require
exact = v26.exact
hex256 = v26.hex256
canonical = v26.canonical


def digest(domain, value):
    return hashlib.sha256(
        domain + canonical(value)
    ).hexdigest()


def validate_roster(roster):
    exact(
        roster,
        ("format", "policy", "keepers", "threshold"),
    )

    require(
        roster["format"] == POLICY_FORMAT,
        "Unsupported quorum policy format",
    )

    hex256(roster["policy"])

    members = roster["keepers"]
    threshold = roster["threshold"]

    require(
        type(members) is list,
        "Invalid keeper roster",
    )

    require(
        2 <= len(members) <= MAX_KEEPERS,
        "Keeper roster outside resource bounds",
    )

    for identity in members:
        hex256(identity)

    require(
        members == sorted(set(members)),
        "Duplicate or noncanonical keeper roster",
    )

    require(
        type(threshold) is int,
        "Invalid quorum threshold type",
    )

    require(
        2 <= threshold <= len(members),
        "Invalid quorum threshold",
    )

    require(
        len(canonical(roster)) <= MAX_ROSTER,
        "Quorum policy too large",
    )

    return roster


def make_roster(policy_pin, identities, threshold):
    roster = {
        "format": POLICY_FORMAT,
        "policy": policy_pin,
        "keepers": sorted(identities),
        "threshold": threshold,
    }

    return validate_roster(roster)


def roster_id(roster):
    validate_roster(roster)
    return digest(POLICY_DOMAIN, roster)


def verify_roster(roster, pin):
    hex256(pin)

    require(
        roster_id(roster) == pin,
        "Externally pinned quorum policy mismatch",
    )

    return roster


def validate_group(group, roster, pin, now):
    verify_roster(roster, pin)

    exact(
        group,
        (
            "format",
            "nonce",
            "quorum",
            "policy",
            "floor",
            "issued",
            "expires",
        ),
    )

    require(
        group["format"] == CHALLENGE_FORMAT,
        "Unsupported quorum challenge format",
    )

    for name in ("nonce", "quorum", "policy", "floor"):
        hex256(group[name])

    require(
        group["quorum"] == pin,
        "Unexpected quorum commitment",
    )

    require(
        group["policy"] == roster["policy"],
        "Unexpected certificate policy",
    )

    issued = group["issued"]
    expires = group["expires"]

    require(
        type(issued) is int and type(expires) is int,
        "Invalid challenge time",
    )

    require(
        0 <= issued < expires <= 2**63 - 1,
        "Invalid challenge interval",
    )

    require(
        1 <= expires - issued <= v26.MAX_TTL,
        "Invalid challenge lifetime",
    )

    require(
        type(now) is int and issued <= now < expires,
        "Expired or future quorum challenge",
    )

    require(
        len(canonical(group)) <= MAX_GROUP,
        "Quorum challenge too large",
    )

    return group


def member_challenge(group, roster, pin, identity, now=None):
    if now is None:
        now = v26.clock_now()

    validate_group(group, roster, pin, now)
    hex256(identity)

    require(
        identity in roster["keepers"],
        "Unauthorized keeper identity",
    )

    nonce = digest(
        NONCE_DOMAIN,
        {
            "group": group,
            "keeper": identity,
        },
    )

    challenge = {
        "format": v26.CHALLENGE_FORMAT,
        "nonce": nonce,
        "policy": group["policy"],
        "keeper": identity,
        "floor": group["floor"],
        "issued": group["issued"],
        "expires": group["expires"],
    }

    return v26.validate_challenge(challenge, now)


def initialize_journal(path):
    result = v26.initialize_journal(path)

    result["version"] = VERSION
    result["purpose"] = "DEDICATED_KEEPER_QUORUM_JOURNAL"

    return result


def issue(journal, roster, pin, floor, ttl=120):
    verify_roster(roster, pin)
    hex256(floor)

    require(
        type(ttl) is int and 1 <= ttl <= v26.MAX_TTL,
        "Invalid quorum challenge TTL",
    )

    with v26.transaction(journal) as (db, now):
        db.execute(
            "DELETE FROM challenges WHERE expires<=?",
            (now,),
        )

        count = db.execute(
            "SELECT COUNT(*) FROM challenges"
        ).fetchone()[0]

        require(
            count < MAX_PENDING,
            "Quorum journal resource budget exhausted",
        )

        group = {
            "format": CHALLENGE_FORMAT,
            "nonce": secrets.token_hex(32),
            "quorum": pin,
            "policy": roster["policy"],
            "floor": floor,
            "issued": now,
            "expires": now + ttl,
        }

        validate_group(group, roster, pin, now)

        db.execute(
            "INSERT INTO challenges "
            "(nonce,document,expires,used) VALUES(?,?,?,0)",
            (
                group["nonce"],
                canonical(group),
                group["expires"],
            ),
        )

    return group


def verify_bundle(group, roster, pin, policy, responses, now):
    validate_group(group, roster, pin, now)

    require(
        proof.policy_id(policy) == group["policy"],
        "Certificate policy pin mismatch",
    )

    require(
        type(responses) is list,
        "Response bundle must be an array",
    )

    require(
        roster["threshold"] <= len(responses)
        <= len(roster["keepers"]),
        "Insufficient or excessive quorum responses",
    )

    require(
        len(canonical(responses)) <= MAX_BUNDLE,
        "Quorum response bundle too large",
    )

    verified = {}
    checkpoint = None
    sequence = None

    for response in responses:
        exact(response, ("payload", "signature"))

        payload = response["payload"]

        exact(
            payload,
            ("format", "challenge", "head", "certificate"),
        )

        submitted = payload["challenge"]

        require(
            type(submitted) is dict,
            "Invalid embedded challenge",
        )

        identity = hex256(submitted.get("keeper"))

        require(
            identity not in verified,
            "Duplicate keeper identity",
        )

        expected = member_challenge(
            group,
            roster,
            pin,
            identity,
            now,
        )

        result = v26.verify_payload(
            expected,
            response,
            policy,
            now,
        )

        if checkpoint is None:
            checkpoint = result["checkpoint"]
            sequence = result["sequence"]

        require(
            checkpoint == result["checkpoint"]
            and sequence == result["sequence"],
            "Conflicting authenticated keeper states",
        )

        verified[identity] = digest(
            RESPONSE_DOMAIN,
            response,
        )

    require(
        len(verified) >= roster["threshold"],
        "Insufficient distinct authenticated keepers",
    )

    return {
        "format": "auneya-keeper-quorum-report-v27",
        "version": VERSION,
        "status": "KEEPER_QUORUM_VERIFIED",
        "nonce": group["nonce"],
        "quorum_policy": pin,
        "certificate_policy": group["policy"],
        "floor": group["floor"],
        "checkpoint": checkpoint,
        "sequence": sequence,
        "threshold": roster["threshold"],
        "verified_count": len(verified),
        "verified_keepers": sorted(verified),
        "response_commitments": verified,
        "distinct_signatures_verified": True,
        "challenge_binding_verified": True,
        "expected_floor_verified": True,
        "challenge_consumed": False,
        "external_retention_proven": False,
        "physical_independence_proven": False,
        "global_consensus_proven": False,
        "trusted_global_time_proven": False,
        "evidence_truth_proven": False,
        "independent_audit_proven": False,
        "production_network_ready": False,
        "economic_activation": False,
    }


def accept(journal, nonce, roster, pin, policy, responses):
    hex256(nonce)
    verify_roster(roster, pin)

    with v26.transaction(journal) as (db, now):
        row = db.execute(
            "SELECT document,expires,used "
            "FROM challenges WHERE nonce=?",
            (nonce,),
        ).fetchone()

        require(row is not None, "Unknown quorum challenge")
        require(row[2] == 0, "Quorum challenge replay rejected")
        require(now < row[1], "Quorum challenge expired")

        group = v26.decode(row[0], MAX_GROUP)

        validate_group(group, roster, pin, now)

        require(
            group["nonce"] == nonce
            and group["expires"] == row[1],
            "Quorum journal commitment mismatch",
        )

        report = verify_bundle(
            group,
            roster,
            pin,
            policy,
            responses,
            now,
        )

        final_now = v26.clock_now()

        require(
            final_now >= now,
            "Clock rollback during quorum verification",
        )

        validate_group(group, roster, pin, final_now)

        updated = db.execute(
            "UPDATE challenges SET used=1 "
            "WHERE nonce=? AND used=0",
            (nonce,),
        )

        require(
            updated.rowcount == 1,
            "Atomic quorum consumption failed",
        )

        db.execute(
            "UPDATE metadata SET highwater=? WHERE id=1",
            (final_now,),
        )

        report["challenge_consumed"] = True

    return report


def load_roster(path):
    return v26.load_document(path, MAX_ROSTER)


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

    create_policy = commands.add_parser("make-policy")
    create_policy.add_argument("--policy-pin", required=True)
    create_policy.add_argument("--keeper", action="append", required=True)
    create_policy.add_argument("--threshold", type=int, required=True)

    show_pin = commands.add_parser("policy-id")
    show_pin.add_argument("--roster", required=True)

    init = commands.add_parser("init")
    init.add_argument("--journal", required=True)

    create = commands.add_parser("issue")

    for name in ("journal", "roster", "pin", "floor"):
        create.add_argument("--" + name, required=True)

    create.add_argument("--ttl", type=int, default=120)

    member = commands.add_parser("member-challenge")

    for name in ("group", "roster", "pin", "keeper"):
        member.add_argument("--" + name, required=True)

    bundle = commands.add_parser("bundle")

    bundle.add_argument(
        "--response",
        action="append",
        required=True,
    )

    verify = commands.add_parser("verify")

    for name in (
        "journal",
        "nonce",
        "roster",
        "pin",
        "policy",
        "bundle",
    ):
        verify.add_argument("--" + name, required=True)

    args = parser.parse_args()

    try:
        if args.command == "make-policy":
            result = make_roster(
                args.policy_pin,
                args.keeper,
                args.threshold,
            )

        elif args.command == "policy-id":
            result = {
                "quorum_policy": roster_id(
                    load_roster(args.roster)
                )
            }

        elif args.command == "init":
            result = initialize_journal(args.journal)

        elif args.command == "issue":
            result = issue(
                args.journal,
                load_roster(args.roster),
                args.pin,
                args.floor,
                args.ttl,
            )

        elif args.command == "member-challenge":
            result = member_challenge(
                v26.load_document(args.group, MAX_GROUP),
                load_roster(args.roster),
                args.pin,
                args.keeper,
            )

        elif args.command == "bundle":
            require(
                2 <= len(args.response) <= MAX_KEEPERS,
                "Invalid response count",
            )

            result = [
                v26.load_document(path, v26.MAX_RESPONSE)
                for path in args.response
            ]

        else:
            result = accept(
                args.journal,
                args.nonce,
                load_roster(args.roster),
                args.pin,
                catchup.load_document(args.policy),
                v26.load_document(args.bundle, MAX_BUNDLE),
            )

        sys.stdout.buffer.write(canonical(result) + b"\n")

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
