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
import auneya_controlled_recovery_v229 as m


class CompensationTests(Fixture):

    def test_authorized_compensation(self):
        db = self.database()

        store.execute(db, self.context, "action")

        inverse = self.make_context(
            initial=1,
            final=0,
            nonce="33" * 32,
            action="decrement"
        )

        report = m.compensate(
            db, self.context, "action",
            inverse, "action"
        )

        self.assertEqual(
            report["status"],
            "COMPENSATION_COMMITTED"
        )

        self.assertEqual(store.current(db)["value"], 0)

        replay = m.compensate(
            db, self.context, "action",
            inverse, "action"
        )

        self.assertEqual(
            replay["status"],
            "COMPENSATION_ALREADY_COMMITTED"
        )

        with self.assertRaises(ValueError):
            m.compensate(
                db, self.context, "action",
                self.context, "action"
            )
