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

import auneya_runtime_v216 as m


class RuntimeTests(unittest.TestCase):

    def test_independent_crypto(self):
        with tempfile.TemporaryDirectory() as d:
            request = Sample(d).request()

            first = m.python_verify(request)
            second = m.node_verify(request)

            self.assertEqual(first, second)
            self.assertEqual(m.verify(request)["status"], "VERIFIED")

            bad = copy.deepcopy(request)
            bad["response"]["signature"] = "00" * 64

            for verifier in (m.python_verify, m.node_verify):
                with self.assertRaises(ValueError):
                    verifier(bad)
