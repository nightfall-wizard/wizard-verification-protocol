"""Portable field evidence regression tests."""

import json
import unittest

from test_auneya_anchor_v126 import Fixture, a

import auneya_field_v128 as field


class FieldTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        receipt = a.issue(
            cls.cfg, cls.nonce, cls.private
        )

        cls.package = field.pack(
            cls.cfg, cls.nonce, receipt
        )

    def test_portable_verification(self):
        cfg = {
            field_name: self.cfg[field_name]
            for field_name in (
                *a.PIN_FIELDS,
                "anchor_pin",
            )
        }

        result = field.verify(
            cfg,
            self.nonce,
            self.package,
            a.sha(self.package),
        )

        self.assertEqual(
            result["new_sequence"], "2"
        )

        self.assertFalse(
            result["external_retention_proven"]
        )

    def test_wrong_package_commitment(self):
        with self.assertRaises(ValueError):
            field.verify(
                self.cfg,
                self.nonce,
                self.package,
                "0" * 64,
            )

    def test_tampered_inner_artifact(self):
        obj = json.loads(self.package)

        obj["files"]["new_floor"] = (
            field.encode(b"forged-floor")
        )

        raw = a.canon(obj)

        with self.assertRaises(ValueError):
            field.verify(
                self.cfg,
                self.nonce,
                raw,
                a.sha(raw),
            )

    def test_unexpected_artifact(self):
        obj = json.loads(self.package)

        obj["files"]["private_key"] = "YQ=="

        raw = a.canon(obj)

        with self.assertRaises(ValueError):
            field.verify(
                self.cfg,
                self.nonce,
                raw,
                a.sha(raw),
            )


if __name__ == "__main__":
    unittest.main()
