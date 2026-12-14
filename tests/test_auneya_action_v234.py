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
import auneya_autonomy_conformance_v234 as m


class AutonomyAdversarialTests(Fixture):

    def test_adversarial_campaign(self):

        db = self.database()

        report = m.campaign(
            db, self.context, "action"
        )

        self.assertEqual(
            report["status"],
            "ADVERSARIAL_CONFORMANCE_PASSED"
        )

        self.assertGreaterEqual(
            report["negative_cases"], 50
        )

        self.assertEqual(
            store.current(db)["value"], 1
        )

        self.assertFalse(report["production_ready"])
