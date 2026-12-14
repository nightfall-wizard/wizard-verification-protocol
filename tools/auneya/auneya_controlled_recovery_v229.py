"""Explicitly authorized compensating local transactions."""

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store
import auneya_state_evidence_v225 as evidence

VERSION = "2.29.0"


def compensate(
    path, original_context, original_action,
    new_context, new_action
):

    original = auth.check(
        original_context, original_action
    )

    forward = store.lookup(
        path, original["mission"], original_action
    )

    p.need(
        forward is not None,
        "Original effect not committed"
    )

    evidence.verify(
        forward, original_context, original_action,
        plan.state_pin(forward["before"]),
        plan.state_pin(forward["after"])
    )

    approval = auth.check(new_context, new_action)
    inverse = plan.trace(new_context)[new_action]

    p.need(
        approval["mission"] != original["mission"]
        and new_context["network"] == original_context["network"]
        and new_context["authority_key"]
            == original_context["authority_key"],
        "Separate compensating authorization required"
    )

    p.need(
        forward["before"] != forward["after"]
        and inverse["before"] == forward["after"]
        and inverse["after"] == forward["before"],
        "Unsupported compensation"
    )

    result = store.execute(
        path, new_context, new_action,
        compensates=store.effect_id(forward)
    )

    return {
        "status": "COMPENSATION_" + result["status"],
        "effect": result["effect"],
        "original_effect": store.effect_id(forward),
    }
