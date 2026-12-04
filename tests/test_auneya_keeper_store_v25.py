"""Real-signature adversarial keeper retention tests."""

import copy
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

from auneya_v2_fixture import Fixture, p

import auneya_catchup_v23 as catchup
import auneya_keeper_v24 as keeper
import auneya_keeper_store_v25 as store


class KeeperRetentionTests(Fixture, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        cls.keeper_key = cls.root / "v25-keeper.pem"
        public = cls.root / "v25-keeper.der"

        info = p.keygen(cls.keeper_key, public)
        cls.identity = info["signer"]

    def setUp(self):

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.directory = Path(directory.name)
        self.db = self.directory / "keeper.sqlite"

        self.first_cert = self.cert(self.first)

        self.second = p.statement(
            self.pin,
            2,
            p.checkpoint_id(self.first),
            "33" * 32,
        )

        self.second_cert = self.cert(self.second)

        self.zero = catchup.floor_id(
            self.pin, 0, p.ZERO
        )

        self.floor1 = self.floor(self.first)
        self.floor2 = self.floor(self.second)

        self.head1 = self.head(self.first_cert)
        self.head2 = self.head(self.second_cert)

        store.initialize(
            self.db,
            self.policy,
            self.pin,
            self.identity,
        )

    def floor(self, statement):

        return catchup.floor_id(
            self.pin,
            statement["sequence"],
            p.checkpoint_id(statement),
        )

    def head(self, certificate):

        return keeper.sign_head(
            certificate,
            self.policy,
            self.pin,
            self.keeper_key,
        )

    def current(self, floor):

        return store.status(
            self.db,
            self.policy,
            self.pin,
            self.identity,
            floor,
        )

    def advance(self, old, target, certs, head):

        return store.advance(
            self.db,
            self.policy,
            self.pin,
            self.identity,
            old,
            target,
            certs,
            head,
        )

    def admit_first(self):

        return self.advance(
            self.zero,
            self.floor1,
            [self.first_cert],
            self.head1,
        )

    def test_genesis(self):

        result = self.current(self.zero)

        self.assertEqual(result["sequence"], 0)

        self.assertFalse(
            result["persistent_local_retention"]
        )

    def test_valid_retention_and_reopen(self):

        result = self.admit_first()

        self.assertEqual(
            result["status"],
            "KEEPER_HEAD_RETAINED",
        )

        reopened = self.current(self.floor1)

        self.assertEqual(reopened["head"], self.head1)
        self.assertEqual(
            reopened["certificate"],
            self.first_cert,
        )

    def test_two_certificate_batch(self):

        result = self.advance(
            self.zero,
            self.floor2,
            [self.first_cert, self.second_cert],
            self.head2,
        )

        self.assertEqual(
            result["accepted_certificates"], 2
        )

        self.assertEqual(
            self.current(self.floor2)["sequence"], 2
        )

    def test_sequential_advancement(self):

        self.admit_first()

        self.advance(
            self.floor1,
            self.floor2,
            [self.second_cert],
            self.head2,
        )

        self.assertEqual(
            self.current(self.floor2)["sequence"], 2
        )

    def test_replay_rejected(self):

        self.admit_first()

        with self.assertRaises(ValueError):
            self.admit_first()

        self.assertEqual(
            self.current(self.floor1)["sequence"], 1
        )

    def test_wrong_external_floor(self):

        with self.assertRaises(ValueError):
            self.current("ff" * 32)

    def test_wrong_target_floor(self):

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                "ff" * 32,
                [self.first_cert],
                self.head1,
            )

        self.current(self.zero)

    def test_wrong_keeper_identity(self):

        with self.assertRaises(ValueError):

            store.status(
                self.db,
                self.policy,
                self.pin,
                "ff" * 32,
                self.zero,
            )

    def test_forged_signature(self):

        bad = copy.deepcopy(self.head1)
        signature = bad["signature"]

        bad["signature"] = (
            ("0" if signature[0] != "0" else "1")
            + signature[1:]
        )

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor1,
                [self.first_cert],
                bad,
            )

        self.current(self.zero)

    def test_invalid_quorum(self):

        bad = copy.deepcopy(self.first_cert)
        bad["votes"] = bad["votes"][:1]

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor1,
                [bad],
                self.head1,
            )

        self.current(self.zero)

    def test_sequence_gap(self):

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor2,
                [self.second_cert],
                self.head2,
            )

        self.current(self.zero)

    def test_conflicting_predecessor(self):

        conflicting = self.cert(self.conflict)

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor2,
                [conflicting, self.second_cert],
                self.head2,
            )

        self.current(self.zero)

    def test_mixed_invalid_batch_is_atomic(self):

        bad = copy.deepcopy(self.first_cert)
        bad["votes"] = []

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor2,
                [bad, self.second_cert],
                self.head2,
            )

        self.current(self.zero)

    def test_database_rollback_detected(self):

        backup = self.directory / "old.sqlite"

        shutil.copyfile(self.db, backup)

        self.admit_first()

        shutil.copyfile(backup, self.db)

        with self.assertRaises(ValueError):
            self.current(self.floor1)

    def test_tampered_stored_head(self):

        self.admit_first()

        bad = copy.deepcopy(self.head1)
        bad["signature"] = "00" * 64

        with closing(sqlite3.connect(self.db)) as db:

            db.execute(
                "UPDATE keeper_state SET head=?",
                (p.canon(bad),),
            )

            db.commit()

        with self.assertRaises(ValueError):
            self.current(self.floor1)

    def test_transaction_abort(self):

        with closing(sqlite3.connect(self.db)) as db:

            db.execute("""
                CREATE TRIGGER reject_update
                BEFORE UPDATE ON keeper_state
                BEGIN
                    SELECT RAISE(ABORT, 'test fault');
                END
            """)

            db.commit()

        with self.assertRaises(sqlite3.Error):
            self.admit_first()

        self.current(self.zero)

    def test_concurrent_advancement(self):

        def attempt():
            try:
                self.admit_first()
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            results = list(
                executor.map(
                    lambda _: attempt(),
                    range(2),
                )
            )

        self.assertEqual(results.count(True), 1)
        self.assertEqual(results.count(False), 1)

        self.current(self.floor1)

    def test_oversized_batch(self):

        with self.assertRaises(ValueError):
            self.advance(
                self.zero,
                self.floor1,
                [self.first_cert]
                * (store.MAX_BATCH + 1),
                self.head1,
            )

        self.current(self.zero)

    def test_existing_database_not_reinitialized(self):

        with self.assertRaises(FileExistsError):

            store.initialize(
                self.db,
                self.policy,
                self.pin,
                self.identity,
            )

        self.current(self.zero)

    def test_no_production_claims(self):

        result = self.admit_first()

        for field in (
            "external_retention_proven",
            "physical_independence_proven",
            "freshness_proven",
            "evidence_truth_proven",
            "global_consensus_proven",
            "independent_audit_proven",
            "production_ready",
            "economic_activation",
        ):
            self.assertIs(result[field], False)

    def test_cli_roundtrip(self):

        policy = self.directory / "policy.json"
        certificate = self.directory / "cert.json"
        head = self.directory / "head.json"

        policy.write_bytes(p.canon(self.policy))
        certificate.write_bytes(
            p.canon(self.first_cert)
        )
        head.write_bytes(p.canon(self.head1))

        command = [
            sys.executable,
            store.__file__,
        ]

        common = [
            "--db", str(self.db),
            "--policy", str(policy),
            "--pin", self.pin,
            "--keeper", self.identity,
        ]

        raw = subprocess.check_output(
            command + ["advance"] + common + [
                "--expected-floor", self.zero,
                "--target-floor", self.floor1,
                "--head", str(head),
                str(certificate),
            ],
            timeout=120,
        )

        self.assertEqual(
            p.decode(raw)["status"],
            "KEEPER_HEAD_RETAINED",
        )

        raw = subprocess.check_output(
            command + ["status"] + common + [
                "--expected-floor", self.floor1,
            ],
            timeout=120,
        )

        self.assertEqual(
            p.decode(raw)["sequence"], 1
        )


if __name__ == "__main__":
    unittest.main()
