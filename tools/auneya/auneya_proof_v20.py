#!/usr/bin/env python3
"""AUNEYA v2.0 portable signed proof certificates."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile

from pathlib import Path

VERSION = "2.0"
MAX_DOCUMENT = 262144
MAX_SIGNERS = 32
MAX_SEQUENCE = 9007199254740991
ZERO = "0" * 64
SPKI_PREFIX = bytes.fromhex("302a300506032b6570032100")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def canon(value):
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(domain, value):
    return sha(domain.encode("ascii") + b"\x00" + canon(value))


def hexbytes(value, size):
    need(
        type(value) is str
        and len(value) == size * 2
        and all(c in "0123456789abcdef" for c in value),
        "Invalid hexadecimal field",
    )
    return bytes.fromhex(value)


def hash_field(value):
    hexbytes(value, 32)
    return value


def exact(value, fields):
    need(
        type(value) is dict and set(value) == set(fields),
        "Unexpected object fields",
    )


def unique_pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "Duplicate JSON field")
        result[key] = value
    return result


def decode(raw):
    need(
        type(raw) is bytes and 0 < len(raw) <= MAX_DOCUMENT,
        "Invalid document size",
    )

    value = json.loads(
        raw.decode("ascii"),
        object_pairs_hook=unique_pairs,
    )

    canonical = canon(value)

    need(
        raw in (canonical, canonical + b"\n"),
        "Non-canonical document",
    )

    return value


def load(path):
    with open(path, "rb") as stream:
        return decode(stream.read(MAX_DOCUMENT + 1))


def output(value):
    print(canon(value).decode("ascii"))


def openssl(*args, data=None):
    return subprocess.run(
        ["openssl", *map(str, args)],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=15,
        check=True,
    ).stdout


def write_new(path, raw, mode=0o600):
    fd = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        mode,
    )

    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def public_key(private_key):
    raw = openssl(
        "pkey", "-in", private_key,
        "-pubout", "-outform", "DER",
    )

    need(
        len(raw) == 44 and raw.startswith(SPKI_PREFIX),
        "Ed25519 key required",
    )

    return raw.hex()


def keygen(private_key, public_path):
    private = openssl(
        "genpkey", "-algorithm", "ED25519"
    )

    write_new(private_key, private)

    raw = bytes.fromhex(public_key(private_key))

    write_new(public_path, raw, 0o644)

    return {
        "signer": sha(raw),
        "public_key": raw.hex(),
    }


def signer_id(key):
    raw = hexbytes(key, 44)

    need(
        raw.startswith(SPKI_PREFIX),
        "Invalid Ed25519 SPKI key",
    )

    return sha(raw)


def make_policy(network, keys):
    hash_field(network)

    need(network != ZERO, "Invalid network identifier")

    need(
        3 <= len(keys) <= MAX_SIGNERS,
        "Signer roster out of bounds",
    )

    signers = {
        signer_id(key): key for key in keys
    }

    need(
        len(signers) == len(keys),
        "Duplicate signing identity",
    )

    return {
        "format": "auneya-policy-v2",
        "network": network,
        "threshold": 2 * len(keys) // 3 + 1,
        "signers": signers,
    }


def validate_policy(policy, expected_pin):
    exact(
        policy,
        ("format", "network", "threshold", "signers"),
    )

    need(
        type(policy["signers"]) is dict,
        "Invalid signer roster",
    )

    rebuilt = make_policy(
        policy["network"],
        list(policy["signers"].values()),
    )

    need(
        canon(rebuilt) == canon(policy),
        "Invalid quorum policy",
    )

    hash_field(expected_pin)

    need(
        policy_id(policy) == expected_pin,
        "Untrusted policy commitment",
    )

    return policy["signers"]


def policy_id(policy):
    return digest("AUNEYA-POLICY-V2", policy)


def statement(policy_pin, sequence, previous, evidence):
    result = {
        "format": "auneya-checkpoint-v2",
        "policy": policy_pin,
        "sequence": sequence,
        "previous": previous,
        "evidence": evidence,
    }

    validate_statement(result, policy_pin)

    return result


def validate_statement(body, expected_pin):
    exact(
        body,
        ("format", "policy", "sequence", "previous", "evidence"),
    )

    need(
        body["format"] == "auneya-checkpoint-v2",
        "Unsupported checkpoint format",
    )

    need(
        hash_field(body["policy"]) == hash_field(expected_pin),
        "Policy mismatch",
    )

    sequence = body["sequence"]

    need(
        type(sequence) is int
        and 1 <= sequence <= MAX_SEQUENCE,
        "Invalid checkpoint sequence",
    )

    previous = hash_field(body["previous"])
    evidence = hash_field(body["evidence"])

    need(evidence != ZERO, "Invalid evidence commitment")

    need(
        (sequence == 1) == (previous == ZERO),
        "Invalid genesis linkage",
    )

    return body


def checkpoint_id(body):
    return digest("AUNEYA-CHECKPOINT-V2", body)


def signing_message(body):
    return b"AUNEYA-VOTE-V2\x00" + canon(body)


def sign_raw(body, private_key):
    signer = signer_id(public_key(private_key))

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "message"
        path.write_bytes(signing_message(body))

        signature = openssl(
            "pkeyutl", "-sign", "-rawin",
            "-inkey", private_key,
            "-in", path,
        )

    need(len(signature) == 64, "Invalid signature length")

    return {
        "signer": signer,
        "signature": signature.hex(),
    }


def verify_vote(body, vote, keys):
    exact(vote, ("signer", "signature"))

    signer = hash_field(vote["signer"])
    signature = hexbytes(vote["signature"], 64)

    need(signer in keys, "Unauthorized signer")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        key = root / "public.der"
        message = root / "message"
        sig = root / "signature"

        key.write_bytes(bytes.fromhex(keys[signer]))
        message.write_bytes(signing_message(body))
        sig.write_bytes(signature)

        try:
            openssl(
                "pkeyutl", "-verify", "-rawin",
                "-pubin", "-keyform", "DER",
                "-inkey", key,
                "-in", message,
                "-sigfile", sig,
            )
        except subprocess.CalledProcessError:
            raise ValueError("Invalid Ed25519 signature") from None

    return signer


def certificate(body, votes, policy, expected_pin):
    keys = validate_policy(policy, expected_pin)
    validate_statement(body, expected_pin)

    need(
        type(votes) is list
        and policy["threshold"] <= len(votes) <= len(keys),
        "Insufficient or excessive quorum",
    )

    verified = set()

    for vote in votes:
        signer = verify_vote(body, vote, keys)

        need(
            signer not in verified,
            "Duplicate witness",
        )

        verified.add(signer)

    return {
        "format": "auneya-certificate-v2",
        "statement": body,
        "votes": sorted(votes, key=lambda v: v["signer"]),
    }


def verify_certificate(cert, policy, expected_pin):
    exact(cert, ("format", "statement", "votes"))

    rebuilt = certificate(
        cert["statement"],
        cert["votes"],
        policy,
        expected_pin,
    )

    need(
        canon(rebuilt) == canon(cert),
        "Non-canonical certificate",
    )

    return {
        "status": "QUORUM_CERTIFICATE_VERIFIED",
        "checkpoint": checkpoint_id(cert["statement"]),
        "sequence": cert["statement"]["sequence"],
        "evidence": cert["statement"]["evidence"],
        "verified_signers": len(cert["votes"]),
        "policy": expected_pin,
        "evidence_truth_proven": False,
        "independent_devices_proven": False,
        "global_consensus_proven": False,
        "economic_activation": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("keygen")
    p.add_argument("private")
    p.add_argument("public")

    p = sub.add_parser("policy")
    p.add_argument("network")
    p.add_argument("public_keys", nargs="+")

    p = sub.add_parser("policy-id")
    p.add_argument("policy")

    p = sub.add_parser("propose")
    p.add_argument("pin")
    p.add_argument("sequence", type=int)
    p.add_argument("previous")
    p.add_argument("evidence")

    p = sub.add_parser("assemble")
    p.add_argument("policy")
    p.add_argument("pin")
    p.add_argument("statement")
    p.add_argument("votes", nargs="+")

    p = sub.add_parser("verify")
    p.add_argument("policy")
    p.add_argument("pin")
    p.add_argument("certificate")

    args = parser.parse_args()

    if args.command == "keygen":
        result = keygen(args.private, args.public)

    elif args.command == "policy":
        keys = []

        for path in args.public_keys:
            with open(path, "rb") as stream:
                raw = stream.read(45)

            keys.append(raw.hex())

        result = make_policy(args.network, keys)

    elif args.command == "policy-id":
        policy = load(args.policy)
        pin = policy_id(policy)
        validate_policy(policy, pin)
        result = {"policy": pin}

    elif args.command == "propose":
        result = statement(
            args.pin,
            args.sequence,
            args.previous,
            args.evidence,
        )

    elif args.command == "assemble":
        result = certificate(
            load(args.statement),
            [load(path) for path in args.votes],
            load(args.policy),
            args.pin,
        )

    else:
        result = verify_certificate(
            load(args.certificate),
            load(args.policy),
            args.pin,
        )

    output(result)


if __name__ == "__main__":
    main()
