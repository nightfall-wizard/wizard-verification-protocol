"""Deterministic negative authorization and execution corpus."""

import copy

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store
import auneya_resource_budget_v232 as budget

VERSION = "2.34.0"


def variants(context):

    bad = copy.deepcopy(context)
    bad["grant"]["signature"] = "00" * 64
    yield "forged-grant", bad

    bad = copy.deepcopy(context)
    bad["invocation"]["signature"] = "00" * 64
    yield "forged-invocation", bad

    bad = copy.deepcopy(context)
    bad["now"] = bad["grant"]["body"]["expires"]
    yield "expired-authority", bad

    bad = copy.deepcopy(context)
    bad["revoked"].add(
        auth.grant_id(bad["grant"])
    )
    yield "revoked-grant", bad

    bad = copy.deepcopy(context)
    bad["revoked"].add(bad["actor"])
    yield "revoked-actor", bad

    bad = copy.deepcopy(context)
    bad["actor"] = "ff" * 32
    yield "actor-substitution", bad

    bad = copy.deepcopy(context)
    bad["network"] = "ff" * 32
    yield "network-substitution", bad

    bad = copy.deepcopy(context)
    bad["contract"]["human_override"] = False
    yield "human-override-removal", bad

    for op in (
        "shell", "exec", "filesystem",
        "network", "spawn", "__import__"
    ):
        bad = copy.deepcopy(context)
        bad["plan"]["steps"][0]["op"] = op
        yield "boundary-" + op, bad

    for field in (
        "wall_ms", "memory_bytes",
        "io_bytes", "max_actions"
    ):
        bad = copy.deepcopy(context)
        bad["contract"]["budget"][field] = -1
        yield "invalid-budget-" + field, bad

    for field in (
        "target", "precondition", "postcondition"
    ):
        bad = copy.deepcopy(context)
        bad["contract"]["actions"][0][field] = "ff" * 32
        yield "changed-" + field, bad

    for index in range(32):
        bad = copy.deepcopy(context)

        signature = bytearray.fromhex(
            bad["grant"]["signature"]
        )

        signature[index] ^= 1

        bad["grant"]["signature"] = signature.hex()

        yield f"grant-bitflip-{index}", bad


def campaign(path, context, action):

    before = store.current(path)
    results = []

    for name, invalid in variants(context):

        rejected = False

        try:
            budget.execute(
                path, invalid, action, 3000
            )
        except ValueError:
            rejected = True

        p.need(
            rejected,
            "Adversarial case accepted: " + name
        )

        p.need(
            store.current(path) == before,
            "Unauthorized state change: " + name
        )

        results.append({
            "case": name,
            "status": "REJECTED_NO_STATE_CHANGE"
        })

    positive = budget.execute(
        path, context, action, 3000
    )

    p.need(
        positive["status"] == "COMMITTED",
        "Positive control failed"
    )

    replay = budget.execute(
        path, context, action, 3000
    )

    p.need(
        replay["status"] == "ALREADY_COMMITTED"
        and replay["effect"] == positive["effect"],
        "Duplicate effect detected"
    )

    return {
        "status": "ADVERSARIAL_CONFORMANCE_PASSED",
        "negative_cases": len(results),
        "positive_control": True,
        "duplicate_effect_rejected": True,
        "results": results,
        "production_ready": False,
        "independent_audit": False,
    }
