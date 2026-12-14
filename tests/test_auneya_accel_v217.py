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

import auneya_differential_v217 as m


class DifferentialTests(unittest.TestCase):

    def test_adversarial_campaign(self):
        with tempfile.TemporaryDirectory() as d:
            request = Sample(d).request()

            report = m.campaign(request)

            self.assertGreaterEqual(report["cases"], 40)
            self.assertEqual(report["accepted"], 1)

            self.assertEqual(
                report["rejected"], report["cases"] - 1
            )
