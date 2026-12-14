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

from unittest.mock import patch
import auneya_wire_framing_v212 as w
import auneya_offline_outbox_v214 as m


class OutboxTests(unittest.TestCase):

    def test_restart_duplicate_capacity_and_ack(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "outbox.sqlite"
            m.initialize(db)

            raw = w.encode(b"one")
            item = m.put(db, raw)

            self.assertEqual(m.put(db, raw), item)
            self.assertEqual(m.get(db, item), raw)
            self.assertEqual(m.peek(db), (item, raw))

            with patch.object(m, "MAX_ENTRIES", 1):
                with self.assertRaises(ValueError):
                    m.put(db, w.encode(b"two"))

            self.assertEqual(m.get(db, item), raw)

            m.acknowledge(db, item)

            self.assertIsNone(m.peek(db))

            with self.assertRaises(ValueError):
                m.get(db, item)

    def test_malformed_frame(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / "outbox.sqlite"
            m.initialize(db)

            with self.assertRaises(ValueError):
                m.put(db, b"invalid")

            self.assertIsNone(m.peek(db))
