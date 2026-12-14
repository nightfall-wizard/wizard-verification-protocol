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

import auneya_artifact_commitments_v215 as m


class ArtifactTests(unittest.TestCase):

    def test_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            file = root / "evidence.bin"

            file.write_bytes(b"actual evidence")

            commit = "ab" * 20

            manifest = m.create(
                root, commit, ["evidence.bin"]
            )

            pin = m.manifest_id(manifest)

            self.assertEqual(
                m.verify(
                    root, p.canon(manifest), commit, pin
                )["status"],
                "PINNED_ARTIFACTS_VERIFIED"
            )

            file.write_bytes(b"changed")

            with self.assertRaises(ValueError):
                m.verify(
                    root, p.canon(manifest), commit, pin
                )

            for invalid in (
                "../outside", "/absolute", "a//b"
            ):
                with self.assertRaises(ValueError):
                    m.create(root, commit, [invalid])

            (root / "link").symlink_to(file)

            with self.assertRaises(OSError):
                m.create(root, commit, ["link"])

            with self.assertRaises(ValueError):
                m.create(
                    root, commit,
                    ["evidence.bin", "evidence.bin"]
                )
