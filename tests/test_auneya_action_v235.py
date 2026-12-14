import copy
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "tools/auneya")
)

from auneya_action_fixture import Fixture

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store
import auneya_signed_receipt_v226 as receipts
import auneya_mission_conformance_v235 as m


class IntegratedMissionTests(Fixture):

    def mission(self):
        context = copy.deepcopy(self.context)

        contract = context["contract"]
        second = copy.deepcopy(contract["actions"][0])

        second.update({
            "id": "second",
            "precondition": plan.state_pin(1),
            "postcondition": plan.state_pin(2),
            "depends_on": ["action"],
        })

        contract["actions"].append(second)

        mission_id = p.digest(
            "AUNEYA-MISSION-CONTRACT-V220",
            contract
        )

        context["plan"]["mission"] = mission_id

        context["plan"]["steps"].append({
            "id": "second",
            "op": "increment",
        })

        plan_id = p.digest(
            "AUNEYA-PLAN-V222", context["plan"]
        )

        grant_body = copy.deepcopy(context["grant"]["body"])

        grant_body.update({
            "mission": mission_id,
            "plan": plan_id,
            "scope": ["action", "second"],
        })

        grant = auth.sign_grant(
            grant_body, self.authority
        )

        document = {
            "contract": contract,
            "plan": context["plan"],
            "grant": grant,
            "authority_key": context["authority_key"],
            "invocations": {
                action: auth.invoke(
                    grant, action, self.actor
                )
                for action in ("action", "second")
            },
        }

        policy = {
            "mission": mission_id,
            "plan": plan_id,
            "grant": auth.grant_id(grant),
            "authority": p.signer_id(
                context["authority_key"]
            ),
            "actor": context["actor"],
            "network": context["network"],
            "now": context["now"],
            "revoked": set(),
        }

        return document, policy

    def test_complete_mission_and_replay(self):
        document, policy = self.mission()
        db = self.database()

        first = m.execute(
            db, document, policy, self.actor
        )

        self.assertEqual(store.current(db)["value"], 2)

        report = m.verify(
            document,
            policy,
            first["bundle"],
            first["bundle_id"],
        )

        self.assertEqual(
            report["status"], "LOCAL_MISSION_VERIFIED"
        )

        self.assertEqual(report["verified_actions"], 2)

        second = m.execute(
            db, document, policy, self.actor
        )

        self.assertEqual(
            first["bundle_id"], second["bundle_id"]
        )

        self.assertEqual(store.current(db)["value"], 2)

        self.assertFalse(
            report["production_network_authorized"]
        )

        self.assertFalse(report["independent_audit"])

    def test_forged_second_invocation_is_preflight_rejected(self):
        document, policy = self.mission()
        db = self.database()

        document["invocations"]["second"]["signature"] = (
            "00" * 64
        )

        with self.assertRaises(ValueError):
            m.execute(db, document, policy, self.actor)

        self.assertEqual(store.current(db)["value"], 0)

    def test_revocation_is_fail_closed(self):
        document, policy = self.mission()
        db = self.database()

        policy["revoked"].add(policy["grant"])

        with self.assertRaises(ValueError):
            m.execute(db, document, policy, self.actor)

        self.assertEqual(store.current(db)["value"], 0)

    def test_expired_authorization(self):
        document, policy = self.mission()
        db = self.database()

        policy["now"] = document["grant"]["body"]["expires"]

        with self.assertRaises(ValueError):
            m.execute(db, document, policy, self.actor)

        self.assertEqual(store.current(db)["value"], 0)

    def test_independent_authority_pin(self):
        document, policy = self.mission()
        db = self.database()

        policy["authority"] = "ff" * 32

        with self.assertRaises(ValueError):
            m.execute(db, document, policy, self.actor)

        self.assertEqual(store.current(db)["value"], 0)

    def test_wrong_signing_key(self):
        document, policy = self.mission()
        db = self.database()

        with self.assertRaises(ValueError):
            m.execute(db, document, policy, self.other)

        self.assertEqual(store.current(db)["value"], 0)

    def test_restart_after_committed_effect(self):
        document, policy = self.mission()
        db = self.database()

        with patch.object(
            receipts, "issue",
            side_effect=RuntimeError("Interrupted receipt")
        ):
            with self.assertRaises(RuntimeError):
                m.execute(
                    db, document, policy, self.actor
                )

        self.assertEqual(store.current(db)["value"], 1)

        result = m.execute(
            db, document, policy, self.actor
        )

        self.assertEqual(store.current(db)["value"], 2)

        self.assertEqual(
            result["local_verification"]["status"],
            "LOCAL_MISSION_VERIFIED"
        )

    def test_bundle_pin_mismatch(self):
        document, policy = self.mission()
        db = self.database()

        result = m.execute(
            db, document, policy, self.actor
        )

        with self.assertRaises(ValueError):
            m.verify(
                document,
                policy,
                result["bundle"],
                "ff" * 32,
            )

    def test_forged_receipt_even_with_recomputed_hash(self):
        document, policy = self.mission()
        db = self.database()

        result = m.execute(
            db, document, policy, self.actor
        )

        bad = copy.deepcopy(result["bundle"])
        bad["entries"][0]["receipt"]["signature"] = "00" * 64

        with self.assertRaises(ValueError):
            m.verify(
                document, policy, bad, m.bundle_id(bad)
            )

    def test_incomplete_or_reordered_evidence(self):
        document, policy = self.mission()
        db = self.database()

        result = m.execute(
            db, document, policy, self.actor
        )

        for entries in (
            result["bundle"]["entries"][:1],
            list(reversed(result["bundle"]["entries"])),
        ):
            bad = copy.deepcopy(result["bundle"])
            bad["entries"] = entries

            with self.assertRaises(ValueError):
                m.verify(
                    document, policy, bad, m.bundle_id(bad)
                )

    def test_fabricated_final_state(self):
        document, policy = self.mission()
        db = self.database()

        result = m.execute(
            db, document, policy, self.actor
        )

        bad = copy.deepcopy(result["bundle"])
        bad["final_state"]["value"] = 999

        with self.assertRaises(ValueError):
            m.verify(
                document, policy, bad, m.bundle_id(bad)
            )

    def test_revocation_after_execution(self):
        document, policy = self.mission()
        db = self.database()

        result = m.execute(
            db, document, policy, self.actor
        )

        policy["revoked"].add(policy["actor"])

        with self.assertRaises(ValueError):
            m.verify(
                document,
                policy,
                result["bundle"],
                result["bundle_id"],
            )

        self.assertEqual(store.current(db)["value"], 2)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            m.unique_object([
                ("mission", "first"),
                ("mission", "second"),
            ])
