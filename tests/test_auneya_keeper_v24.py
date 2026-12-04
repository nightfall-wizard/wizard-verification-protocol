"""Cryptographic adversarial tests for AUNEYA v2.4."""

import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from auneya_v2_fixture import Fixture, p

import auneya_keeper_v24 as keeper
import auneya_catchup_v23 as catchup


class KeeperTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.keeper_key = cls.root / "keeper.pem"
        cls.keeper_public = cls.root / "keeper.der"

        info = p.keygen(
            cls.keeper_key,
            cls.keeper_public,
        )

        cls.identity = info["signer"]

    def setUp(self):
        self.certificate = self.cert(self.first)

        self.head = keeper.sign_head(
            self.certificate,
            self.policy,
            self.pin,
            self.keeper_key,
        )

        self.floor = catchup.floor_id(
            self.pin,
            1,
            p.checkpoint_id(self.first),
        )

    def verify(self, head=None, **changes):
        args = {
            "head": self.head if head is None else head,
            "certificate": self.certificate,
            "policy": self.policy,
            "pin": self.pin,
            "expected_keeper": self.identity,
            "expected_floor": self.floor,
        }

        args.update(changes)

        return keeper.verify_head(**args)

    def test_real_signature(self):
        result = self.verify()

        self.assertEqual(
            result["status"],
            "SIGNED_KEEPER_HEAD_VERIFIED",
        )

        self.assertTrue(
            result["external_floor_matched"]
        )

        for field in (
            "freshness_proven",
            "persistent_retention_proven",
            "external_retention_proven",
            "physical_independence_proven",
            "evidence_truth_proven",
            "global_consensus_proven",
            "independent_audit_proven",
            "production_ready",
            "economic_activation",
        ):
            self.assertIs(result[field], False)

    def test_deterministic_signature(self):
        other = keeper.sign_head(
            self.certificate,
            self.policy,
            self.pin,
            self.keeper_key,
        )
        self.assertEqual(self.head, other)

    def test_modified_signature(self):
        bad = copy.deepcopy(self.head)

        signature = bad["signature"]

        bad["signature"] = (
            ("0" if signature[0] != "0" else "1")
            + signature[1:]
        )

        with self.assertRaises(ValueError):
            self.verify(bad)

    def test_modified_body_fields(self):
        mutations = {
            "format": "unknown",
            "policy": "ab" * 32,
            "keeper": "ab" * 32,
            "sequence": 2,
            "checkpoint": "ab" * 32,
            "floor": "ab" * 32,
            "certificate": "ab" * 32,
        }

        for field, value in mutations.items():
            with self.subTest(field=field):
                bad = copy.deepcopy(self.head)
                bad["body"][field] = value

                with self.assertRaises(ValueError):
                    self.verify(bad)

    def test_wrong_keeper_pin(self):
        with self.assertRaises(ValueError):
            self.verify(
                expected_keeper="ff" * 32
            )

    def test_wrong_policy_pin(self):
        with self.assertRaises(ValueError):
            self.verify(pin="ff" * 32)

    def test_wrong_external_floor(self):
        with self.assertRaises(ValueError):
            self.verify(
                expected_floor="ff" * 32
            )

    def test_stale_replay(self):
        second = p.statement(
            self.pin,
            2,
            p.checkpoint_id(self.first),
            "33" * 32,
        )

        newer_floor = catchup.floor_id(
            self.pin,
            2,
            p.checkpoint_id(second),
        )

        with self.assertRaises(ValueError):
            self.verify(
                expected_floor=newer_floor
            )

    def test_conflicting_certificate(self):
        conflicting = self.cert(self.conflict)

        with self.assertRaises(ValueError):
            self.verify(
                certificate=conflicting
            )

    def test_insufficient_quorum(self):
        bad = copy.deepcopy(self.certificate)
        bad["votes"] = bad["votes"][:1]

        with self.assertRaises(ValueError):
            self.verify(certificate=bad)

        with self.assertRaises(ValueError):
            keeper.sign_head(
                bad,
                self.policy,
                self.pin,
                self.keeper_key,
            )

    def test_extra_fields(self):
        bad = copy.deepcopy(self.head)
        bad["production_ready"] = True

        with self.assertRaises(ValueError):
            self.verify(bad)

    def test_boolean_sequence(self):
        bad = copy.deepcopy(self.head)
        bad["body"]["sequence"] = True

        with self.assertRaises(ValueError):
            self.verify(bad)

    def test_forged_public_key(self):
        bad = copy.deepcopy(self.head)

        bad["public_key"] = p.public_key(
            self.keys[0]
        )

        with self.assertRaises(ValueError):
            self.verify(bad)

    def test_domain_separation(self):
        bad = copy.deepcopy(self.head)

        wrong_domain = p.sign_raw(
            bad["body"],
            self.keeper_key,
        )

        bad["signature"] = wrong_domain[
            "signature"
        ]

        with self.assertRaises(ValueError):
            self.verify(bad)

    def test_symlink_private_key_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            link = Path(directory) / "key.pem"
            link.symlink_to(self.keeper_key)

            with self.assertRaises(ValueError):
                keeper.sign_head(
                    self.certificate,
                    self.policy,
                    self.pin,
                    link,
                )

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            policy = root / "policy.json"
            cert = root / "cert.json"
            head = root / "head.json"

            policy.write_bytes(p.canon(self.policy))
            cert.write_bytes(
                p.canon(self.certificate)
            )

            common = [
                "--policy", str(policy),
                "--certificate", str(cert),
                "--pin", self.pin,
            ]

            cli = [
                sys.executable,
                keeper.__file__,
            ]

            raw = subprocess.check_output(
                cli + ["sign"] + common + [
                    "--private-key",
                    str(self.keeper_key),
                ],
                timeout=60,
            )

            head.write_bytes(raw)

            report = subprocess.check_output(
                cli + ["verify"] + common + [
                    "--head", str(head),
                    "--keeper", self.identity,
                    "--floor", self.floor,
                ],
                timeout=60,
            )

            self.assertEqual(
                p.decode(report)["status"],
                "SIGNED_KEEPER_HEAD_VERIFIED",
            )

    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):
            p.decode(b'{"a":1,"a":2}')

    def test_oversized_document_rejected(self):
        with self.assertRaises(ValueError):
            p.decode(
                b"x" * (p.MAX_DOCUMENT + 1)
            )


if __name__ == "__main__":
    unittest.main()
