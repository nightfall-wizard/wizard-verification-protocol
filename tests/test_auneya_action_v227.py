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
import auneya_signed_receipt_v226 as receipts
import auneya_outcome_verify_v227 as m


class OutcomeTests(Fixture):

    def test_outcome_pins(self):
        effect = store.execute(
            self.database(), self.context, "action"
        )["effect"]

        receipt = receipts.issue(
            effect, self.context, "action",
            state_pin(0), state_pin(1), self.actor
        )

        args = (
            receipt, effect, self.context, "action",
            state_pin(0), state_pin(1),
            store.effect_id(effect),
            p.digest("AUNEYA-RECEIPT-V226", receipt)
        )

        self.assertEqual(
            m.verify(*args)["status"],
            "LOCAL_OUTCOME_VERIFIED"
        )

        for index in (4, 5, 6, 7):
            bad = list(args)
            bad[index] = "ff" * 32

            with self.assertRaises(ValueError):
                m.verify(*bad)
