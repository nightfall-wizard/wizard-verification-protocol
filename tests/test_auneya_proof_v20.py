import copy
import unittest

from auneya_v2_fixture import Fixture, p


class PortableCertificateTests(Fixture, unittest.TestCase):

    def test_real_ed25519_certificate(self):
        cert = self.cert(self.first)

        report = p.verify_certificate(
            cert, self.policy, self.pin
        )

        self.assertEqual(report["verified_signers"], 3)
        self.assertFalse(report["economic_activation"])
        self.assertFalse(report["evidence_truth_proven"])

    def test_signature_tampering(self):
        cert = self.cert(self.first)

        signature = cert["votes"][0]["signature"]

        cert["votes"][0]["signature"] = (
            ("00" if signature[:2] != "00" else "ff")
            + signature[2:]
        )

        with self.assertRaises(ValueError):
            p.verify_certificate(cert, self.policy, self.pin)

    def test_statement_tampering(self):
        cert = self.cert(self.first)
        cert["statement"]["evidence"] = "33" * 32

        with self.assertRaises(ValueError):
            p.verify_certificate(cert, self.policy, self.pin)

    def test_duplicate_signers(self):
        vote = self.votes(self.first, (0,))[0]

        with self.assertRaises(ValueError):
            p.certificate(
                self.first,
                [vote, vote, vote],
                self.policy,
                self.pin,
            )

    def test_insufficient_quorum(self):
        with self.assertRaises(ValueError):
            self.cert(self.first, (0, 1))

    def test_wrong_trust_pin(self):
        cert = self.cert(self.first)

        with self.assertRaises(ValueError):
            p.verify_certificate(
                cert, self.policy, "ff" * 32
            )

    def test_threshold_downgrade(self):
        policy = copy.deepcopy(self.policy)
        policy["threshold"] = 1

        with self.assertRaises(ValueError):
            p.validate_policy(
                policy, p.policy_id(policy)
            )

    def test_duplicate_json_rejection(self):
        with self.assertRaises(ValueError):
            p.decode(b'{"a":1,"a":2}')

    def test_noncanonical_rejection(self):
        with self.assertRaises(ValueError):
            p.decode(b'{ "a": 1 }')

    def test_stable_checkpoint_identity(self):
        a = self.cert(self.first, (0, 1, 2))
        b = self.cert(self.first, (1, 2, 3))

        ra = p.verify_certificate(a, self.policy, self.pin)
        rb = p.verify_certificate(b, self.policy, self.pin)

        self.assertEqual(
            ra["checkpoint"], rb["checkpoint"]
        )

    def test_invalid_genesis(self):
        with self.assertRaises(ValueError):
            p.statement(
                self.pin, 1, "aa" * 32, "11" * 32
            )

    def test_oversized_document(self):
        with self.assertRaises(ValueError):
            p.decode(b"x" * (p.MAX_DOCUMENT + 1))
