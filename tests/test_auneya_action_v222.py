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

import auneya_bounded_plan_v222 as m


class PlanningTests(Fixture):

    def test_plan_and_escapes(self):
        self.assertEqual(
            m.trace(self.context)["action"]["after"],
            1
        )

        for op in (
            "shell", "filesystem", "network",
            "spawn", "decrement"
        ):
            bad = copy.deepcopy(self.context)
            bad["plan"]["steps"][0]["op"] = op

            with self.assertRaises(ValueError):
                m.trace(bad)

        bad = copy.deepcopy(self.context)
        bad["plan"]["steps"].append(
            bad["plan"]["steps"][0]
        )

        with self.assertRaises(ValueError):
            m.trace(bad)
