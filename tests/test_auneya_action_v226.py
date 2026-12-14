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
import auneya_signed_receipt_v226 as m


class ReceiptTests(Fixture):

    def test_receipt(self):

        effect = store.execute(
            self.database(), self.context, "action"
        )["effect"]

        receipt = m.issue(
            effect, self.context, "action",
            state_pin(0), state_pin(1), self.actor
        )

        args = (
            effect, self.context, "action",
            state_pin(0), state_pin(1)
        )

        self.assertEqual(
            m.verify(receipt, *args)["status"],
            "ACTION_RECEIPT_VERIFIED"
        )

        bad = copy.deepcopy(receipt)
        bad["body"]["after"] = "ff" * 32

        with self.assertRaises(ValueError):
            m.verify(bad, *args)

        bad = auth.sign(
            "receipt",
            receipt["body"],
            self.other
        )

        with self.assertRaises(ValueError):
            m.verify(bad, *args)
