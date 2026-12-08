"""Authenticated keeper quorum adversarial conformance."""

import copy
import unittest

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_auneya_keeper_store_v25 as base

import auneya_proof_v20 as proof
import auneya_keeper_v24 as keeper
import auneya_keeper_store_v25 as store
import auneya_keeper_challenge_v26 as v26
import auneya_keeper_quorum_v27 as v27


class KeeperQuorumTests(base.KeeperRetentionTests):

    def prepare_quorum(self):
        journal = self.directory / "quorum.sqlite"
        v27.initialize_journal(journal)

        participants = []

        for index in range(3):
            key = self.directory / f"quorum-{index}.pem"
            public = self.directory / f"quorum-{index}.der"
            db = self.directory / f"quorum-{index}.sqlite"

            info = proof.keygen(key, public)
            identity = info["signer"]

            store.initialize(
                db,
                self.policy,
                self.pin,
                identity,
            )

            head = keeper.sign_head(
                self.first_cert,
                self.policy,
                self.pin,
                key,
            )

            store.advance(
                db,
                self.policy,
                self.pin,
                identity,
                self.zero,
                self.floor1,
                [self.first_cert],
                head,
            )

            participants.append((identity, key, db))

        roster = v27.make_roster(
            self.pin,
            [p[0] for p in participants],
            2,
        )

        pin = v27.roster_id(roster)

        group = v27.issue(
            journal,
            roster,
            pin,
            self.floor1,
        )

        responses = []

        for identity, key, db in participants:
            challenge = v27.member_challenge(
                group,
                roster,
                pin,
                identity,
            )

            responses.append(
                v26.respond(
                    db,
                    self.policy,
                    challenge,
                    key,
                )
            )

        return journal, group, roster, pin, responses

    def admit(self, data, responses=None):
        journal, group, roster, pin, original = data

        return v27.accept(
            journal,
            group["nonce"],
            roster,
            pin,
            self.policy,
            original if responses is None else responses,
        )

    def test_v27_two_of_three(self):
        data = self.prepare_quorum()

        result = self.admit(data, data[4][:2])

        self.assertEqual(
            result["status"],
            "KEEPER_QUORUM_VERIFIED",
        )

        self.assertEqual(result["verified_count"], 2)
        self.assertTrue(result["challenge_consumed"])

        self.assertFalse(
            result["physical_independence_proven"]
        )

        self.assertFalse(result["production_network_ready"])

    def test_v27_three_of_three(self):
        result = self.admit(self.prepare_quorum())

        self.assertEqual(result["verified_count"], 3)

    def test_v27_insufficient_signers(self):
        data = self.prepare_quorum()

        with self.assertRaises(ValueError):
            self.admit(data, data[4][:1])

        self.admit(data)

    def test_v27_duplicate_signer(self):
        data = self.prepare_quorum()

        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.admit(data, [data[4][0], data[4][0]])

        self.admit(data)

    def test_v27_unauthorized_identity(self):
        data = self.prepare_quorum()
        _, group, roster, pin, _ = data

        with self.assertRaises(ValueError):
            v27.member_challenge(
                group,
                roster,
                pin,
                "ff" * 32,
            )

    def test_v27_unauthorized_response(self):
        data = self.prepare_quorum()

        responses = copy.deepcopy(data[4])

        responses[0]["payload"]["challenge"]["keeper"] = (
            "ff" * 32
        )

        with self.assertRaises(ValueError):
            self.admit(data, responses)

    def test_v27_persistent_replay(self):
        data = self.prepare_quorum()

        self.admit(data)

        with self.assertRaisesRegex(ValueError, "replay"):
            self.admit(data)

    def test_v27_wrong_group(self):
        data = self.prepare_quorum()

        journal, _, roster, pin, responses = data

        other = v27.issue(
            journal,
            roster,
            pin,
            self.floor1,
        )

        with self.assertRaises(ValueError):
            v27.accept(
                journal,
                other["nonce"],
                roster,
                pin,
                self.policy,
                responses,
            )

    def test_v27_policy_downgrade(self):
        data = self.prepare_quorum()

        journal, group, roster, pin, responses = data

        altered = copy.deepcopy(roster)
        altered["threshold"] = 3

        with self.assertRaises(ValueError):
            v27.accept(
                journal,
                group["nonce"],
                altered,
                pin,
                self.policy,
                responses,
            )

    def test_v27_invalid_threshold(self):
        for threshold in (0, 1, 4, True):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    v27.make_roster(
                        self.pin,
                        ["aa" * 32, "bb" * 32, "cc" * 32],
                        threshold,
                    )

    def test_v27_duplicate_policy_members(self):
        with self.assertRaises(ValueError):
            v27.make_roster(
                self.pin,
                ["aa" * 32, "aa" * 32],
                2,
            )

    def test_v27_forged_signature(self):
        data = self.prepare_quorum()
        responses = copy.deepcopy(data[4])

        responses[0]["signature"] = "00" * 64

        with self.assertRaises(ValueError):
            self.admit(data, responses)

        self.admit(data)

    def test_v27_wrong_floor(self):
        data = self.prepare_quorum()
        responses = copy.deepcopy(data[4])

        responses[0]["payload"]["challenge"]["floor"] = (
            self.floor2
        )

        with self.assertRaises(ValueError):
            self.admit(data, responses)

    def test_v27_tampered_certificate(self):
        data = self.prepare_quorum()
        responses = copy.deepcopy(data[4])

        responses[0]["payload"]["certificate"]["extra"] = True

        with self.assertRaises(ValueError):
            self.admit(data, responses)

    def test_v27_expired_group(self):
        data = self.prepare_quorum()

        with patch.object(
            v26,
            "clock_now",
            return_value=data[1]["expires"],
        ):
            with self.assertRaises(ValueError):
                self.admit(data)

    def test_v27_clock_rollback(self):
        data = self.prepare_quorum()

        with patch.object(
            v26,
            "clock_now",
            return_value=data[1]["issued"] - 1,
        ):
            with self.assertRaises(ValueError):
                self.admit(data)

    def test_v27_concurrent_admission(self):
        data = self.prepare_quorum()

        def attempt(_):
            try:
                self.admit(data)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=4) as executor:
            outcomes = list(
                executor.map(attempt, range(4))
            )

        self.assertEqual(sum(outcomes), 1)

    def test_v27_order_independence(self):
        data = self.prepare_quorum()

        _, group, roster, pin, responses = data

        now = v26.clock_now()

        left = v27.verify_bundle(
            group,
            roster,
            pin,
            self.policy,
            responses,
            now,
        )

        right = v27.verify_bundle(
            group,
            roster,
            pin,
            self.policy,
            list(reversed(responses)),
            now,
        )

        self.assertEqual(left, right)

    def test_v27_nonce_domain_separation(self):
        data = self.prepare_quorum()

        _, group, roster, pin, _ = data

        nonces = {
            v27.member_challenge(
                group,
                roster,
                pin,
                identity,
            )["nonce"]
            for identity in roster["keepers"]
        }

        self.assertEqual(len(nonces), 3)
        self.assertNotIn(group["nonce"], nonces)

    def test_v27_duplicate_json_member(self):
        with self.assertRaises(ValueError):
            v26.decode(
                b'{"keepers":[],"keepers":[]}',
                v27.MAX_ROSTER,
            )

    def test_v27_resource_limit(self):
        with self.assertRaises(ValueError):
            v26.decode(
                b"x" * (v27.MAX_GROUP + 1),
                v27.MAX_GROUP,
            )


if __name__ == "__main__":
    unittest.main()
