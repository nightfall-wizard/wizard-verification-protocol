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
import auneya_state_evidence_v225 as m


class EvidenceTests(Fixture):

    def test_state_commitments(self):
        db = self.database()

        effect = store.execute(
            db, self.context, "action"
        )["effect"]

        self.assertEqual(
            m.verify(
                effect, self.context, "action",
                state_pin(0), state_pin(1)
            )["status"],
            "STATE_COMMITMENTS_VERIFIED"
        )

        bad = dict(effect, after=2)

        with self.assertRaises(ValueError):
            m.verify(
                bad, self.context, "action",
                state_pin(0), state_pin(2)
            )

        with self.assertRaises(ValueError):
            m.verify(
                effect, self.context, "action",
                state_pin(0), state_pin(2)
            )
