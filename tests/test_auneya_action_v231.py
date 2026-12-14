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

import auneya_agent_coordination_v231 as m


class CoordinationTests(Fixture):

    def test_scoped_handoff(self):

        child = p.signer_id(p.public_key(self.other))

        delegation = m.delegate(
            self.context, child,
            ["action"], 300,
            "44" * 32, self.actor
        )

        handoff = m.accept(
            delegation, "action", self.other
        )

        report = m.verify(
            self.context, delegation, handoff, "action"
        )

        self.assertEqual(
            report["status"], "SCOPED_HANDOFF_VERIFIED"
        )

        self.assertFalse(
            report["execution_authority_granted"]
        )

        for scope, expires in (
            (["action", "extra"], 300),
            (["action"], 450),
            (["action"], 100)
        ):
            bad = m.delegate(
                self.context, child, scope,
                expires, "55" * 32, self.actor
            )

            with self.assertRaises(ValueError):
                m.verify(
                    self.context, bad,
                    m.accept(bad, "action", self.other),
                    "action"
                )
