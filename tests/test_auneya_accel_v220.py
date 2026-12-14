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

import auneya_mission_contract_v220 as m


class MissionTests(unittest.TestCase):

    def test_mission_schema(self):
        network = "aa" * 32
        authority = "bb" * 32

        contract = {
            "format": m.FORMAT,
            "network": network,
            "authority": authority,
            "nonce": "cc" * 32,
            "objective": "dd" * 32,
            "issued": 100,
            "expires": 200,
            "human_override": True,
            "budget": {
                "wall_ms": 10000,
                "memory_bytes": 1000000,
                "io_bytes": 100000,
                "max_actions": 2,
            },
            "actions": [
                {
                    "id": "observe",
                    "kind": "observe",
                    "target": "11" * 32,
                    "precondition": "22" * 32,
                    "postcondition": "33" * 32,
                    "depends_on": [],
                },
                {
                    "id": "verify",
                    "kind": "verify",
                    "target": "44" * 32,
                    "precondition": "55" * 32,
                    "postcondition": "66" * 32,
                    "depends_on": ["observe"],
                },
            ],
        }

        def verify(value):
            return m.verify(
                p.canon(value), network, authority, 150
            )

        result = verify(contract)

        self.assertEqual(
            result["status"], "MISSION_SCHEMA_VALIDATED"
        )

        self.assertFalse(result["execution_permitted"])
        self.assertFalse(result["authority_granted"])

        variants = []

        bad = copy.deepcopy(contract)
        bad["human_override"] = False
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["budget"]["wall_ms"] = True
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["budget"]["max_actions"] = 1
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["actions"][0]["depends_on"] = ["verify"]
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["actions"][1]["kind"] = "shell"
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["actions"][1]["command"] = "not-authorized"
        variants.append(bad)

        bad = copy.deepcopy(contract)
        bad["authority"] = "ff" * 32
        variants.append(bad)

        for bad in variants:
            with self.assertRaises(ValueError):
                verify(bad)

        with self.assertRaises(ValueError):
            m.verify(
                p.canon(contract),
                network, authority, 200
            )

        with self.assertRaises(ValueError):
            m.verify(
                p.canon(contract) + b"\n",
                network, authority, 150
            )
