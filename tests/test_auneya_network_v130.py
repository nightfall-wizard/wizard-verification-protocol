"""Authenticated quorum and duplicate-signer rejection."""

import unittest

from test_auneya_anchor_v126 import Fixture, a

import auneya_store_v127 as store
import auneya_network_v130 as network


class NetworkTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.keys = [
            cls.keypair("witness-" + str(i))
            for i in range(4)
        ]

        cls.policy = {
            "threshold": 3,
            "signers": [
                signer
                for _, signer in cls.keys
            ],
        }

        cls.db = cls.root / "quorum.sqlite"

        store.initialize(cls.db)

        cls.issued = store.challenge(
            cls.db,
            network.scope(
                cls.cfg, cls.policy
            ),
        )

        cls.challenge = cls.issued["challenge"]

        cls.receipts = [
            a.issue(
                cls.cfg | signer,
                cls.challenge,
                private,
            )
            for private, signer in cls.keys[:3]
        ]

    def test_authentic_three_of_four_quorum(self):
        result = network.admit(
            self.db,
            self.cfg,
            self.policy,
            self.challenge,
            self.receipts,
            self.issued["state_sha256"],
        )

        self.assertEqual(
            result["verified_signers"], 3
        )

        self.assertFalse(
            result["global_consensus_proven"]
        )

        self.assertFalse(
            result["economic_activation"]
        )

        with self.assertRaises(ValueError):
            network.admit(
                self.db,
                self.cfg,
                self.policy,
                self.challenge,
                self.receipts,
            )

    def test_insufficient_quorum(self):
        with self.assertRaises(ValueError):
            network.verify(
                self.cfg,
                self.policy,
                self.challenge,
                self.receipts[:2],
            )

    def test_duplicate_signer_receipt(self):
        with self.assertRaises(ValueError):
            network.verify(
                self.cfg,
                self.policy,
                self.challenge,
                [self.receipts[0]] * 3,
            )

    def test_duplicate_roster_identity(self):
        policy = {
            "threshold": 3,
            "signers": [
                self.policy["signers"][0]
            ] * 4,
        }

        with self.assertRaises(ValueError):
            network.roster(
                self.cfg, policy
            )

    def test_unsafe_quorum_threshold(self):
        with self.assertRaises(ValueError):
            network.roster(
                self.cfg,
                self.policy | {
                    "threshold": 2,
                },
            )

    def test_wrong_quorum_challenge(self):
        with self.assertRaises(ValueError):
            network.verify(
                self.cfg,
                self.policy,
                "fe" * 32,
                self.receipts,
            )


if __name__ == "__main__":
    unittest.main()
