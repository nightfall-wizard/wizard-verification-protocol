import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "tools/auneya")
)

from auneya_accel_fixture import *

import auneya_keeper_quorum_v27 as q
import auneya_recipient_recovery_v28 as recovery
import auneya_portable_recovery_v29 as portable
import auneya_offline_outbox_v214 as outbox
import auneya_retention_conformance_v219 as m


class IntegratedTests(unittest.TestCase):

    def test_authenticated_local_admission(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = Sample(d)

            database = root / "recipient.sqlite"
            queue = root / "outbox.sqlite"

            c.initialize(database, f.policy, f.pin)
            outbox.initialize(queue)

            keepers = [
                f.keeper(f"integrated-{i}")
                for i in range(3)
            ]

            roster = q.make_roster(
                f.pin, [x[0] for x in keepers], 2
            )

            qpin = q.roster_id(roster)

            context = (
                database, f.policy, f.pin,
                roster, qpin, f.zero, f.floor1
            )

            group = recovery.issue(*context)

            responses = [
                h.respond(
                    db, f.policy,
                    q.member_challenge(
                        group, roster, qpin, identity
                    ),
                    key
                )
                for identity, key, db, head in keepers
            ]

            raw = portable.create(
                f.zero, group, responses, [f.cert1]
            )

            item = m.enqueue(queue, raw)

            wrong = list(context)
            wrong[-1] = "ff" * 32

            with self.assertRaises(ValueError):
                m.admit(queue, item, *wrong)

            self.assertIsNotNone(outbox.peek(queue))

            self.assertEqual(
                c.status(database, f.policy, f.pin)["floor"],
                f.zero
            )

            result = m.admit(queue, item, *context)

            self.assertTrue(result["state_committed"])
            self.assertTrue(result["challenge_consumed"])
            self.assertIsNone(outbox.peek(queue))

            self.assertEqual(
                c.status(database, f.policy, f.pin)["floor"],
                f.floor1
            )

            with self.assertRaises(ValueError):
                m.admit(queue, item, *context)
