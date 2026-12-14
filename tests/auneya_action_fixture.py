import tempfile
import unittest
from pathlib import Path

import auneya_proof_v20 as p
import auneya_mission_contract_v220 as mission
import auneya_action_auth_v221 as auth


def state_pin(value):
    return p.digest(
        "AUNEYA-LOCAL-COUNTER-V222",
        {"value": value}
    )


TARGET = p.digest(
    "AUNEYA-LOCAL-TARGET-V222",
    {"target": "counter"}
)


class Fixture(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

        self.authority = self.root / "authority.pem"
        self.actor = self.root / "actor.pem"
        self.other = self.root / "other.pem"

        for key in (
            self.authority,
            self.actor,
            self.other
        ):
            p.keygen(key, key.with_suffix(".der"))

        self.authority_public = p.public_key(self.authority)
        self.actor_public = p.public_key(self.actor)

        self.network = "ab" * 32
        self.now = 150

        self.context = self.make_context()

    def make_context(
        self, initial=0, final=1,
        nonce="11" * 32,
        action="increment"
    ):
        kind = (
            "observe"
            if action == "read"
            else "bounded-action"
        )

        contract = {
            "format": mission.FORMAT,
            "network": self.network,
            "authority": p.signer_id(
                self.authority_public
            ),
            "nonce": nonce,
            "objective": "22" * 32,
            "issued": 100,
            "expires": 500,
            "human_override": True,
            "budget": {
                "wall_ms": 15000,
                "memory_bytes": 268435456,
                "io_bytes": 16384,
                "max_actions": 4,
            },
            "actions": [{
                "id": "action",
                "kind": kind,
                "target": TARGET,
                "precondition": state_pin(initial),
                "postcondition": state_pin(final),
                "depends_on": [],
            }]
        }

        mid = p.digest(
            "AUNEYA-MISSION-CONTRACT-V220",
            contract
        )

        plan = {
            "format": "auneya-plan-v222",
            "mission": mid,
            "initial": initial,
            "steps": [{
                "id": "action",
                "op": action,
            }]
        }

        pin = p.digest("AUNEYA-PLAN-V222", plan)

        body = {
            "format": auth.FORMAT,
            "network": self.network,
            "authority": p.signer_id(
                self.authority_public
            ),
            "mission": mid,
            "plan": pin,
            "actor": p.signer_id(self.actor_public),
            "scope": ["action"],
            "issued": 100,
            "expires": 400,
            "nonce": p.digest("GRANT-NONCE", contract),
        }

        grant = auth.sign_grant(body, self.authority)

        invocation = auth.invoke(
            grant, "action", self.actor
        )

        return {
            "contract": contract,
            "plan": plan,
            "grant": grant,
            "invocation": invocation,
            "authority_key": self.authority_public,
            "network": self.network,
            "actor": p.signer_id(self.actor_public),
            "now": self.now,
            "revoked": set(),
        }

    def database(self, name="state.sqlite", value=0):
        import auneya_task_store_v223 as store

        path = self.root / name
        store.initialize(path, self.network, value)
        return path
