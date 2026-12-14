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

import socket
import time
import struct
import auneya_wire_framing_v212 as m


class FramingTests(unittest.TestCase):

    def test_frame(self):
        raw = m.encode(b"AUNEYA")
        self.assertEqual(m.decode(raw), b"AUNEYA")

        for invalid in (
            raw[:-1],
            raw + b"x",
            b"XXXX" + raw[4:],
            struct.pack("!4sI", m.MAGIC, m.MAX_PAYLOAD + 1),
            b"",
        ):
            with self.assertRaises(ValueError):
                m.decode(invalid)

    def test_socket_and_deadline(self):
        left, right = socket.socketpair()

        with left, right:
            m.send(
                left, b"evidence", time.monotonic() + 2
            )

            self.assertEqual(
                m.receive(right, time.monotonic() + 2),
                b"evidence"
            )

            with self.assertRaises(TimeoutError):
                m.receive(right, time.monotonic() + 0.02)

    def test_truncated_stream(self):
        left, right = socket.socketpair()

        with left, right:
            left.sendall(m.encode(b"abc")[:-1])
            left.shutdown(socket.SHUT_WR)

            with self.assertRaises(EOFError):
                m.receive(right, time.monotonic() + 2)
