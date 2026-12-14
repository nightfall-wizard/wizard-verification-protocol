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

import auneya_evidence_adaptation_v233 as m


class AdaptationTests(unittest.TestCase):

    def test_fixed_criteria(self):
        criteria = {
            "format": "auneya-adaptation-criteria-v233",
            "mission": "11" * 32,
            "plan": "22" * 32,
            "dataset": "33" * 32,
            "outcome": "44" * 32,
            "samples": 5,
            "max_elapsed_ms": 1000,
            "max_rss_kib": 100000,
            "min_improvement_bps": 1000,
        }

        baseline = {
            "format": "auneya-measurement-v233",
            "mission": criteria["mission"],
            "plan": criteria["plan"],
            "dataset": criteria["dataset"],
            "outcome": criteria["outcome"],
            "samples": 5,
            "implementation": "55" * 32,
            "elapsed_ms": 100,
            "peak_rss_kib": 20000,
            "failures": 0,
        }

        candidate = dict(
            baseline,
            implementation="66" * 32,
            elapsed_ms=80
        )

        def evaluate(value):
            return m.evaluate(
                criteria,
                m.criteria_id(criteria),
                baseline,
                m.measurement_id(baseline),
                value,
                m.measurement_id(value)
            )

        self.assertEqual(
            evaluate(candidate)["status"],
            "CANDIDATE_MEETS_FIXED_CRITERIA"
        )

        self.assertEqual(
            evaluate(
                dict(candidate, elapsed_ms=110)
            )["status"],
            "CANDIDATE_REJECTED"
        )

        with self.assertRaises(ValueError):
            evaluate(
                dict(candidate, outcome="ff" * 32)
            )

        with self.assertRaises(ValueError):
            evaluate(dict(candidate, failures=1))

        with self.assertRaises(ValueError):
            m.evaluate(
                criteria, "ff" * 32,
                baseline, m.measurement_id(baseline),
                candidate, m.measurement_id(candidate)
            )
