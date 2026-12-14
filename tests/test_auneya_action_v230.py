import copy
import unittest
import tempfile
import time
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "tools/auneya")
)

from auneya_action_fixture import *

import auneya_task_store_v223 as store
import auneya_retry_reconcile_v230 as m


class RetryTests(Fixture):

    def test_retry_limit(self):
        db = self.database()

        approved = auth.check(self.context, "action")

        for expected in (1, 2, 3):
            self.assertEqual(
                m.reserve(
                    db, approved["mission"], "action"
                ),
                expected
            )

        with self.assertRaises(ValueError):
            m.reserve(
                db, approved["mission"], "action"
            )

    def test_reconciliation(self):
        db = self.database()

        result = m.attempt(
            db, self.context, "action"
        )

        effect = result["effect"]

        self.assertEqual(
            m.attempt(
                db, self.context, "action"
            )["status"],
            "ALREADY_COMMITTED"
        )

        self.assertEqual(
            m.reconcile(
                db, effect["mission"],
                "action", store.effect_id(effect)
            )["status"],
            "LOCAL_EFFECT_RECONCILED"
        )

        self.assertEqual(store.current(db)["value"], 1)
