#!/usr/bin/env python3
"""Challenge-bound authenticated recovery evidence."""

import argparse
import hashlib
import hmac
import json
import os
import re
import stat
import subprocess
import sys
import tempfile

from pathlib import Path
from types import SimpleNamespace

import auneya_recovery_v125 as recovery
import auneya_gate4_bundle_v118 as bundle
import auneya_peer_gate_v16 as gate

FORMAT = "auneya-signed-recovery-v1.26"
DOMAIN = b"AUNEYA/SIGNED-RECOVERY/V1.26\x00"
MAX_RECEIPT = 16384
MAX_KEY = 16384
ED25519 = bytes.fromhex("302a300506032b6570032100")

FILES = (
    "trust",
    "recipient_public",
    "old_capsule",
    "old_ack",
    "old_floor",
    "new_capsule",
    "new_ack",
    "new_floor",
)

PIN_FIELDS = (
    "expected_source",
    "expected_trust",
    "recipient_pin",
    "expected_old_capsule",
    "expected_old_ack",
    "expected_old_floor",
    "expected_new_capsule",
    "expected_new_ack",
    "expected_new_floor",
)

BOUNDARIES = {
    "non_value_research_only": True,
    "independent_devices_proven": False,
    "external_retention_proven": False,
    "distributed_rollback_immunity_proven": False,
    "independent_audit_completed": False,
    "mainnet_active": False,
    "economic_activation": False,
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canon(obj):
    return bundle.json_canonical(obj)


def decode(raw, limit):
    return bundle.decode(raw, limit)


def hexstr(value, length=64):
    need(
        type(value) is str
        and re.fullmatch(
            "[0-9a-f]{" + str(length) + "}",
            value,
        ) is not None,
        "Invalid hexadecimal commitment",
    )
    return value


def equal(a, b):
    need(
        type(a) is str
        and type(b) is str
        and hmac.compare_digest(a, b),
        "Commitment mismatch",
    )


def private_dir(path):
    info = Path(path).lstat()

    need(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.getuid()
        and info.st_mode & 0o077 == 0,
        "Private owned directory required",
    )


def read(path, limit, private=False):
    path = Path(path).absolute()

    parent = path.parent.lstat()

    need(
        stat.S_ISDIR(parent.st_mode),
        "Unsafe parent directory",
    )

    if private:
        private_dir(path.parent)

    fd = os.open(
        path,
        os.O_RDONLY
        | os.O_NOFOLLOW
        | os.O_NONBLOCK,
    )

    try:
        before = os.fstat(fd)

        need(
            stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1
            and 0 < before.st_size <= limit,
            "Unsafe or oversized file",
        )

        if private:
            need(
                before.st_uid == os.getuid()
                and before.st_mode & 0o077 == 0,
                "Unsafe private file",
            )

        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(limit + 1)

        after = os.fstat(fd)

        need(
            len(raw) == before.st_size
            and after.st_size == before.st_size
            and after.st_mtime_ns == before.st_mtime_ns
            and after.st_ctime_ns == before.st_ctime_ns,
            "File changed during read",
        )

        return raw

    finally:
        os.close(fd)


def write_new(path, raw):
    fd = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | os.O_NOFOLLOW,
        0o600,
    )

    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def load_config(path):
    obj = gate.strict_json(read(path, 65536))
    need(type(obj) is dict, "Object required")
    return obj


def openssl(*args):
    result = subprocess.run(
        ["openssl", *map(str, args)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    )

    need(
        result.returncode == 0,
        "OpenSSL rejected operation",
    )

    return result.stdout


def public_der(raw, private=False):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "key.pem"
        write_new(path, raw)

        if private:
            der = openssl(
                "pkey", "-in", path,
                "-passin", "pass:",
                "-pubout", "-outform", "DER",
            )
        else:
            der = openssl(
                "pkey", "-pubin", "-in", path,
                "-pubout", "-outform", "DER",
            )

        need(
            len(der) == 44
            and der.startswith(ED25519),
            "Ed25519 required",
        )

        return der


def validate(cfg, challenge):
    hexstr(challenge)

    need(
        challenge != "0" * 64,
        "Zero challenge rejected",
    )

    for field in PIN_FIELDS:
        hexstr(
            cfg[field],
            40 if field == "expected_source" else 64,
        )

    hexstr(cfg["anchor_pin"])


def identities(cfg):
    raw = recovery.read_pinned(
        cfg["anchor_public"],
        cfg["anchor_pin"],
        MAX_KEY,
    )

    recipient = recovery.read_pinned(
        cfg["recipient_public"],
        cfg["recipient_pin"],
        MAX_KEY,
        True,
    )

    der = public_der(raw)

    need(
        der != public_der(recipient),
        "Anchor and recipient keys must differ",
    )

    return raw, der


def scope(cfg):
    return sha(canon({
        "kind": FORMAT,
        "pins": {
            field: cfg[field]
            for field in PIN_FIELDS
        },
        "anchor_pin": cfg["anchor_pin"],
    }))


def recovery_report(cfg):
    original = recovery.collect(
        SimpleNamespace(**cfg)
    )

    with tempfile.TemporaryDirectory(
        prefix="auneya-v126-"
    ) as temp:

        root = Path(temp)
        args = dict(cfg)

        for name, raw in original.items():
            path = root / name
            write_new(path, raw)
            args[name] = str(path)

        report = recovery.run(
            SimpleNamespace(**args)
        )

    need(
        report["format"]
        == "auneya-rollback-recovery-v1.25"
        and report["status"]
        == "LOCAL_ROLLBACK_RECOVERY_VERIFIED",
        "Unexpected recovery verdict",
    )

    for flag in (
        "signed_predecessor_verified",
        "dual_runtime_artifacts_verified",
        "stale_replay_rejected",
        "latest_capsule_idempotent",
        "simulated_rollback_detected_by_external_pin",
        "rolled_back_state_accepts_old_head",
        "pinned_floor_recovered",
        "post_recovery_replay_rejected",
        "original_inputs_unchanged",
    ):
        need(
            report.get(flag) is True,
            "Missing recovery evidence: " + flag,
        )

    for name, value in BOUNDARIES.items():
        need(
            report.get(name) is value,
            "Unsupported assurance claim",
        )

    return report


def body_for(cfg, challenge, report):
    validate(cfg, challenge)

    body = {
        "format": FORMAT,
        "challenge": challenge,
        "source_commit": cfg["expected_source"],
        "anchor_pin": cfg["anchor_pin"],
        "recipient_pin": cfg["recipient_pin"],
        "trust_sha256": cfg["expected_trust"],
        "recovery_sha256": sha(canon(report)),
    }

    for field in (
        "chain_id",
        "old_sequence",
        "new_sequence",
        "old_anchor_sha256",
        "new_anchor_sha256",
        "old_floor_sha256",
        "new_floor_sha256",
    ):
        body[field] = report[field]

    body.update(BOUNDARIES)

    return body


def issue(cfg, challenge, private_path):
    validate(cfg, challenge)

    public, der = identities(cfg)

    private = read(
        private_path, MAX_KEY, True
    )

    need(
        public_der(private, True) == der,
        "Private key mismatch",
    )

    report = recovery_report(cfg)
    body = body_for(cfg, challenge, report)

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        write_new(root / "private.pem", private)
        write_new(
            root / "message",
            DOMAIN + canon(body),
        )

        signature = openssl(
            "pkeyutl",
            "-sign",
            "-inkey", root / "private.pem",
            "-passin", "pass:",
            "-rawin",
            "-in", root / "message",
        )

    need(
        len(signature) == 64,
        "Invalid Ed25519 signature",
    )

    raw = canon({
        "body": body,
        "signature": signature.hex(),
    })

    authenticate(cfg, challenge, raw)

    return raw


def authenticate(cfg, challenge, raw):
    validate(cfg, challenge)

    receipt = decode(raw, MAX_RECEIPT)

    need(
        type(receipt) is dict
        and set(receipt) == {"body", "signature"}
        and type(receipt["body"]) is dict,
        "Invalid receipt",
    )

    body = receipt["body"]
    signature = hexstr(receipt["signature"], 128)

    for name, expected in (
        ("format", FORMAT),
        ("challenge", challenge),
        ("source_commit", cfg["expected_source"]),
        ("anchor_pin", cfg["anchor_pin"]),
        ("recipient_pin", cfg["recipient_pin"]),
        ("trust_sha256", cfg["expected_trust"]),
    ):
        equal(body.get(name), expected)

    public, _ = identities(cfg)

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)

        write_new(root / "public.pem", public)
        write_new(
            root / "message",
            DOMAIN + canon(body),
        )
        write_new(
            root / "signature",
            bytes.fromhex(signature),
        )

        openssl(
            "pkeyutl",
            "-verify",
            "-pubin",
            "-inkey", root / "public.pem",
            "-rawin",
            "-in", root / "message",
            "-sigfile", root / "signature",
        )

    return body


def verify(cfg, challenge, raw):
    actual = authenticate(
        cfg, challenge, raw
    )

    expected = body_for(
        cfg,
        challenge,
        recovery_report(cfg),
    )

    need(
        hmac.compare_digest(
            canon(actual), canon(expected)
        ),
        "Recovery evidence mismatch",
    )

    return actual


def verdict(body, raw):
    return {
        "status": "SIGNED_RECOVERY_VERIFIED",
        "receipt_sha256": sha(raw),
        "body": body,
        **BOUNDARIES,
    }


def cli(main):
    try:
        result = main()

        if result is not None:
            print(json.dumps(
                result, sort_keys=True
            ))

    except Exception as exc:
        print(
            "REJECTED: " + str(exc),
            file=sys.stderr,
        )
        raise SystemExit(2)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )
    sub = parser.add_subparsers(
        dest="command", required=True
    )

    p = sub.add_parser("issue")
    for field in (
        "config", "challenge",
        "private_key", "output",
    ):
        p.add_argument(field)

    p = sub.add_parser("verify")
    for field in (
        "config", "challenge", "receipt",
    ):
        p.add_argument(field)

    args = parser.parse_args()
    cfg = load_config(args.config)

    if args.command == "issue":
        raw = issue(
            cfg,
            args.challenge,
            args.private_key,
        )

        write_new(args.output, raw)

        return {
            "status": "RECEIPT_CREATED",
            "sha256": sha(raw),
            **BOUNDARIES,
        }

    raw = read(args.receipt, MAX_RECEIPT)

    return verdict(
        verify(cfg, args.challenge, raw),
        raw,
    )


if __name__ == "__main__":
    cli(main)
