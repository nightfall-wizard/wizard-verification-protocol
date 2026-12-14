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

class AuthorizationTests(Fixture):

    def test_authorized(self):
        self.assertEqual(
            auth.check(self.context, "action")["status"],
            "ACTION_AUTHORIZED"
        )

    def test_forgery_expiry_revocation_scope(self):

        variants = []

        bad = copy.deepcopy(self.context)
        bad["grant"]["signature"] = "00" * 64
        variants.append(bad)

        bad = copy.deepcopy(self.context)
        bad["now"] = 400
        variants.append(bad)

        bad = copy.deepcopy(self.context)
        bad["revoked"].add(auth.grant_id(bad["grant"]))
        variants.append(bad)

        bad = copy.deepcopy(self.context)
        bad["plan"]["initial"] = 42
        variants.append(bad)

        bad = copy.deepcopy(self.context)
        bad["invocation"] = auth.invoke(
            bad["grant"], "action", self.other
        )
        variants.append(bad)

        for bad in variants:
            with self.assertRaises(ValueError):
                auth.check(bad, "action")

        with self.assertRaises(ValueError):
            auth.check(self.context, "unauthorized")
