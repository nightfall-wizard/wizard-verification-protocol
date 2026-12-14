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

import auneya_resource_profile_v218 as m


class ResourceTests(unittest.TestCase):

    def test_actual_measurement(self):
        with tempfile.TemporaryDirectory() as d:
            request = Sample(d).request()

            report = m.profile(request)

            self.assertEqual(
                report["status"], "RESOURCE_PROFILE_PASSED"
            )

            self.assertGreater(report["peak_rss_kib"], 0)
            self.assertGreater(report["input_bytes"], 0)

            self.assertLessEqual(
                report["elapsed_ms"], report["timeout_ms"]
            )

            with self.assertRaises(ValueError):
                m.profile(request, timeout_ms=0)

            with self.assertRaises(ValueError):
                m.profile(request, max_rss_kib=1024)
