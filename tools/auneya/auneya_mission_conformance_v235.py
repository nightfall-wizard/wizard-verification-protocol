"""Bounded mission execution and portable outcome verification."""

import argparse
import copy
import json

from pathlib import Path

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store
import auneya_resource_budget_v232 as budget
import auneya_signed_receipt_v226 as receipts
import auneya_outcome_verify_v227 as outcome

VERSION = "2.35.0"
FORMAT = "auneya-integrated-mission-v235"
DOMAIN = "AUNEYA-INTEGRATED-MISSION-V235"
MAX_BYTES = 65536
MAX_ACTIONS = 32


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(obj, fields):
    require(
        type(obj) is dict and set(obj) == set(fields),
        "Unexpected or missing fields"
    )


def bounded(obj):
    raw = p.canon(obj)
    require(
        len(raw) <= MAX_BYTES,
        "Document exceeds mission size limit"
    )
    return raw


def bundle_id(bundle):
    bounded(bundle)
    return p.digest(DOMAIN, bundle)


def context_for(document, policy, action, decision_time=None):
    return {
        "contract": document["contract"],
        "plan": document["plan"],
        "grant": document["grant"],
        "invocation": document["invocations"][action],
        "authority_key": document["authority_key"],
        "network": policy["network"],
        "actor": policy["actor"],
        "now": (
            policy["now"]
            if decision_time is None
            else decision_time
        ),
        "revoked": set(policy["revoked"]),
    }


def preflight(document, policy):
    exact(document, (
        "contract", "plan", "grant",
        "invocations", "authority_key"
    ))

    exact(policy, (
        "mission", "plan", "grant",
        "network", "authority", "actor",
        "now", "revoked"
    ))

    bounded(document)

    for name in (
        "mission", "plan", "grant",
        "network", "authority", "actor"
    ):
        p.hash_field(policy[name])

    require(
        type(policy["now"]) is int
        and policy["now"] >= 0,
        "Trusted decision time required"
    )

    require(
        type(policy["revoked"]) in (set, frozenset),
        "External revocation policy required"
    )

    require(
        len(policy["revoked"]) <= 4096,
        "Revocation list too large"
    )

    require(
        p.signer_id(document["authority_key"])
        == policy["authority"],
        "Authority pin mismatch"
    )

    contract = document["contract"]

    require(
        p.digest(
            "AUNEYA-MISSION-CONTRACT-V220",
            contract
        ) == policy["mission"],
        "Mission pin mismatch"
    )

    require(
        p.digest(
            "AUNEYA-PLAN-V222",
            document["plan"]
        ) == policy["plan"],
        "Plan pin mismatch"
    )

    require(
        auth.grant_id(document["grant"])
        == policy["grant"],
        "Grant pin mismatch"
    )

    actions = contract.get("actions")

    require(
        type(actions) is list
        and 1 <= len(actions) <= MAX_ACTIONS,
        "Unsupported mission size"
    )

    order = [item["id"] for item in actions]

    require(
        len(order) == len(set(order)),
        "Duplicate mission action"
    )

    require(
        type(document["invocations"]) is dict
        and set(document["invocations"]) == set(order),
        "Incomplete or excessive invocations"
    )

    first = context_for(document, policy, order[0])
    trace = plan.trace(first)

    require(
        list(trace) == order,
        "Mission action order mismatch"
    )

    # Validate all signed invocations before any state change.
    for action in order:
        context = context_for(document, policy, action)
        approved = auth.check(context, action)

        require(
            approved["mission"] == policy["mission"]
            and approved["plan"] == policy["plan"]
            and approved["grant"] == policy["grant"]
            and approved["actor"] == policy["actor"],
            "Action authorization mismatch"
        )

    return order, trace


def historical_context(document, policy, action, effect):
    when = effect["decision_time"]

    require(
        type(when) is int
        and 0 <= when <= policy["now"],
        "Invalid historical decision time"
    )

    require(
        effect["compensates"] is None,
        "Compensation requires its separate recovery profile"
    )

    return context_for(
        document, policy, action, decision_time=when
    )


def verify_entry(document, policy, action, entry, trace):
    exact(entry, ("action", "effect", "receipt"))

    require(
        entry["action"] == action,
        "Mission evidence order mismatch"
    )

    effect = entry["effect"]
    receipt = entry["receipt"]

    context = historical_context(
        document, policy, action, effect
    )

    target = trace[action]

    report = outcome.verify(
        receipt,
        effect,
        context,
        action,
        plan.state_pin(target["before"]),
        plan.state_pin(target["after"]),
        store.effect_id(effect),
        p.digest("AUNEYA-RECEIPT-V226", receipt),
    )

    require(
        report["status"] == "LOCAL_OUTCOME_VERIFIED"
        and report["mission"] == policy["mission"],
        "Outcome verification failed"
    )

    return report


def verify(document, policy, bundle, expected_bundle):
    """Read-only admission against independently supplied pins."""

    require(
        bundle_id(bundle) == p.hash_field(expected_bundle),
        "External bundle pin mismatch"
    )

    order, trace = preflight(document, policy)

    exact(bundle, (
        "format", "mission", "plan", "grant",
        "entries", "final_state"
    ))

    require(
        bundle["format"] == FORMAT
        and bundle["mission"] == policy["mission"]
        and bundle["plan"] == policy["plan"]
        and bundle["grant"] == policy["grant"],
        "Mission bundle identity mismatch"
    )

    entries = bundle["entries"]

    require(
        type(entries) is list
        and len(entries) == len(order),
        "Incomplete mission evidence"
    )

    for action, entry in zip(order, entries):
        verify_entry(
            document, policy, action, entry, trace
        )

    expected_final = {
        "network": policy["network"],
        "value": trace[order[-1]]["after"],
    }

    require(
        bundle["final_state"] == expected_final,
        "Final mission state mismatch"
    )

    return {
        "status": "LOCAL_MISSION_VERIFIED",
        "version": VERSION,
        "mission": policy["mission"],
        "bundle_id": expected_bundle,
        "verified_actions": len(order),
        "final_state": expected_final,
        "physical_outcome_proven": False,
        "independent_observer_proven": False,
        "independent_audit": False,
        "production_network_authorized": False,
        "economic_activation": False,
    }


def execute(path, document, policy, actor_key, wall_ms=3000):
    """Execute a bounded mission on a dedicated local task store."""

    document = copy.deepcopy(document)
    policy = copy.deepcopy(policy)

    order, trace = preflight(document, policy)

    require(
        p.signer_id(p.public_key(actor_key))
        == policy["actor"],
        "Receipt signer does not match authorized actor"
    )

    require(
        type(wall_ms) is int and 1 <= wall_ms <= 10000,
        "Invalid action reservation"
    )

    # Check that existing effects form a contiguous prefix.
    seen_gap = False
    expected_value = trace[order[0]]["before"]

    for action in order:
        previous = store.lookup(
            path, policy["mission"], action
        )

        if previous is None:
            seen_gap = True
            continue

        require(not seen_gap, "Non-contiguous persisted history")

        context = historical_context(
            document, policy, action, previous
        )

        receipt = receipts.issue(
            previous,
            context,
            action,
            plan.state_pin(trace[action]["before"]),
            plan.state_pin(trace[action]["after"]),
            actor_key,
        )

        verify_entry(
            document,
            policy,
            action,
            {
                "action": action,
                "effect": previous,
                "receipt": receipt,
            },
            trace,
        )

        expected_value = trace[action]["after"]

    require(
        store.current(path) == {
            "network": policy["network"],
            "value": expected_value,
        },
        "Persistent mission prefix does not match current state"
    )

    entries = []

    for action in order:
        context = context_for(document, policy, action)

        result = budget.execute(
            path, context, action, wall_ms
        )

        require(
            result["status"] in (
                "COMMITTED", "ALREADY_COMMITTED"
            ),
            "Unconfirmed execution outcome"
        )

        effect = result["effect"]

        historical = historical_context(
            document, policy, action, effect
        )

        target = trace[action]

        receipt = receipts.issue(
            effect,
            historical,
            action,
            plan.state_pin(target["before"]),
            plan.state_pin(target["after"]),
            actor_key,
        )

        entry = {
            "action": action,
            "effect": effect,
            "receipt": receipt,
        }

        verify_entry(
            document, policy, action, entry, trace
        )

        entries.append(entry)

    final_state = store.current(path)

    bundle = {
        "format": FORMAT,
        "mission": policy["mission"],
        "plan": policy["plan"],
        "grant": policy["grant"],
        "entries": entries,
        "final_state": final_state,
    }

    commitment = bundle_id(bundle)

    report = verify(
        document, policy, bundle, commitment
    )

    return {
        "bundle": bundle,
        "bundle_id": commitment,
        "local_verification": report,
    }


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON field")
        result[key] = value
    return result


def read_document(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)

    require(len(raw) <= MAX_BYTES, "Input too large")

    def invalid_constant(value):
        raise ValueError("Invalid JSON constant: " + value)

    return json.loads(
        raw,
        object_pairs_hook=unique_object,
        parse_constant=invalid_constant,
    )


def read_policy(path):
    policy = read_document(path)
    revoked = policy["revoked"]

    require(
        type(revoked) is list
        and len(revoked) <= 4096,
        "Invalid revocation list"
    )

    for value in revoked:
        p.hash_field(value)

    require(
        len(revoked) == len(set(revoked)),
        "Duplicate revocation identity"
    )

    policy["revoked"] = set(revoked)
    return policy


def main():
    parser = argparse.ArgumentParser(
        description="AUNEYA integrated mission conformance"
    )

    parser.add_argument("--version", action="version",
                        version=VERSION)

    commands = parser.add_subparsers(
        dest="command", required=True
    )

    run = commands.add_parser("execute")
    run.add_argument("--mission", required=True)
    run.add_argument("--policy", required=True)
    run.add_argument("--database", required=True)
    run.add_argument("--actor-key", required=True)
    run.add_argument("--wall-ms", type=int, default=3000)

    check = commands.add_parser("verify")
    check.add_argument("--mission", required=True)
    check.add_argument("--policy", required=True)
    check.add_argument("--bundle", required=True)
    check.add_argument("--expected-bundle", required=True)

    args = parser.parse_args()
    document = read_document(args.mission)
    policy = read_policy(args.policy)

    if args.command == "execute":
        result = execute(
            Path(args.database),
            document,
            policy,
            Path(args.actor_key),
            args.wall_ms,
        )
    else:
        result = verify(
            document,
            policy,
            read_document(args.bundle),
            args.expected_bundle,
        )

    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
