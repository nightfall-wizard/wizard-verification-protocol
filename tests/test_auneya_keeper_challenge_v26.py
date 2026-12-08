"""AUNEYA real-signature challenge and replay tests."""

import copy
import unittest

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_auneya_keeper_store_v25 as base
import auneya_keeper_challenge_v26 as v26


class KeeperChallengeTests(base.KeeperRetentionTests):

    def setUp(self):
        super().setUp()
        self.journal = self.directory / "challenge.sqlite"
        v26.initialize_journal(self.journal)

    def prepare(self):
        self.admit_first()

        challenge = v26.issue(
            self.journal,
            self.pin,
            self.identity,
            self.floor1,
        )

        response = v26.respond(
            self.db,
            self.policy,
            challenge,
            self.keeper_key,
        )

        return challenge, response

    def verify_response(self, challenge, response):
        return v26.accept(
            self.journal,
            challenge["nonce"],
            response,
            self.policy,
        )

    def test_v26_valid_response(self):
        challenge, response = self.prepare()
        result = self.verify_response(challenge, response)

        self.assertEqual(
            result["status"],
            "KEEPER_CHALLENGE_VERIFIED",
        )
        self.assertTrue(result["challenge_consumed"])
        self.assertFalse(result["physical_independence_proven"])
        self.assertFalse(result["production_network_ready"])

    def test_v26_persistent_replay(self):
        challenge, response = self.prepare()

        self.verify_response(challenge, response)

        with self.assertRaises(ValueError):
            self.verify_response(challenge, response)

    def test_v26_wrong_nonce(self):
        challenge, response = self.prepare()

        other = v26.issue(
            self.journal,
            self.pin,
            self.identity,
            self.floor1,
        )

        self.assertNotEqual(
            challenge["nonce"],
            other["nonce"],
        )

        with self.assertRaises(ValueError):
            self.verify_response(other, response)

    def test_v26_unknown_nonce(self):
        challenge, response = self.prepare()

        with self.assertRaises(ValueError):
            v26.accept(
                self.journal,
                "ab" * 32,
                response,
                self.policy,
            )

    def test_v26_expired_response(self):
        challenge, response = self.prepare()

        with patch.object(
            v26,
            "clock_now",
            return_value=challenge["expires"],
        ):
            with self.assertRaises(ValueError):
                self.verify_response(challenge, response)

    def test_v26_wrong_floor(self):
        self.admit_first()

        challenge = v26.issue(
            self.journal,
            self.pin,
            self.identity,
            self.floor2,
        )

        with self.assertRaises(ValueError):
            v26.respond(
                self.db,
                self.policy,
                challenge,
                self.keeper_key,
            )

    def test_v26_wrong_keeper(self):
        self.admit_first()

        challenge = v26.issue(
            self.journal,
            self.pin,
            "ff" * 32,
            self.floor1,
        )

        with self.assertRaises(ValueError):
            v26.respond(
                self.db,
                self.policy,
                challenge,
                self.keeper_key,
            )

    def test_v26_forged_signature(self):
        challenge, response = self.prepare()
        bad = copy.deepcopy(response)

        signature = bad["signature"]

        bad["signature"] = (
            ("0" if signature[0] != "0" else "1")
            + signature[1:]
        )

        with self.assertRaises(ValueError):
            self.verify_response(challenge, bad)

        self.verify_response(challenge, response)

    def test_v26_tampered_challenge(self):
        challenge, response = self.prepare()
        bad = copy.deepcopy(response)

        bad["payload"]["challenge"]["floor"] = "ee" * 32

        with self.assertRaises(ValueError):
            self.verify_response(challenge, bad)

    def test_v26_tampered_certificate(self):
        challenge, response = self.prepare()
        bad = copy.deepcopy(response)

        bad["payload"]["certificate"]["unexpected"] = True

        with self.assertRaises(ValueError):
            self.verify_response(challenge, bad)

    def test_v26_unknown_response_field(self):
        challenge, response = self.prepare()
        response["unexpected"] = True

        with self.assertRaises(ValueError):
            self.verify_response(challenge, response)

    def test_v26_duplicate_json(self):
        with self.assertRaises(ValueError):
            v26.decode(b'{"x":1,"x":2}', 4096)

    def test_v26_oversized_input(self):
        with self.assertRaises(ValueError):
            v26.decode(b"x" * 4097, 4096)

    def test_v26_invalid_ttl(self):
        for ttl in (0, -1, 301, True):
            with self.subTest(ttl=ttl):
                with self.assertRaises(ValueError):
                    v26.issue(
                        self.journal,
                        self.pin,
                        self.identity,
                        self.floor1,
                        ttl,
                    )

    def test_v26_clock_rollback(self):
        challenge, response = self.prepare()

        with patch.object(
            v26,
            "clock_now",
            return_value=challenge["issued"] - 1,
        ):
            with self.assertRaises(ValueError):
                self.verify_response(challenge, response)

    def test_v26_concurrent_replay(self):
        challenge, response = self.prepare()

        def attempt(_):
            try:
                self.verify_response(challenge, response)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(attempt, range(4)))

        self.assertEqual(sum(results), 1)

    def test_v26_exclusive_journal_creation(self):
        with self.assertRaises(FileExistsError):
            v26.initialize_journal(self.journal)

    def test_v26_insecure_journal_permissions(self):
        self.journal.chmod(0o644)

        with self.assertRaises(ValueError):
            v26.issue(
                self.journal,
                self.pin,
                self.identity,
                self.floor1,
            )

        self.journal.chmod(0o600)


if __name__ == "__main__":
    unittest.main()
