import copy
import unittest

from auneya_v2_fixture import Fixture, p, f
import test_wvp_source_verify as wvp_tests


class AccountabilityTests(Fixture, unittest.TestCase):

    def test_real_signed_fork(self):
        a = self.cert(self.first, (0, 1, 2))
        b = self.cert(self.conflict, (1, 2, 3))

        report = f.fork(a, b, self.policy, self.pin)

        self.assertEqual(
            len(report["equivocating_signers"]), 2
        )

        self.assertEqual(
            report["minimum_intersection"], 2
        )

        for evidence in report["proofs"]:
            verified = f.verify_equivocation(
                evidence, self.policy, self.pin
            )

            self.assertEqual(
                verified["status"],
                "SIGNED_EQUIVOCATION_VERIFIED",
            )

    def test_same_statement_is_not_fork(self):
        a = self.cert(self.first, (0, 1, 2))
        b = self.cert(self.first, (1, 2, 3))

        with self.assertRaises(ValueError):
            f.fork(a, b, self.policy, self.pin)

    def test_false_accusation_rejected(self):
        a = self.cert(self.first)
        b = self.cert(self.conflict)

        result = f.fork(a, b, self.policy, self.pin)
        evidence = copy.deepcopy(result["proofs"][0])

        evidence["signer"] = "ff" * 32

        with self.assertRaises(ValueError):
            f.verify_equivocation(
                evidence, self.policy, self.pin
            )

    def test_actual_wvp_source_bridge(self):
        fixture = wvp_tests.SourceVerificationTests(
            "test_real_git_archive"
        )

        self.addCleanup(fixture.doCleanups)

        fixture.setUp()
        fixture.real_archive()

        bridge = f.wvp_statement(
            fixture.repo,
            fixture.commit,
            wvp_tests.TAG,
            fixture.artifact,
            self.pin,
            1,
            p.ZERO,
        )

        self.assertEqual(
            bridge["wvp_report"]["status"],
            "verified-source-content",
        )

        self.assertEqual(
            bridge["statement"]["evidence"],
            p.digest(
                "AUNEYA-WVP-SOURCE-EVIDENCE-V2",
                bridge["wvp_report"],
            ),
        )

        cert = self.cert(bridge["statement"])

        result = p.verify_certificate(
            cert, self.policy, self.pin
        )

        self.assertEqual(
            result["status"],
            "QUORUM_CERTIFICATE_VERIFIED",
        )

    def test_invalid_wvp_archive_rejected(self):
        fixture = wvp_tests.SourceVerificationTests(
            "test_real_git_archive"
        )

        self.addCleanup(fixture.doCleanups)

        fixture.setUp()

        fixture.artifact.write_bytes(b"invalid archive")

        with self.assertRaises(
            (ValueError, OSError, EOFError)
        ):
            f.wvp_statement(
                fixture.repo,
                fixture.commit,
                wvp_tests.TAG,
                fixture.artifact,
                self.pin,
                1,
                p.ZERO,
            )
