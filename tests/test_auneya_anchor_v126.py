"""Authenticated recovery receipt regression tests."""

import json
import sys
import tempfile
import unittest

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path[:0] = [
    str(ROOT / "tools/auneya"),
    str(ROOT / "tests"),
]

import auneya_anchor_v126 as a
import test_auneya_recovery_v125 as base


class Fixture:

    @classmethod
    def setUpClass(cls):
        base.RecoveryTests.setUpClass()

        cls.addClassCleanup(
            base.RecoveryTests.tearDownClass
        )

        temp = tempfile.TemporaryDirectory(
            prefix="auneya-highend-test-"
        )

        cls.addClassCleanup(temp.cleanup)

        cls.root = Path(temp.name)

        cls.cfg = dict(
            base.RecoveryTests.params
        )

        cls.cfg["expected_source"] = "ab" * 20

        cls.private, signer = cls.keypair(
            "anchor"
        )

        cls.cfg.update(signer)

        cls.nonce = "cd" * 32

    @classmethod
    def keypair(cls, name):
        private = cls.root / (name + "-key.pem")
        public = cls.root / (name + "-pub.pem")

        a.openssl(
            "genpkey",
            "-algorithm", "ED25519",
            "-out", private,
        )

        private.chmod(0o600)

        a.openssl(
            "pkey",
            "-in", private,
            "-pubout",
            "-out", public,
        )

        return private, {
            "anchor_public": str(public),
            "anchor_pin":
                a.sha(public.read_bytes()),
        }


class AnchorTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.raw = a.issue(
            cls.cfg, cls.nonce, cls.private
        )

    def test_authentic_recovery(self):
        body = a.verify(
            self.cfg, self.nonce, self.raw
        )

        self.assertEqual(
            body["new_sequence"], "2"
        )

        self.assertFalse(
            body["independent_devices_proven"]
        )

    def test_wrong_challenge(self):
        with self.assertRaises(ValueError):
            a.verify(
                self.cfg, "ef" * 32, self.raw
            )

    def test_wrong_source(self):
        cfg = self.cfg | {
            "expected_source": "ef" * 20,
        }

        with self.assertRaises(ValueError):
            a.verify(cfg, self.nonce, self.raw)

    def test_forged_signature(self):
        receipt = json.loads(self.raw)

        sig = receipt["signature"]

        receipt["signature"] = (
            ("0" if sig[0] != "0" else "1")
            + sig[1:]
        )

        with self.assertRaises(ValueError):
            a.verify(
                self.cfg,
                self.nonce,
                a.canon(receipt),
            )

    def test_forged_recovery(self):
        receipt = json.loads(self.raw)

        receipt["body"]["new_floor_sha256"] = (
            "0" * 64
        )

        with self.assertRaises(ValueError):
            a.verify(
                self.cfg,
                self.nonce,
                a.canon(receipt),
            )

    def test_noncanonical(self):
        with self.assertRaises(ValueError):
            a.verify(
                self.cfg,
                self.nonce,
                self.raw + b"\n",
            )

    def test_wrong_public_pin(self):
        with self.assertRaises(ValueError):
            a.verify(
                self.cfg | {
                    "anchor_pin": "0" * 64,
                },
                self.nonce,
                self.raw,
            )

    def test_key_permissions(self):
        self.private.chmod(0o644)

        try:
            with self.assertRaises(ValueError):
                a.issue(
                    self.cfg,
                    self.nonce,
                    self.private,
                )
        finally:
            self.private.chmod(0o600)


if __name__ == "__main__":
    unittest.main()
