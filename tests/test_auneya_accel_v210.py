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

import auneya_policy_transition_v210 as m


class TransitionTests(unittest.TestCase):

    def test_dual_quorum_and_attacks(self):
        with tempfile.TemporaryDirectory() as d:
            f = Sample(d)
            new_keys = []

            for i in range(3):
                key = Path(d) / f"new-{i}.pem"
                p.keygen(key, Path(d) / f"new-{i}.der")
                new_keys.append(key)

            new = p.make_policy(
                f.network,
                [p.public_key(x) for x in new_keys]
            )

            body = m.statement(
                f.network, f.pin, p.policy_id(new),
                0, 1, p.checkpoint_id(f.body1), p.ZERO
            )

            raw = m.assemble(
                body, f.policy, new,
                [m.sign(body, "old", x) for x in f.keys],
                [m.sign(body, "new", x) for x in new_keys]
            )

            self.assertEqual(
                m.verify(raw, body)["status"],
                "DUAL_QUORUM_AUTHORIZED"
            )

            for field in ("old_votes", "new_votes"):
                bad = p.decode(raw)
                bad[field].pop()

                with self.assertRaises(ValueError):
                    m.verify(p.canon(bad), body)

            bad = p.decode(raw)
            bad["old_votes"][1] = bad["old_votes"][0]

            with self.assertRaises(ValueError):
                m.verify(p.canon(bad), body)

            bad = p.decode(raw)
            bad["new_votes"][0]["signature"] = "00" * 64

            with self.assertRaises(ValueError):
                m.verify(p.canon(bad), body)

            bad = p.decode(raw)
            bad["old_votes"] = sorted(
                [m.sign(body, "new", x) for x in f.keys],
                key=lambda x: x["signer"]
            )

            with self.assertRaises(ValueError):
                m.verify(p.canon(bad), body)

            wrong = dict(body, checkpoint="ff" * 32)

            with self.assertRaises(ValueError):
                m.verify(raw, wrong)
