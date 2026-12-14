"""Deterministic constrained action planning."""

import auneya_proof_v20 as p
import auneya_mission_contract_v220 as mission

VERSION = "2.22.0"
FORMAT = "auneya-plan-v222"
MAX_COUNTER = 1000000

TARGET = p.digest(
    "AUNEYA-LOCAL-TARGET-V222",
    {"target": "counter"}
)

OPERATIONS = {
    "observe": ("read",),
    "verify": ("read",),
    "propose": ("read",),
    "bounded-action": ("increment", "decrement"),
}


def state_pin(value):
    mission.integer(value, 0, MAX_COUNTER)

    return p.digest(
        "AUNEYA-LOCAL-COUNTER-V222",
        {"value": value}
    )


def step(op, value):
    mission.integer(value, 0, MAX_COUNTER)

    p.need(
        op in ("read", "increment", "decrement"),
        "Unsupported operation"
    )

    result = value + {
        "read": 0,
        "increment": 1,
        "decrement": -1
    }[op]

    mission.integer(result, 0, MAX_COUNTER)

    return result


def trace(context):

    contract = context["contract"]
    plan = context["plan"]

    mission.validate(
        contract,
        context["network"],
        p.signer_id(context["authority_key"]),
        context["now"]
    )

    p.exact(
        plan,
        ("format", "mission", "initial", "steps")
    )

    p.need(
        plan["format"] == FORMAT
        and plan["mission"] == p.digest(
            "AUNEYA-MISSION-CONTRACT-V220",
            contract
        ),
        "Invalid plan identity"
    )

    value = plan["initial"]
    state_pin(value)

    steps = plan["steps"]
    actions = contract["actions"]

    p.need(
        type(steps) is list
        and len(steps) == len(actions),
        "Incomplete or excessive action plan"
    )

    result = {}

    for instruction, action in zip(steps, actions):

        p.exact(instruction, ("id", "op"))

        p.need(
            instruction["id"] == action["id"]
            and instruction["op"] in OPERATIONS[action["kind"]],
            "Unauthorized instruction"
        )

        p.need(
            action["target"] == TARGET
            and action["precondition"] == state_pin(value),
            "Target or precondition mismatch"
        )

        after = step(instruction["op"], value)

        p.need(
            action["postcondition"] == state_pin(after),
            "Postcondition mismatch"
        )

        result[action["id"]] = {
            "op": instruction["op"],
            "before": value,
            "after": after,
            "depends_on": action["depends_on"],
        }

        value = after

    p.need(
        len(p.canon(plan)) <= 65536,
        "Plan size exceeded"
    )

    return result
