"""Outcome verification with externally supplied evidence pins."""

import auneya_proof_v20 as p
import auneya_signed_receipt_v226 as receipts
import auneya_bounded_plan_v222 as plan

VERSION = "2.27.0"


def verify(
    receipt, effect, context, action,
    expected_before, expected_after,
    expected_effect, expected_receipt
):

    report = receipts.verify(
        receipt, effect, context, action,
        expected_before, expected_after
    )

    p.need(
        report["effect_id"] == p.hash_field(expected_effect)
        and report["receipt_id"] == p.hash_field(expected_receipt),
        "External outcome pin mismatch"
    )

    action_spec = next(
        item for item in context["contract"]["actions"]
        if item["id"] == action
    )

    p.need(
        action_spec["precondition"] == expected_before
        and action_spec["postcondition"] == expected_after,
        "Mission outcome not satisfied"
    )

    trace = plan.trace(context)[action]

    p.need(
        plan.step(trace["op"], effect["before"])
        == effect["after"],
        "Outcome recomputation failed"
    )

    return {
        "status": "LOCAL_OUTCOME_VERIFIED",
        "effect_id": expected_effect,
        "receipt_id": expected_receipt,
        "mission": effect["mission"],
        "physical_outcome_proven": False,
        "independent_observer_proven": False,
    }
