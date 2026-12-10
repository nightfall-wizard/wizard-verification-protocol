#!/usr/bin/env python3
"""AUNEYA v2.9.0 canonical portable recovery bundles."""

import argparse
import hashlib
import json
import os
import sqlite3
import stat
import subprocess
import sys

import auneya_proof_v20 as proof
import auneya_catchup_v23 as recipient
import auneya_keeper_challenge_v26 as challenge
import auneya_keeper_quorum_v27 as quorum
import auneya_recipient_recovery_v28 as recovery

VERSION = "2.9.0"
FORMAT = "auneya-portable-recovery-v29"
DOMAIN = b"AUNEYA:PORTABLE-RECOVERY:V2.9\x00"

MAX_WIRE = (
    quorum.MAX_BUNDLE
    + recipient.MAX_BATCH * proof.MAX_DOCUMENT
    + quorum.MAX_GROUP
    + 8192
)
MAX_DEPTH = 32
MAX_NODES = 200000
MAX_INTEGER = 9007199254740991

require = recovery.require
canonical = recovery.canonical
hex256 = recovery.hex256


def reject_float(value):
    raise ValueError("Floating-point values forbidden")


def strict_integer(value):
    require(len(value) <= 17, "Integer too large")
    result = int(value)
    require(
        abs(result) <= MAX_INTEGER,
        "Integer outside portable range",
    )
    return result


def read_regular(path, limit):
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    fd = os.open(path, flags)

    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())

        require(
            stat.S_ISREG(info.st_mode),
            "Only regular input files accepted",
        )
        require(info.st_size <= limit, "Input too large")

        raw = stream.read(limit + 1)

    require(len(raw) <= limit, "Input too large")
    return raw


def validate_tree(value):
    stack = [(value, 0)]
    visited = 0

    while stack:
        item, depth = stack.pop()
        visited += 1

        require(depth <= MAX_DEPTH, "Nesting limit exceeded")
        require(visited <= MAX_NODES, "Node budget exceeded")

        kind = type(item)

        if kind is dict:
            stack.extend(
                (v, depth + 1)
                for v in item.values()
            )

        elif kind is list:
            stack.extend(
                (v, depth + 1)
                for v in item
            )

        elif kind is int:
            require(
                abs(item) <= MAX_INTEGER,
                "Integer outside portable range",
            )

        else:
            require(
                kind in (str, bool, type(None)),
                "Unsupported JSON value",
            )


def validate_bundle(bundle):
    validate_tree(bundle)

    challenge.exact(
        bundle,
        (
            "format",
            "previous_floor",
            "group",
            "responses",
            "certificates",
        ),
    )

    require(
        bundle["format"] == FORMAT,
        "Unsupported bundle format",
    )

    previous = hex256(bundle["previous_floor"])
    group = bundle["group"]

    challenge.exact(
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
        group["format"] == quorum.CHALLENGE_FORMAT,
        "Wrong challenge format",
    )

    for field in ("nonce", "quorum", "policy", "floor"):
        hex256(group[field])

    require(
        previous != group["floor"],
        "Recovery must advance",
    )

    issued = group["issued"]
    expires = group["expires"]

    require(
        type(issued) is int
        and type(expires) is int
        and 0 <= issued < expires
        and expires - issued <= challenge.MAX_TTL,
        "Invalid challenge interval",
    )

    require(
        len(canonical(group)) <= quorum.MAX_GROUP,
        "Group too large",
    )

    responses = bundle["responses"]

    require(
        type(responses) is list
        and 1 <= len(responses) <= quorum.MAX_KEEPERS,
        "Invalid response count",
    )

    for response in responses:
        challenge.exact(response, ("payload", "signature"))
        require(
            len(canonical(response)) <= challenge.MAX_RESPONSE,
            "Response too large",
        )

    require(
        len(canonical(responses)) <= quorum.MAX_BUNDLE,
        "Response bundle too large",
    )

    certificates = bundle["certificates"]

    require(
        type(certificates) is list
        and 1 <= len(certificates) <= recipient.MAX_BATCH,
        "Invalid certificate count",
    )

    for certificate in certificates:
        require(
            type(certificate) is dict,
            "Invalid certificate type",
        )
        require(
            len(canonical(certificate)) <= proof.MAX_DOCUMENT,
            "Certificate too large",
        )

    return bundle


def decode(raw):
    require(type(raw) is bytes, "Bytes required")
    require(0 < len(raw) <= MAX_WIRE, "Invalid wire size")

    try:
        bundle = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=challenge.unique_pairs,
            parse_constant=challenge.reject_constant,
            parse_int=strict_integer,
            parse_float=reject_float,
        )

        validate_bundle(bundle)

        require(
            canonical(bundle) == raw,
            "Noncanonical recovery bundle",
        )

        return bundle

    except (RecursionError, UnicodeError, OverflowError) as exc:
        raise ValueError("Invalid bundle encoding") from exc


def encode(bundle):
    validate_bundle(bundle)
    raw = canonical(bundle)
    require(len(raw) <= MAX_WIRE, "Bundle too large")
    decode(raw)
    return raw


def bundle_id(raw):
    decode(raw)
    return hashlib.sha256(DOMAIN + raw).hexdigest()


def create(previous_floor, group, responses, certificates):
    bundle = {
        "format": FORMAT,
        "previous_floor": previous_floor,
        "group": group,
        "responses": responses,
        "certificates": certificates,
    }

    return encode(bundle)


def load(path):
    return read_regular(path, MAX_WIRE)


def pinned_context(
    bundle,
    policy,
    policy_pin,
    roster,
    quorum_pin,
    expected_floor,
    target_floor,
):
    recovery.validate_context(
        policy,
        policy_pin,
        roster,
        quorum_pin,
    )

    hex256(expected_floor)
    hex256(target_floor)

    group = bundle["group"]

    require(
        bundle["previous_floor"] == expected_floor,
        "Previous floor pin mismatch",
    )

    require(
        group["floor"] == target_floor,
        "Target floor pin mismatch",
    )

    require(
        group["policy"] == policy_pin,
        "Certificate policy pin mismatch",
    )

    require(
        group["quorum"] == quorum_pin,
        "Quorum policy pin mismatch",
    )


def verify(
    raw,
    policy,
    policy_pin,
    roster,
    quorum_pin,
    expected_floor,
    target_floor,
    previous_sequence,
    previous_checkpoint,
):
    bundle = decode(raw)

    pinned_context(
        bundle, policy, policy_pin,
        roster, quorum_pin,
        expected_floor, target_floor,
    )

    require(
        recipient.floor_id(
            policy_pin,
            previous_sequence,
            previous_checkpoint,
        ) == expected_floor,
        "Previous position does not match external floor",
    )

    now = challenge.clock_now()

    checked = quorum.verify_bundle(
        bundle["group"],
        roster,
        quorum_pin,
        policy,
        bundle["responses"],
        now,
    )

    sequence, checkpoint, verified = recipient.verify_batch(
        policy,
        policy_pin,
        previous_sequence,
        previous_checkpoint,
        bundle["certificates"],
        target_floor,
    )

    require(
        checked["status"] == "KEEPER_QUORUM_VERIFIED"
        and checked["sequence"] == sequence
        and checked["checkpoint"] == checkpoint
        and checked["floor"] == target_floor,
        "Quorum and certificate history disagree",
    )

    final_now = challenge.clock_now()
    require(final_now >= now, "Clock rollback")

    quorum.validate_group(
        bundle["group"],
        roster,
        quorum_pin,
        final_now,
    )

    return {
        "format": "auneya-portable-recovery-report-v29",
        "version": VERSION,
        "status": "PORTABLE_RECOVERY_VERIFIED",
        "bundle_id": hashlib.sha256(DOMAIN + raw).hexdigest(),
        "previous_floor": expected_floor,
        "floor": target_floor,
        "sequence": sequence,
        "checkpoint": checkpoint,
        "verified_checkpoints": verified,
        "state_committed": False,
        "challenge_consumed": False,
        "external_retention_proven": False,
        "physical_independence_proven": False,
        "trusted_global_time_proven": False,
        "global_consensus_proven": False,
        "evidence_truth_proven": False,
        "independent_audit_proven": False,
        "production_network_ready": False,
        "economic_activation": False,
    }


def apply(
    raw,
    database,
    policy,
    policy_pin,
    roster,
    quorum_pin,
    expected_floor,
    target_floor,
):
    bundle = decode(raw)

    pinned_context(
        bundle, policy, policy_pin,
        roster, quorum_pin,
        expected_floor, target_floor,
    )

    report = recovery.recover(
        database,
        policy,
        policy_pin,
        roster,
        quorum_pin,
        expected_floor,
        target_floor,
        bundle["group"]["nonce"],
        bundle["responses"],
        bundle["certificates"],
        expected_group=bundle["group"],
    )

    report = dict(report)
    report["format"] = "auneya-portable-recovery-report-v29"
    report["version"] = VERSION
    report["bundle_id"] = hashlib.sha256(
        DOMAIN + raw
    ).hexdigest()
    report["state_committed"] = True

    return report


def main():
    os.umask(0o077)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        action="version",
        version="AUNEYA " + VERSION,
    )

    commands = parser.add_subparsers(
        dest="command", required=True
    )

    pack = commands.add_parser("create")
    pack.add_argument("--previous-floor", required=True)
    pack.add_argument("--group", required=True)
    pack.add_argument("--responses", required=True)
    pack.add_argument("certificates", nargs="+")

    inspect = commands.add_parser("inspect")
    inspect.add_argument("--bundle", required=True)

    for name in ("verify", "apply"):
        sub = commands.add_parser(name)

        for option in (
            "bundle",
            "policy",
            "policy-pin",
            "roster",
            "quorum-pin",
            "expected-floor",
            "target-floor",
        ):
            sub.add_argument("--" + option, required=True)

        if name == "apply":
            sub.add_argument("--db", required=True)
        else:
            sub.add_argument(
                "--previous-sequence",
                type=int,
                required=True,
            )
            sub.add_argument(
                "--previous-checkpoint",
                required=True,
            )

    args = parser.parse_args()

    try:
        if args.command == "create":
            require(
                len(args.certificates) <= recipient.MAX_BATCH,
                "Too many certificates",
            )

            output = create(
                args.previous_floor,
                challenge.load_document(
                    args.group,
                    quorum.MAX_GROUP,
                ),
                challenge.load_document(
                    args.responses,
                    quorum.MAX_BUNDLE,
                ),
                [
                    recipient.load_document(path)
                    for path in args.certificates
                ],
            )

            sys.stdout.buffer.write(output)
            return 0

        raw = load(args.bundle)

        if args.command == "inspect":
            bundle = decode(raw)

            report = {
                "version": VERSION,
                "status": "STRUCTURE_ONLY_NOT_AUTHENTICATED",
                "bundle_id": bundle_id(raw),
                "responses": len(bundle["responses"]),
                "certificates": len(bundle["certificates"]),
                "state_committed": False,
            }

        else:
            policy = recipient.load_document(args.policy)
            roster = quorum.load_roster(args.roster)

            common = (
                policy,
                args.policy_pin,
                roster,
                args.quorum_pin,
                args.expected_floor,
                args.target_floor,
            )

            if args.command == "verify":
                report = verify(
                    raw,
                    *common,
                    args.previous_sequence,
                    args.previous_checkpoint,
                )
            else:
                report = apply(raw, args.db, *common)

        sys.stdout.buffer.write(
            canonical(report) + b"\n"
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
            "PORTABLE RECOVERY REJECTED: " + str(exc),
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
