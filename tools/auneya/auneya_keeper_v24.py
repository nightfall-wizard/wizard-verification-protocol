#!/usr/bin/env python3
"""AUNEYA v2.4 signed keeper heads.

Experimental non-value research.
A signature does not establish independent retention.
"""

import argparse
import os
import stat
import subprocess
import tempfile
from pathlib import Path

import auneya_proof_v20 as proof
import auneya_catchup_v23 as catchup

VERSION = "2.4"
FORMAT = "auneya-signed-keeper-head-v24"
BODY_FORMAT = "auneya-keeper-head-v24"
DOMAIN = b"AUNEYA-KEEPER-HEAD-V24\x00"

BODY_FIELDS = (
    "format",
    "policy",
    "keeper",
    "sequence",
    "checkpoint",
    "floor",
    "certificate",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_private_key(path):
    path = Path(path)
    info = path.lstat()

    require(
        stat.S_ISREG(info.st_mode),
        "Private key must be a regular file",
    )

    require(
        info.st_uid == os.getuid()
        and info.st_mode & 0o077 == 0
        and info.st_nlink == 1,
        "Private key must be private and unlinked",
    )

    return path


def message(body):
    return DOMAIN + proof.canon(body)


def make_body(certificate, policy, pin, keeper):
    proof.hash_field(keeper)

    require(
        len(proof.canon(certificate))
        <= proof.MAX_DOCUMENT,
        "Certificate size exceeded",
    )

    result = proof.verify_certificate(
        certificate,
        policy,
        pin,
    )

    sequence = result["sequence"]
    checkpoint = result["checkpoint"]

    return {
        "format": BODY_FORMAT,
        "policy": pin,
        "keeper": keeper,
        "sequence": sequence,
        "checkpoint": checkpoint,
        "floor": catchup.floor_id(
            pin,
            sequence,
            checkpoint,
        ),
        "certificate": proof.digest(
            "AUNEYA-KEEPER-CERTIFICATE-V24",
            certificate,
        ),
    }


def sign_head(certificate, policy, pin, private_key):
    private_key = validate_private_key(private_key)

    public = proof.public_key(private_key)
    keeper = proof.signer_id(public)

    body = make_body(
        certificate,
        policy,
        pin,
        keeper,
    )

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "message"
        path.write_bytes(message(body))

        signature = proof.openssl(
            "pkeyutl",
            "-sign",
            "-rawin",
            "-inkey",
            private_key,
            "-in",
            path,
        )

    require(
        len(signature) == 64,
        "Invalid Ed25519 signature length",
    )

    return {
        "format": FORMAT,
        "body": body,
        "public_key": public,
        "signature": signature.hex(),
    }


def verify_head(
    head,
    certificate,
    policy,
    pin,
    expected_keeper,
    expected_floor,
):
    proof.hash_field(pin)
    proof.hash_field(expected_keeper)
    proof.hash_field(expected_floor)

    proof.exact(
        head,
        (
            "format",
            "body",
            "public_key",
            "signature",
        ),
    )

    require(
        head["format"] == FORMAT,
        "Unsupported keeper head format",
    )

    body = head["body"]

    proof.exact(body, BODY_FIELDS)

    require(
        body["format"] == BODY_FORMAT,
        "Unsupported keeper body",
    )

    public = head["public_key"]

    require(
        proof.signer_id(public) == expected_keeper,
        "Untrusted keeper identity",
    )

    require(
        body["keeper"] == expected_keeper,
        "Keeper identity mismatch",
    )

    expected = make_body(
        certificate,
        policy,
        pin,
        expected_keeper,
    )

    require(
        proof.canon(body) == proof.canon(expected),
        "Certificate or head commitment mismatch",
    )

    require(
        body["floor"] == expected_floor,
        "External floor mismatch or stale head",
    )

    signature = proof.hexbytes(
        head["signature"],
        64,
    )

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        key = root / "public.der"
        data = root / "message"
        sig = root / "signature"

        key.write_bytes(bytes.fromhex(public))
        data.write_bytes(message(body))
        sig.write_bytes(signature)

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
                "Invalid keeper signature"
            ) from None

    return {
        "format": "auneya-keeper-report-v24",
        "research_version": VERSION,
        "status": "SIGNED_KEEPER_HEAD_VERIFIED",
        "policy": pin,
        "keeper": expected_keeper,
        "sequence": body["sequence"],
        "checkpoint": body["checkpoint"],
        "floor": body["floor"],
        "certificate": body["certificate"],
        "head_commitment": proof.digest(
            "AUNEYA-SIGNED-HEAD-V24",
            head,
        ),
        "external_floor_matched": True,
        "freshness_proven": False,
        "persistent_retention_proven": False,
        "external_retention_proven": False,
        "physical_independence_proven": False,
        "evidence_truth_proven": False,
        "global_consensus_proven": False,
        "independent_audit_proven": False,
        "production_ready": False,
        "economic_activation": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="AUNEYA " + VERSION,
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    keygen = commands.add_parser("keygen")
    keygen.add_argument("private")
    keygen.add_argument("public")

    for name in ("sign", "verify"):
        command = commands.add_parser(name)

        command.add_argument(
            "--certificate",
            required=True,
        )
        command.add_argument(
            "--policy",
            required=True,
        )
        command.add_argument(
            "--pin",
            required=True,
        )

        if name == "sign":
            command.add_argument(
                "--private-key",
                required=True,
            )
        else:
            command.add_argument(
                "--head",
                required=True,
            )
            command.add_argument(
                "--keeper",
                required=True,
            )
            command.add_argument(
                "--floor",
                required=True,
            )

    args = parser.parse_args()

    try:
        if args.command == "keygen":
            result = proof.keygen(
                args.private,
                args.public,
            )
        else:
            certificate = catchup.load_document(
                args.certificate
            )

            policy = catchup.load_document(
                args.policy
            )

            if args.command == "sign":
                result = sign_head(
                    certificate,
                    policy,
                    args.pin,
                    args.private_key,
                )
            else:
                result = verify_head(
                    catchup.load_document(args.head),
                    certificate,
                    policy,
                    args.pin,
                    args.keeper,
                    args.floor,
                )

        proof.output(result)

    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        RecursionError,
        subprocess.SubprocessError,
    ) as exc:
        parser.exit(
            1,
            "REJECTED: " + str(exc) + "\n",
        )


if __name__ == "__main__":
    main()
