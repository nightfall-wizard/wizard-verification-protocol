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

import auneya_witness_history_v211 as m


class HistoryTests(unittest.TestCase):

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            f = Sample(d)
            identity, key, db, head = f.keeper("audit")

            first = {"certificate": f.cert1, "head": head}

            second = {
                "certificate": f.cert2,
                "head": k.sign_head(
                    f.cert2, f.policy, f.pin, key
                )
            }

            args = (
                f.policy, f.pin, identity,
                0, p.ZERO, f.zero
            )

            result = m.audit(
                [first, second], *args, f.floor2
            )

            self.assertEqual(result["sequence"], 2)

            for records in (
                [second, first], [first, first], [second]
            ):
                with self.assertRaises(ValueError):
                    m.audit(records, *args, f.floor2)

            fork_body = p.statement(
                f.pin, 2, p.checkpoint_id(f.body1),
                "ff" * 32
            )

            fork_cert = f.certificate(fork_body)
            fork = {
                "certificate": fork_cert,
                "head": k.sign_head(
                    fork_cert, f.policy, f.pin, key
                )
            }

            fork_floor = c.floor_id(
                f.pin, 2, p.checkpoint_id(fork_body)
            )

            report = m.compare(
                [first, second], [first, fork],
                *args, f.floor2, fork_floor
            )

            self.assertEqual(
                report["conflicting_sequences"], [2]
            )
