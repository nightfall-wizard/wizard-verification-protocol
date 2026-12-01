#!/usr/bin/env python3
"""Pinned multi-witness recovery quorum research."""

import argparse

import auneya_anchor_v126 as a
import auneya_store_v127 as store

FORMAT = "auneya-multi-witness-quorum-v1.30"
MAX_SIGNERS = 16


def roster(cfg, policy):
    a.need(
        type(policy) is dict
        and set(policy) == {
            "threshold", "signers",
        }
        and type(policy["signers"]) is list,
        "Invalid quorum policy",
    )

    entries = policy["signers"]
    count = len(entries)
    threshold = policy["threshold"]

    a.need(
        3 <= count <= MAX_SIGNERS
        and type(threshold) is int
        and 2 * count // 3 + 1
            <= threshold <= count,
        "Threshold must exceed two thirds",
    )

    keys = {}
    identities = set()

    for entry in entries:
        a.need(
            type(entry) is dict
            and set(entry) == {
                "anchor_public", "anchor_pin",
            },
            "Invalid signer configuration",
        )

        candidate = dict(cfg)
        candidate.update(entry)

        pin = a.hexstr(
            candidate["anchor_pin"]
        )

        _, der = a.identities(candidate)

        fingerprint = a.sha(der)

        a.need(
            pin not in keys
            and fingerprint not in identities,
            "Duplicate signing identity",
        )

        keys[pin] = candidate
        identities.add(fingerprint)

    return threshold, keys


def scope(cfg, policy):
    threshold, keys = roster(cfg, policy)

    return a.sha(a.canon({
        "format": FORMAT,
        "threshold": threshold,
        "pins": {
            field: cfg[field]
            for field in a.PIN_FIELDS
        },
        "signers": sorted(keys),
    }))


def verify(cfg, policy, challenge, receipts):
    threshold, keys = roster(cfg, policy)

    a.need(
        threshold <= len(receipts) <= len(keys),
        "Insufficient or excessive quorum",
    )

    signed = {}

    for raw in receipts:
        obj = a.decode(raw, a.MAX_RECEIPT)

        a.need(
            type(obj) is dict
            and type(obj.get("body")) is dict,
            "Invalid witness receipt",
        )

        pin = a.hexstr(
            obj["body"].get("anchor_pin")
        )

        a.need(
            pin in keys
            and pin not in signed,
            "Unknown or duplicate witness",
        )

        signed[pin] = (
            a.authenticate(
                keys[pin],
                challenge,
                raw,
            ),
            a.sha(raw),
        )

    report = a.recovery_report(cfg)

    for pin, (body, _) in signed.items():
        expected = a.body_for(
            keys[pin],
            challenge,
            report,
        )

        a.need(
            a.canon(body)
            == a.canon(expected),
            "Witness recovery disagreement",
        )

    evidence = a.sha(a.canon({
        "format": FORMAT,
        "policy_scope": scope(cfg, policy),
        "challenge": challenge,
        "receipts": {
            pin: signed[pin][1]
            for pin in sorted(signed)
        },
    }))

    body = signed[sorted(signed)[0]][0]

    result = {
        "status": "WITNESS_QUORUM_VERIFIED",
        "format": FORMAT,
        "threshold": threshold,
        "configured_signers": len(keys),
        "verified_signers": len(signed),
        "signer_pins": sorted(signed),
        "quorum_sha256": evidence,
        "recovery_sha256":
            body["recovery_sha256"],
        "global_consensus_proven": False,
        "sybil_resistance_proven": False,
        **a.BOUNDARIES,
    }

    return result, body


def admit(
    db, cfg, policy, challenge,
    receipts, expected_state=None
):
    result, body = verify(
        cfg, policy, challenge, receipts
    )

    admission = store.consume_verified(
        db,
        scope(cfg, policy),
        body,
        result["quorum_sha256"],
        expected_state,
    )

    result.update({
        "status": "WITNESS_QUORUM_ADMITTED",
        "state_sha256":
            admission["state_sha256"],
    })

    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    sub = parser.add_subparsers(
        dest="command", required=True
    )

    p = sub.add_parser("challenge")
    for field in (
        "db", "config", "policy",
    ):
        p.add_argument(field)

    p.add_argument("--expected-state")

    p = sub.add_parser("verify")
    for field in (
        "config", "policy", "challenge",
    ):
        p.add_argument(field)

    p.add_argument("receipts", nargs="+")

    p = sub.add_parser("admit")
    for field in (
        "db", "config", "policy",
        "challenge",
    ):
        p.add_argument(field)

    p.add_argument("receipts", nargs="+")
    p.add_argument("--expected-state")

    args = parser.parse_args()

    cfg = a.load_config(args.config)
    policy = a.load_config(args.policy)

    if args.command == "challenge":
        return store.challenge(
            args.db,
            scope(cfg, policy),
            args.expected_state,
        )

    a.need(
        len(args.receipts) <= MAX_SIGNERS,
        "Too many receipts",
    )

    receipts = [
        a.read(path, a.MAX_RECEIPT)
        for path in args.receipts
    ]

    if args.command == "verify":
        return verify(
            cfg, policy,
            args.challenge, receipts,
        )[0]

    return admit(
        args.db,
        cfg,
        policy,
        args.challenge,
        receipts,
        args.expected_state,
    )


if __name__ == "__main__":
    a.cli(main)
