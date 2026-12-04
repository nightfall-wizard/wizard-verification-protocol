"""Adversarial AUNEYA v2.3 conformance."""

import copy
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0, str(ROOT / "tools/auneya")
)

import auneya_proof_v20 as proof
import auneya_catchup_v23 as catchup


class CatchupTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.keys_directory = (
            tempfile.TemporaryDirectory()
        )

        cls.root = Path(
            cls.keys_directory.name
        )

        cls.keys = []
        public_keys = []

        for i in range(3):
            private = cls.root / f"{i}.pem"
            public = cls.root / f"{i}.der"

            result = proof.keygen(
                private, public
            )

            cls.keys.append(private)

            public_keys.append(
                result["public_key"]
            )

        cls.policy = proof.make_policy(
            proof.sha(b"auneya-v23-test-network"),
            public_keys,
        )

        cls.pin = proof.policy_id(
            cls.policy
        )

        cls.certificates = []

        checkpoint = proof.ZERO

        for i in range(1, 5):
            body = proof.statement(
                cls.pin,
                i,
                checkpoint,
                proof.sha(
                    f"evidence-{i}".encode()
                ),
            )

            votes = [
                proof.sign_raw(body, key)
                for key in cls.keys
            ]

            cert = proof.certificate(
                body,
                votes,
                cls.policy,
                cls.pin,
            )

            cls.certificates.append(cert)

            checkpoint = proof.checkpoint_id(
                body
            )

    @classmethod
    def tearDownClass(cls):
        cls.keys_directory.cleanup()

    def setUp(self):
        self.temp = (
            tempfile.TemporaryDirectory()
        )

        self.addCleanup(
            self.temp.cleanup
        )

        self.directory = Path(
            self.temp.name
        )

        self.db = self.directory / "recipient.db"

        catchup.initialize(
            self.db,
            self.policy,
            self.pin,
        )

        self.genesis = catchup.floor_id(
            self.pin, 0, proof.ZERO
        )

    def floor(self, sequence):
        if sequence == 0:
            return self.genesis

        checkpoint = proof.checkpoint_id(
            self.certificates[
                sequence - 1
            ]["statement"]
        )

        return catchup.floor_id(
            self.pin,
            sequence,
            checkpoint,
        )

    def state(self):
        return catchup.status(
            self.db,
            self.policy,
            self.pin,
        )

    def apply(self, start, end, certs=None):
        if certs is None:
            certs = self.certificates[
                start:end
            ]

        return catchup.admit(
            self.db,
            self.policy,
            self.pin,
            self.floor(start),
            self.floor(end),
            certs,
        )

    def test_multi_checkpoint_catchup(self):
        result = self.apply(0, 4)

        self.assertEqual(
            result["accepted_certificates"], 4
        )

        self.assertEqual(
            self.state()["floor"],
            self.floor(4),
        )

        self.assertFalse(
            result["physical_independence_proven"]
        )

        self.assertFalse(
            result["economic_activation"]
        )

    def test_persistent_restart(self):
        self.apply(0, 2)
        self.apply(2, 4)

        self.assertEqual(
            self.state()["sequence"], 4
        )

    def test_replay_rejected(self):
        self.apply(0, 2)

        with self.assertRaises(ValueError):
            self.apply(0, 2)

        self.assertEqual(
            self.state()["floor"],
            self.floor(2),
        )

    def test_sequence_gap_rejected(self):
        with self.assertRaises(ValueError):
            self.apply(
                0, 3,
                [
                    self.certificates[0],
                    self.certificates[2],
                ],
            )

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_wrong_predecessor_rejected(self):
        self.apply(0, 1)

        body = proof.statement(
            self.pin,
            2,
            proof.sha(b"wrong-parent"),
            proof.sha(b"alternate-evidence"),
        )

        cert = proof.certificate(
            body,
            [
                proof.sign_raw(body, key)
                for key in self.keys
            ],
            self.policy,
            self.pin,
        )

        with self.assertRaises(ValueError):
            self.apply(1, 2, [cert])

        self.assertEqual(
            self.state()["sequence"], 1
        )

    def test_forged_signature_atomic_rejection(self):
        bad = copy.deepcopy(
            self.certificates[1]
        )

        sig = bad["votes"][0]["signature"]

        bad["votes"][0]["signature"] = (
            ("0" if sig[0] != "0" else "1")
            + sig[1:]
        )

        with self.assertRaises(ValueError):
            self.apply(
                0, 2,
                [self.certificates[0], bad],
            )

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_insufficient_quorum(self):
        bad = copy.deepcopy(
            self.certificates[0]
        )

        bad["votes"].pop()

        with self.assertRaises(ValueError):
            self.apply(0, 1, [bad])

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_duplicate_witness(self):
        bad = copy.deepcopy(
            self.certificates[0]
        )

        bad["votes"][1] = copy.deepcopy(
            bad["votes"][0]
        )

        with self.assertRaises(ValueError):
            self.apply(0, 1, [bad])

    def test_wrong_target_floor(self):
        with self.assertRaises(ValueError):
            catchup.admit(
                self.db,
                self.policy,
                self.pin,
                self.genesis,
                proof.sha(b"wrong-target"),
                [self.certificates[0]],
            )

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_wrong_policy_pin(self):
        with self.assertRaises(ValueError):
            catchup.status(
                self.db,
                self.policy,
                proof.sha(b"wrong-policy"),
            )

    def test_same_height_conflict(self):
        self.apply(0, 1)

        body = proof.statement(
            self.pin,
            1,
            proof.ZERO,
            proof.sha(b"conflicting-evidence"),
        )

        cert = proof.certificate(
            body,
            [
                proof.sign_raw(body, key)
                for key in self.keys
            ],
            self.policy,
            self.pin,
        )

        alternate = catchup.floor_id(
            self.pin,
            1,
            proof.checkpoint_id(body),
        )

        with self.assertRaises(ValueError):
            catchup.admit(
                self.db,
                self.policy,
                self.pin,
                self.floor(1),
                alternate,
                [cert],
            )

        self.assertEqual(
            self.state()["floor"],
            self.floor(1),
        )

    def test_storage_rollback(self):
        backup = (
            self.directory / "old.db"
        )

        shutil.copy2(self.db, backup)

        self.apply(0, 2)

        shutil.copy2(backup, self.db)

        with self.assertRaises(ValueError):
            self.apply(2, 3)

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_concurrent_admission(self):
        def attempt():
            try:
                self.apply(0, 2)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:
            outcomes = list(
                executor.map(
                    lambda _: attempt(),
                    range(2),
                )
            )

        self.assertEqual(
            sorted(outcomes),
            [False, True],
        )

        self.assertEqual(
            self.state()["sequence"], 2
        )

    def test_sqlite_failure_keeps_old_floor(self):
        db = sqlite3.connect(self.db)

        try:
            db.execute(
                """
                CREATE TRIGGER reject_update
                BEFORE UPDATE ON recipient
                BEGIN
                    SELECT RAISE(
                        ABORT, 'injected failure'
                    );
                END
                """
            )

            db.commit()

        finally:
            db.close()

        with self.assertRaises(sqlite3.Error):
            self.apply(0, 2)

        self.assertEqual(
            self.state()["sequence"], 0
        )

    def test_batch_budget(self):
        with self.assertRaises(ValueError):
            self.apply(
                0, 1,
                [self.certificates[0]]
                * (catchup.MAX_BATCH + 1),
            )

    def test_oversized_input(self):
        path = self.directory / "oversized.json"

        path.write_bytes(
            b"x" * (proof.MAX_DOCUMENT + 1)
        )

        with self.assertRaises(ValueError):
            catchup.load_document(path)

    def test_duplicate_json_fields(self):
        path = self.directory / "duplicate.json"

        path.write_bytes(
            b'{"a":1,"a":2}'
        )

        with self.assertRaises(ValueError):
            catchup.load_document(path)

    def test_noncanonical_input(self):
        path = self.directory / "noncanonical.json"

        path.write_bytes(
            b'{ "a": 1 }'
        )

        with self.assertRaises(ValueError):
            catchup.load_document(path)

    def test_symlink_rejected(self):
        path = self.directory / "linked.json"
        target = self.directory / "target.json"

        target.write_bytes(b"{}")
        path.symlink_to(target)

        with self.assertRaises(
            (ValueError, OSError)
        ):
            catchup.load_document(path)

    def test_fifo_rejected_without_blocking(self):
        path = self.directory / "input.fifo"

        os.mkfifo(path)

        with self.assertRaises(ValueError):
            catchup.load_document(path)

    def test_database_cannot_be_reinitialized(self):
        self.apply(0, 1)

        with self.assertRaises(
            (ValueError, OSError)
        ):
            catchup.initialize(
                self.db,
                self.policy,
                self.pin,
            )

        self.assertEqual(
            self.state()["sequence"], 1
        )

    def test_insecure_database_permissions(self):
        self.db.chmod(0o644)

        with self.assertRaises(ValueError):
            self.state()


if __name__ == "__main__":
    unittest.main()
