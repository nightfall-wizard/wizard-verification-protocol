#!/usr/bin/env python3
"""Portable pinned field-trial evidence packages."""

import argparse
import base64
import tempfile

from pathlib import Path
from types import SimpleNamespace

import auneya_anchor_v126 as a
import auneya_store_v127 as store

FORMAT = "auneya-portable-field-evidence-v1.28"
MAX_PACKAGE = 10 * 1024 * 1024

LIMITS = {
    "trust": 32768,
    "recipient_public": 16384,
    "anchor_public": 16384,
    "old_capsule": 3 * 1024 * 1024,
    "new_capsule": 3 * 1024 * 1024,
    "old_ack": 16384,
    "new_ack": 16384,
    "old_floor": 4096,
    "new_floor": 4096,
}


def encode(raw):
    return base64.b64encode(raw).decode("ascii")


def decoded(value, limit):
    a.need(
        type(value) is str
        and len(value) <= 4 * ((limit + 2) // 3),
        "Oversized encoded artifact",
    )

    raw = base64.b64decode(
        value, validate=True
    )

    a.need(
        0 < len(raw) <= limit
        and encode(raw) == value,
        "Invalid artifact encoding",
    )

    return raw


def pack(cfg, challenge, receipt):
    a.verify(cfg, challenge, receipt)

    files = a.recovery.collect(
        SimpleNamespace(**cfg)
    )

    files["anchor_public"] = (
        a.recovery.read_pinned(
            cfg["anchor_public"],
            cfg["anchor_pin"],
            a.MAX_KEY,
        )
    )

    raw = a.canon({
        "format": FORMAT,
        "receipt": encode(receipt),
        "files": {
            name: encode(content)
            for name, content in files.items()
        },
    })

    a.need(
        len(raw) <= MAX_PACKAGE,
        "Package too large",
    )

    return raw


def verify(cfg, challenge, raw, expected):
    a.hexstr(expected)
    a.equal(a.sha(raw), expected)

    obj = a.decode(raw, MAX_PACKAGE)

    a.need(
        type(obj) is dict
        and set(obj) == {
            "format", "receipt", "files",
        }
        and obj["format"] == FORMAT
        and type(obj["files"]) is dict
        and set(obj["files"]) == set(LIMITS),
        "Invalid field evidence package",
    )

    receipt = decoded(
        obj["receipt"],
        a.MAX_RECEIPT,
    )

    with tempfile.TemporaryDirectory(
        prefix="auneya-field-"
    ) as temp:

        root = Path(temp)
        args = dict(cfg)

        for name, limit in LIMITS.items():
            content = decoded(
                obj["files"][name], limit
            )

            path = root / name

            a.write_new(path, content)

            args[name] = str(path)

        return a.verify(
            args, challenge, receipt
        )


def admit(
    db, cfg, challenge, raw,
    expected, expected_state=None
):
    body = verify(
        cfg, challenge, raw, expected
    )

    return store.consume_verified(
        db,
        a.scope(cfg),
        body,
        a.sha(raw),
        expected_state,
    )


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    sub = parser.add_subparsers(
        dest="command", required=True
    )

    p = sub.add_parser("pack")
    for name in (
        "config", "challenge",
        "receipt", "output",
    ):
        p.add_argument(name)

    p = sub.add_parser("verify")
    for name in (
        "config", "challenge",
        "package", "expected_package",
    ):
        p.add_argument(name)

    p = sub.add_parser("admit")
    for name in (
        "db", "config", "challenge",
        "package", "expected_package",
    ):
        p.add_argument(name)

    p.add_argument("--expected-state")

    args = parser.parse_args()
    cfg = a.load_config(args.config)

    if args.command == "pack":
        raw = pack(
            cfg,
            args.challenge,
            a.read(
                args.receipt, a.MAX_RECEIPT
            ),
        )

        a.write_new(args.output, raw)

        return {
            "status": "PORTABLE_PACKAGE_CREATED",
            "package_sha256": a.sha(raw),
            **a.BOUNDARIES,
        }

    raw = a.read(args.package, MAX_PACKAGE)

    if args.command == "admit":
        return admit(
            args.db, cfg, args.challenge,
            raw, args.expected_package,
            args.expected_state,
        )

    return {
        "status": "FIELD_EVIDENCE_VERIFIED",
        "package_sha256": a.sha(raw),
        "body": verify(
            cfg, args.challenge,
            raw, args.expected_package,
        ),
        **a.BOUNDARIES,
    }


if __name__ == "__main__":
    a.cli(main)
