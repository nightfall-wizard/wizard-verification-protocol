#!/usr/bin/env python3
"""Authenticated offline rollback and recovery conformance.

AUNEYA v1.25 research implementation.

Original recipient artifacts are never modified.
All simulated state changes occur in private temporary storage.
"""

import argparse
import hashlib
import hmac
import os
import stat
import subprocess
import sys
import tempfile

from pathlib import Path
from types import SimpleNamespace

import auneya_capsule_v112 as capsule
import auneya_fieldtrial_v122 as fieldtrial
import auneya_gate4_bundle_v118 as bundle


FORMAT = "auneya-rollback-recovery-v1.25"

LIMITS = {
    "trust": 32768,
    "recipient_public": 16384,
    "capsule": 3 * 1024 * 1024,
    "ack": 16384,
    "floor": 4096,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, expected, limit, private=False):
    """Bounded regular-file read with external SHA-256 pin."""

    fieldtrial.expected(expected, "input commitment")

    path = Path(path).absolute()
    parent = path.parent.lstat()

    require(
        stat.S_ISDIR(parent.st_mode)
        and not stat.S_ISLNK(parent.st_mode),
        "Unsafe input directory",
    )

    if private:
        require(
            parent.st_mode & 0o077 == 0,
            "Private directory required",
        )

    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )

    fd = os.open(path, flags)

    try:
        before = os.fstat(fd)

        require(
            stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1
            and 0 < before.st_size <= limit,
            "Unsafe or oversized input",
        )

        if private:
            require(
                before.st_mode & 0o077 == 0,
                "Private file required",
            )

        with os.fdopen(os.dup(fd), "rb") as stream:
            raw = stream.read(limit + 1)

        after = os.fstat(fd)

        def identity(info):
            return (
                info.st_dev,
                info.st_ino,
                info.st_size,
                info.st_mtime_ns,
                info.st_ctime_ns,
            )

        require(
            len(raw) == before.st_size
            and identity(before) == identity(after),
            "Input changed during read",
        )

    finally:
        os.close(fd)

    require(
        hmac.compare_digest(sha(raw), expected),
        "External SHA-256 commitment mismatch",
    )

    return raw


def private_copy(path, raw):
    """Create or replace only an internal scratch artifact."""

    path.write_bytes(raw)
    path.chmod(0o600)
    return path


def verify_snapshot(
    args,
    label,
    directory,
    snapshot,
    public_path,
):
    files = {}

    for name in ("capsule", "ack", "floor"):
        files[name] = private_copy(
            directory / f"{label}-{name}.json",
            snapshot[f"{label}_{name}"],
        )

    report = fieldtrial.run(
        SimpleNamespace(
            trust=str(args.trust),
            capsule=str(files["capsule"]),
            ack=str(files["ack"]),
            floor=str(files["floor"]),
            recipient_public=str(public_path),
            recipient_pin=args.recipient_pin,
            expected_trust=args.expected_trust,
            expected_capsule=getattr(
                args, f"expected_{label}_capsule"
            ),
            expected_ack=getattr(
                args, f"expected_{label}_ack"
            ),
            expected_floor=getattr(
                args, f"expected_{label}_floor"
            ),
        )
    )

    for flag in (
        "python_quorum_verified",
        "node_quorum_verified",
        "python_ack_verified",
        "node_ack_verified",
        "inputs_unchanged",
        "non_value_research_only",
    ):
        require(
            report.get(flag) is True,
            "Missing verification result: " + flag,
        )

    for flag in (
        "independent_devices_proven",
        "external_retention_proven",
        "real_rollback_experiment_proven",
        "mainnet_active",
        "economic_activation",
        "independent_audit_completed",
    ):
        require(
            report.get(flag) is False,
            "Unsafe assurance claim: " + flag,
        )

    return report, files


def collect(args):
    descriptors = {
        "trust": (
            args.trust,
            args.expected_trust,
            LIMITS["trust"],
            True,
        ),
        "recipient_public": (
            args.recipient_public,
            args.recipient_pin,
            LIMITS["recipient_public"],
            True,
        ),
    }

    for label in ("old", "new"):
        for name in ("capsule", "ack", "floor"):
            key = f"{label}_{name}"

            descriptors[key] = (
                getattr(args, key),
                getattr(args, "expected_" + key),
                LIMITS[name],
                name == "floor",
            )

    return {
        key: read_pinned(*params)
        for key, params in descriptors.items()
    }


def run(args):
    inputs = collect(args)

    with tempfile.TemporaryDirectory(
        prefix="auneya-v125-recovery-"
    ) as temp:

        root = Path(temp)
        root.chmod(0o700)

        public = private_copy(
            root / "recipient-public.pem",
            inputs["recipient_public"],
        )

        old, old_files = verify_snapshot(
            args, "old", root, inputs, public
        )

        new, new_files = verify_snapshot(
            args, "new", root, inputs, public
        )

        require(
            old["chain_id"] == new["chain_id"]
            and old["trust_sha256"] == new["trust_sha256"]
            and old["recipient_pin"] == new["recipient_pin"],
            "Different chain or recipient trust identity",
        )

        require(
            int(new["sequence_decimal"])
            == int(old["sequence_decimal"]) + 1,
            "Non-contiguous signed sequence",
        )

        require(
            old["floor_status"] in (
                "initialized", "advanced"
            )
            and new["floor_status"] == "advanced",
            "Actual signed floor advancement required",
        )

        current = capsule.strict_bytes(
            inputs["new_capsule"]
        )

        predecessor = current.get("previous")

        require(
            isinstance(predecessor, dict)
            and isinstance(
                predecessor.get("anchor_b64"), str
            ),
            "Signed predecessor missing",
        )

        predecessor_bytes = capsule.decoded(
            predecessor["anchor_b64"],
            1024 * 1024,
        )

        require(
            sha(predecessor_bytes)
            == old["anchor_sha256"],
            "Predecessor does not match old signed anchor",
        )

        scratch = private_copy(
            root / "scratch-floor.json",
            inputs["new_floor"],
        )

        # A. Old authenticated capsule must be rejected
        # against the newer intact recipient floor.

        try:
            capsule.verify_capsule(
                args.trust,
                old_files["capsule"],
                scratch,
            )

        except ValueError as exc:
            require(
                "STALE" in str(exc),
                "Unexpected rejection instead of stale replay",
            )

        else:
            raise ValueError(
                "SECURITY FAILURE: stale replay accepted"
            )

        require(
            scratch.read_bytes() == inputs["new_floor"],
            "Rejected replay changed the recipient floor",
        )

        # B. Latest capsule must be idempotent.

        current_result = capsule.verify_capsule(
            args.trust,
            new_files["capsule"],
            scratch,
        )

        require(
            current_result["floor_status"] == "unchanged"
            and scratch.read_bytes() == inputs["new_floor"],
            "Latest capsule is not idempotent",
        )

        # C. Deliberately restore an old local floor.
        # This is a simulation, not physical-device evidence.

        private_copy(
            scratch,
            inputs["old_floor"],
        )

        require(
            sha(scratch.read_bytes())
            != args.expected_new_floor,
            "External floor pin failed to detect rollback",
        )

        stale_state_result = capsule.verify_capsule(
            args.trust,
            old_files["capsule"],
            scratch,
        )

        require(
            stale_state_result["floor_status"] == "unchanged",
            "Unexpected old-floor behavior",
        )

        require(
            scratch.read_bytes() == inputs["old_floor"],
            "Old floor changed unexpectedly",
        )

        # D. Recover using the authentic successor.

        recovered = capsule.verify_capsule(
            args.trust,
            new_files["capsule"],
            scratch,
        )

        require(
            recovered["floor_status"] == "advanced",
            "Recovery did not advance the old floor",
        )

        require(
            scratch.read_bytes() == inputs["new_floor"]
            and sha(scratch.read_bytes())
            == args.expected_new_floor,
            "Recovery does not reproduce pinned new floor",
        )

        # E. Recovered state must again reject stale evidence.

        try:
            capsule.verify_capsule(
                args.trust,
                old_files["capsule"],
                scratch,
            )

        except ValueError as exc:
            require(
                "STALE" in str(exc),
                "Incorrect post-recovery rejection",
            )

        else:
            raise ValueError(
                "SECURITY FAILURE: replay after recovery"
            )

        require(
            scratch.read_bytes() == inputs["new_floor"],
            "Recovered floor modified by stale replay",
        )

    # Recheck original inputs before returning evidence.

    require(
        collect(args) == inputs,
        "Original inputs changed",
    )

    return {
        "format": FORMAT,
        "status": "LOCAL_ROLLBACK_RECOVERY_VERIFIED",
        "chain_id": new["chain_id"],
        "old_sequence": old["sequence_decimal"],
        "new_sequence": new["sequence_decimal"],
        "trust_sha256": args.expected_trust,
        "recipient_pin": args.recipient_pin,
        "old_anchor_sha256": old["anchor_sha256"],
        "new_anchor_sha256": new["anchor_sha256"],
        "old_ack_sha256": args.expected_old_ack,
        "new_ack_sha256": args.expected_new_ack,
        "old_capsule_sha256": args.expected_old_capsule,
        "new_capsule_sha256": args.expected_new_capsule,
        "old_floor_sha256": args.expected_old_floor,
        "new_floor_sha256": args.expected_new_floor,
        "old_report_sha256": sha(
            bundle.json_canonical(old)
        ),
        "new_report_sha256": sha(
            bundle.json_canonical(new)
        ),
        "signed_predecessor_verified": True,
        "dual_runtime_artifacts_verified": True,
        "stale_replay_rejected": True,
        "latest_capsule_idempotent": True,
        "simulated_rollback_detected_by_external_pin": True,
        "rolled_back_state_accepts_old_head": True,
        "pinned_floor_recovered": True,
        "post_recovery_replay_rejected": True,
        "original_inputs_unchanged": True,
        "independent_devices_proven": False,
        "external_retention_proven": False,
        "real_rollback_experiment_proven": False,
        "real_outage_experiment_proven": False,
        "distributed_rollback_immunity_proven": False,
        "independent_audit_completed": False,
        "mainnet_active": False,
        "economic_activation": False,
        "non_value_research_only": True,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    for name in (
        "trust",
        "recipient-public",
        "recipient-pin",
        "expected-trust",
    ):
        parser.add_argument(
            "--" + name, required=True
        )

    for label in ("old", "new"):
        for name in ("capsule", "ack", "floor"):

            parser.add_argument(
                f"--{label}-{name}",
                required=True,
            )

            parser.add_argument(
                f"--expected-{label}-{name}",
                required=True,
            )

    parser.add_argument("--report")
    args = parser.parse_args()

    try:
        raw = bundle.json_canonical(run(args))

        if args.report:
            bundle.secure_write(
                args.report, raw
            )

        sys.stdout.buffer.write(raw)

    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:

        parser.exit(
            2,
            "REJECTED: " + str(exc) + "\n",
        )


if __name__ == "__main__":
    main()
