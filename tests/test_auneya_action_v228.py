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

import auneya_failure_classify_v228 as m


class ClassificationTests(unittest.TestCase):

    def test_uncertainty(self):

        self.assertEqual(
            m.classify(True, True, None, False, None),
            "INDETERMINATE"
        )

        self.assertEqual(
            m.classify(False, False, False, False, False),
            "REJECTED"
        )

        self.assertEqual(
            m.classify(True, True, True, True, False),
            "VERIFIED_SUCCESS"
        )

        self.assertEqual(
            m.classify(True, True, False, False, True),
            "FAILED_NO_RETAINED_EFFECT"
        )

        self.assertEqual(
            m.classify(True, True, True, False, False),
            "INDETERMINATE"
        )

        self.assertEqual(
            m.classify(False, True, True, False, False),
            "UNAUTHORIZED_EFFECT"
        )
