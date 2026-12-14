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
import auneya_resource_budget_v232 as m


class ResourceBudgetTests(Fixture):

    def test_budget_and_execution(self):

        db = self.database()

        result = m.execute(
            db, self.context, "action", 3000
        )

        self.assertEqual(result["status"], "COMMITTED")
        self.assertEqual(store.current(db)["value"], 1)

        self.assertEqual(
            result["resource_reservation"]["attempts"],
            1
        )

        self.assertEqual(
            m.execute(
                db, self.context, "action", 3000
            )["status"],
            "ALREADY_COMMITTED"
        )

    def test_persistent_exhaustion(self):
        db = self.database()

        m.reserve(db, self.context, "action", 3000)
        m.reserve(db, self.context, "action", 3000)

        with self.assertRaises(ValueError):
            m.reserve(
                db, self.context, "action", 3000
            )

        with self.assertRaises(ValueError):
            m.reserve(
                db, self.context, "action", 10001
            )
