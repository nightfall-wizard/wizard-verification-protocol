"""Verify commitments and local state-transition evidence."""

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store

VERSION = "2.25.0"


def verify(effect, context, action, before_pin, after_pin):

    approval = auth.check(context, action)
    expected = plan.trace(context)[action]

    p.exact(effect, (
        "format", "network", "mission", "plan",
        "action", "actor", "grant", "before", "after",
        "decision_time", "compensates"
    ))

    p.need(
        effect["format"] == "auneya-local-effect-v223"
        and effect["network"] == context["network"]
        and effect["mission"] == approval["mission"]
        and effect["plan"] == approval["plan"]
        and effect["actor"] == approval["actor"]
        and effect["grant"] == approval["grant"]
        and effect["action"] == action,
        "Effect authorization mismatch"
    )

    p.need(
        type(effect["decision_time"]) is int
        and effect["decision_time"] == context["now"],
        "Historical decision context required"
    )

    if effect["compensates"] is not None:
        p.hash_field(effect["compensates"])

    p.need(
        effect["before"] == expected["before"]
        and effect["after"] == expected["after"],
        "Unexpected state transition"
    )

    before = plan.state_pin(effect["before"])
    after = plan.state_pin(effect["after"])

    p.need(
        before == p.hash_field(before_pin)
        and after == p.hash_field(after_pin),
        "Independent state pin mismatch"
    )

    return {
        "status": "STATE_COMMITMENTS_VERIFIED",
        "effect_id": store.effect_id(effect),
        "before": before,
        "after": after,
        "observation_origin_proven": False,
    }
