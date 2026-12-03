import unittest

from concurrent.futures import ThreadPoolExecutor

from auneya_v2_fixture import Fixture, p, s


class PersistentWitnessTests(Fixture, unittest.TestCase):

    def test_persistent_vote_and_idempotence(self):
        db = self.new_db()

        first = self.sign(db, self.first)
        second = self.sign(db, self.first)

        self.assertEqual(first, second)

    def test_conflicting_vote_rejected(self):
        db = self.new_db()

        self.sign(db, self.first)

        with self.assertRaises(ValueError):
            self.sign(db, self.conflict)

    def test_stale_external_state_rejected(self):
        db = self.new_db()

        old = self.state(db)

        self.sign(db, self.first, old)

        with self.assertRaises(ValueError):
            self.sign(db, self.first, old)

    def test_concurrent_conflicting_writes(self):
        db = self.new_db()

        expected = self.state(db)

        def attempt(body):
            try:
                self.sign(db, body, expected)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(
                attempt,
                [self.first, self.conflict],
            ))

        self.assertEqual(sum(result), 1)

    def test_verified_chain_advancement(self):
        db = self.new_db()

        self.sign(db, self.first)

        parent = self.cert(self.first)

        second = p.statement(
            self.pin,
            2,
            p.checkpoint_id(self.first),
            "22" * 32,
        )

        self.sign(db, second, parent=parent)

        report = s.status(
            db, self.policy, self.pin, self.keys[0]
        )

        self.assertEqual(report["sequence"], 2)

    def test_missing_parent_rejected(self):
        db = self.new_db()

        self.sign(db, self.first)

        second = p.statement(
            self.pin,
            2,
            p.checkpoint_id(self.first),
            "22" * 32,
        )

        with self.assertRaises(ValueError):
            self.sign(db, second)

    def test_conflicting_parent_rejected(self):
        db = self.new_db()

        self.sign(db, self.first)

        other_parent = self.cert(self.conflict)

        second = p.statement(
            self.pin,
            2,
            p.checkpoint_id(self.conflict),
            "33" * 32,
        )

        with self.assertRaises(ValueError):
            self.sign(db, second, parent=other_parent)

    def test_database_cannot_be_reinitialized(self):
        db = self.new_db()

        self.sign(db, self.first)

        with self.assertRaises(FileExistsError):
            s.initialize(
                db, self.policy, self.pin, self.keys[0]
            )

    def test_other_key_cannot_use_database(self):
        db = self.new_db()

        with self.assertRaises(ValueError):
            s.status(
                db, self.policy, self.pin, self.keys[1]
            )
