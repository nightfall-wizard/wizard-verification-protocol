"""Persistent challenge and high-water regression tests."""

import unittest

from test_auneya_anchor_v126 import Fixture, a

import auneya_store_v127 as store


class StoreTests(Fixture, unittest.TestCase):

    def test_persistent_replay_and_state_pin(self):
        db = self.root / "state.sqlite"

        initial = store.initialize(db)

        issued = store.challenge(
            db,
            a.scope(self.cfg),
            initial["state_sha256"],
        )

        nonce = issued["challenge"]

        raw = a.issue(
            self.cfg, nonce, self.private
        )

        with self.assertRaises(ValueError):
            store.snapshot(
                db, initial["state_sha256"]
            )

        result = store.admit(
            db,
            self.cfg,
            nonce,
            raw,
            issued["state_sha256"],
        )

        self.assertEqual(
            result["status"], "ADMITTED"
        )

        self.assertEqual(
            store.snapshot(db)["state_sha256"],
            result["state_sha256"],
        )

        with self.assertRaises(ValueError):
            store.admit(
                db, self.cfg, nonce, raw
            )

        next_challenge = store.challenge(
            db, a.scope(self.cfg)
        )

        fresh = next_challenge["challenge"]

        stale = a.issue(
            self.cfg, fresh, self.private
        )

        with self.assertRaises(ValueError):
            store.admit(
                db, self.cfg, fresh, stale
            )

        self.assertEqual(
            store.snapshot(db)["state_sha256"],
            next_challenge["state_sha256"],
        )

    def test_wrong_external_state_pin(self):
        db = self.root / "wrong-pin.sqlite"

        store.initialize(db)

        with self.assertRaises(ValueError):
            store.challenge(
                db,
                a.scope(self.cfg),
                "0" * 64,
            )


if __name__ == "__main__":
    unittest.main()
