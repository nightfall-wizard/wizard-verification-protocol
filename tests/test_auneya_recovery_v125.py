"""AUNEYA v1.25 real-signature local recovery tests."""

import hashlib
import json
import sys
import unittest

from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]

sys.path[:0] = [
    str(ROOT / "tests"),
    str(ROOT / "tools/auneya"),
]

import auneya_capsule_v112 as capsule
import auneya_gate3_receipt_v113 as ack
import auneya_peer_gate_v16 as gate
import auneya_recovery_v125 as recovery
import auneya_witness_v110 as witness

from test_auneya_gate3_receipt_v113 import (
    Gate3AcceptanceTests,
)


def sha(path):
    return hashlib.sha256(
        Path(path).read_bytes()
    ).hexdigest()


class RecoveryTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        fx = Gate3AcceptanceTests(
            "test_signed_acceptance_and_verification"
        )

        cls.fx = fx

        try:
            fx.setUp()
            fx.issue()

            portable = fx.fx
            fixture = portable.fx
            root = portable.root

            old_floor = root / "v125-old-floor.json"

            old_floor.write_bytes(
                portable.floor.read_bytes()
            )

            old_floor.chmod(0o600)

            # Create an authentic second signed checkpoint.

            fixture.commit(fixture.db, 2)

            new_anchor = fixture.checkpoint(
                fixture.db,
                "v125-anchor-2.json",
                fixture.a1,
            )

            receipts = []

            for idx, keys in enumerate(fixture.keepers):
                private, public, pin = keys

                receipt = root / (
                    f"v125-keeper-{idx}.json"
                )

                witness.accept(
                    fixture.root /
                    f"keeper-initial-{idx}.sqlite",
                    new_anchor,
                    fixture.pub,
                    fixture.apin,
                    private,
                    public,
                    pin,
                    receipt,
                    fixture.r1[idx][1],
                )

                receipts.append((pin, receipt))

            new_bundle = fixture.bundle(
                "v125-bundle-2.json",
                new_anchor,
                receipts,
            )

            new_capsule = root / "v125-capsule-2.json"

            capsule.export_capsule(
                fixture.trust,
                new_bundle,
                new_capsule,
                fixture.b1,
            )

            new_ack = root / "v125-ack-2.json"

            ack.issue(
                fixture.trust,
                new_capsule,
                portable.floor,
                fx.private,
                fx.public,
                fx.pin,
                new_ack,
            )

            cls.paths = {
                "trust": fixture.trust,
                "recipient_public": fx.public,
                "old_capsule": portable.path,
                "old_ack": fx.path,
                "old_floor": old_floor,
                "new_capsule": new_capsule,
                "new_ack": new_ack,
                "new_floor": portable.floor,
            }

            cls.params = {
                key: str(value)
                for key, value in cls.paths.items()
            }

            cls.params["recipient_pin"] = fx.pin

            cls.params.update({
                "expected_" + key: sha(value)
                for key, value in cls.paths.items()
                if key != "recipient_public"
            })

        except BaseException:
            fx.doCleanups()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.fx.doCleanups()

    def run_recovery(self, **changes):
        return recovery.run(
            SimpleNamespace(
                **(self.params | changes)
            )
        )

    def test_authentic_recovery_and_determinism(self):
        before = {
            k: sha(v)
            for k, v in self.paths.items()
        }

        first = self.run_recovery()
        second = self.run_recovery()

        self.assertEqual(first, second)

        self.assertEqual(
            first["old_sequence"], "1"
        )

        self.assertEqual(
            first["new_sequence"], "2"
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
            self.assertIs(first[flag], True)

        for flag in (
            "independent_devices_proven",
            "external_retention_proven",
            "real_rollback_experiment_proven",
            "distributed_rollback_immunity_proven",
            "mainnet_active",
            "economic_activation",
            "independent_audit_completed",
        ):
            self.assertIs(first[flag], False)

        self.assertEqual(
            before,
            {
                k: sha(v)
                for k, v in self.paths.items()
            },
        )

    def test_all_wrong_external_pins_rejected(self):

        for key in self.params:

            if (
                key.startswith("expected_")
                or key == "recipient_pin"
            ):
                wrong = "f" * 64

                if self.params[key] == wrong:
                    wrong = "e" * 64

                with self.subTest(key=key):
                    with self.assertRaises(ValueError):
                        self.run_recovery(
                            **{key: wrong}
                        )

    def test_stale_head_cannot_be_successor(self):
        changes = {}

        for item in ("capsule", "ack", "floor"):
            changes[f"new_{item}"] = (
                self.params[f"old_{item}"]
            )

            changes[f"expected_new_{item}"] = (
                self.params[f"expected_old_{item}"]
            )

        with self.assertRaises(ValueError):
            self.run_recovery(**changes)

    def test_forged_ack_with_fresh_digest_rejected(self):

        original = self.paths["new_ack"]

        data = json.loads(
            original.read_bytes()
        )

        data["body"]["sequence"] += 1

        forged = original.parent / "v125-forged-ack.json"

        forged.write_bytes(
            gate.canonical(data) + b"\n"
        )

        forged.chmod(0o600)

        try:
            with self.assertRaises(ValueError):
                self.run_recovery(
                    new_ack=str(forged),
                    expected_new_ack=sha(forged),
                )
        finally:
            forged.unlink(missing_ok=True)

    def test_modified_floor_with_fresh_digest_rejected(self):

        original = self.paths["new_floor"]

        data = json.loads(
            original.read_bytes()
        )

        data["sequence"] += 1

        forged = original.parent / "v125-forged-floor.json"

        forged.write_bytes(
            gate.canonical(data) + b"\n"
        )

        forged.chmod(0o600)

        try:
            with self.assertRaises(ValueError):
                self.run_recovery(
                    new_floor=str(forged),
                    expected_new_floor=sha(forged),
                )
        finally:
            forged.unlink(missing_ok=True)

    def test_symlink_and_fifo_rejected(self):

        original = self.paths["new_ack"]

        symlink = original.parent / "v125-link.json"
        fifo = original.parent / "v125-fifo.json"

        import os

        try:
            symlink.symlink_to(original)
            os.mkfifo(fifo, 0o600)

            with self.assertRaises(OSError):
                self.run_recovery(
                    new_ack=str(symlink)
                )

            with self.assertRaises(ValueError):
                self.run_recovery(
                    new_ack=str(fifo)
                )

        finally:
            symlink.unlink(missing_ok=True)
            fifo.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
