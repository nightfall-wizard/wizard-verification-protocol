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

import subprocess
import auneya_isolated_action_v224 as m


class IsolationTests(Fixture):

    def test_fixed_worker(self):
        db = self.database()

        result = m.execute(
            db, self.context, "action"
        )

        self.assertEqual(result["status"], "COMMITTED")

        for op in (
            "shell", "filesystem", "network",
            "exec", "subprocess", "__import__"
        ):
            with self.assertRaises(ValueError):
                m.evaluate(op, 0, 268435456, 3000)

            direct = subprocess.run(
                [
                    sys.executable, "-I", "-S",
                    str(m.WORKER), "268435456"
                ],
                input=p.canon({"op": op, "value": 0}),
                capture_output=True,
                timeout=5
            )

            self.assertNotEqual(direct.returncode, 0)
