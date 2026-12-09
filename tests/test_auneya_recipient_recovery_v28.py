"""Authenticated recipient recovery conformance."""

import copy
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_auneya_keeper_store_v25 as base

import auneya_proof_v20 as proof
import auneya_catchup_v23 as recipient
import auneya_keeper_v24 as keeper
import auneya_keeper_store_v25 as store
import auneya_keeper_challenge_v26 as challenge
import auneya_keeper_quorum_v27 as quorum
import auneya_recipient_recovery_v28 as recovery


class RecipientRecoveryTests(base.KeeperRetentionTests):

    def prepare_recovery(self):
        db = self.directory / "recipient-v28.sqlite"

        recipient.initialize(
            db, self.policy, self.pin
        )

        participants = []

        for i in range(3):
            key = self.directory / f"r28-{i}.pem"
            public = self.directory / f"r28-{i}.der"
            kdb = self.directory / f"r28-{i}.sqlite"

            identity = proof.keygen(
                key, public
            )["signer"]

            store.initialize(
                kdb,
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
                kdb,
                self.policy,
                self.pin,
                identity,
                self.zero,
                self.floor1,
                [self.first_cert],
                head,
            )

            participants.append(
                (identity, key, kdb)
            )

        roster = quorum.make_roster(
            self.pin,
            [p[0] for p in participants],
            2,
        )

        qpin = quorum.roster_id(roster)

        context = (
            db,
            self.policy,
            self.pin,
            roster,
            qpin,
            self.zero,
            self.floor1,
        )

        group = recovery.issue(*context)

        responses = []

        for identity, key, kdb in participants:
            member = quorum.member_challenge(
                group, roster, qpin, identity
            )

            responses.append(
                challenge.respond(
                    kdb,
                    self.policy,
                    member,
                    key,
                )
            )

        return context, group, responses

    def execute_recovery(
        self, data, responses=None, certs=None
    ):
        context, group, original = data

        return recovery.recover(
            *context,
            group["nonce"],
            original if responses is None
            else responses,
            [self.first_cert] if certs is None
            else certs,
        )

    def assert_floor(self, data, floor):
        status = recipient.status(
            data[0][0],
            self.policy,
            self.pin,
        )
        self.assertEqual(status["floor"], floor)

    def test_v28_valid_recovery(self):
        data = self.prepare_recovery()

        report = self.execute_recovery(
            data, data[2][:2]
        )

        self.assertEqual(
            report["status"],
            "RECIPIENT_RECOVERY_COMMITTED",
        )

        self.assertTrue(report["atomic_commit"])
        self.assertTrue(report["challenge_consumed"])
        self.assertFalse(
            report["physical_independence_proven"]
        )
        self.assertFalse(
            report["production_network_ready"]
        )

        self.assert_floor(data, self.floor1)

    def test_v28_replay(self):
        data = self.prepare_recovery()
        self.execute_recovery(data)

        with self.assertRaises(ValueError):
            self.execute_recovery(data)

        self.assert_floor(data, self.floor1)

    def test_v28_insufficient_quorum(self):
        data = self.prepare_recovery()

        with self.assertRaises(ValueError):
            self.execute_recovery(
                data, data[2][:1]
            )

        self.assert_floor(data, self.zero)

        self.execute_recovery(data)

    def test_v28_duplicate_keeper(self):
        data = self.prepare_recovery()

        with self.assertRaises(ValueError):
            self.execute_recovery(
                data, [data[2][0]] * 2
            )

        self.assert_floor(data, self.zero)

    def test_v28_forged_response(self):
        data = self.prepare_recovery()

        forged = copy.deepcopy(data[2])

        forged[0]["payload"]["challenge"]["nonce"] = (
            "f" * 64
        )

        with self.assertRaises(
            (ValueError, KeyError, TypeError)
        ):
            self.execute_recovery(data, forged)

        self.assert_floor(data, self.zero)

        self.execute_recovery(data)

    def test_v28_invalid_certificate_batch(self):
        data = self.prepare_recovery()

        with self.assertRaises(ValueError):
            self.execute_recovery(
                data, certs=[]
            )

        self.assert_floor(data, self.zero)

        self.execute_recovery(data)

    def test_v28_forked_certificate(self):
        data = self.prepare_recovery()

        forged = copy.deepcopy(self.first_cert)

        forged["statement"]["previous"] = "f" * 64

        with self.assertRaises(
            (ValueError, KeyError, TypeError)
        ):
            self.execute_recovery(
                data, certs=[forged]
            )

        self.assert_floor(data, self.zero)

    def test_v28_wrong_external_floor(self):
        data = self.prepare_recovery()

        context, group, responses = data

        wrong = list(context)
        wrong[5] = "f" * 64

        with self.assertRaises(ValueError):
            recovery.recover(
                *wrong,
                group["nonce"],
                responses,
                [self.first_cert],
            )

        self.assert_floor(data, self.zero)

    def test_v28_expired_challenge(self):
        data = self.prepare_recovery()

        with patch.object(
            challenge,
            "clock_now",
            return_value=data[1]["expires"],
        ):
            with self.assertRaises(ValueError):
                self.execute_recovery(data)

        self.assert_floor(data, self.zero)

    def test_v28_atomic_sql_failure(self):
        data = self.prepare_recovery()

        db = recipient.connect(data[0][0])

        try:
            db.execute("""
                CREATE TRIGGER recovery_test_failure
                BEFORE UPDATE OF consumed
                ON recovery_v28_challenges
                BEGIN
                    SELECT RAISE(
                        ABORT,'injected failure'
                    );
                END
            """)
        finally:
            db.close()

        with self.assertRaises(sqlite3.Error):
            self.execute_recovery(data)

        self.assert_floor(data, self.zero)

        db = recipient.connect(data[0][0])

        try:
            db.execute(
                "DROP TRIGGER recovery_test_failure"
            )
        finally:
            db.close()

        self.execute_recovery(data)
        self.assert_floor(data, self.floor1)

    def test_v28_concurrent_recovery(self):
        data = self.prepare_recovery()

        def run():
            try:
                self.execute_recovery(data)
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:
            outcomes = list(
                executor.map(lambda _: run(), range(2))
            )

        self.assertEqual(
            sorted(outcomes), [False, True]
        )

        self.assert_floor(data, self.floor1)
