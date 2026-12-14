"""Strict canonical, bounded, non-executing mission contracts."""

import re

import auneya_proof_v20 as p

VERSION = "2.20.0"
FORMAT = "auneya-mission-contract-v220"

MAX_WIRE = 65536
MAX_ACTIONS = 32

KINDS = (
    "observe",
    "verify",
    "propose",
    "bounded-action"
)


def integer(value, minimum, maximum):
    p.need(
        type(value) is int
        and minimum <= value <= maximum,
        "Invalid mission integer"
    )


def identifier(value):
    p.need(
        type(value) is str
        and re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value),
        "Invalid mission identifier"
    )


def validate(contract, expected_network,
             expected_authority, now):

    p.exact(contract, (
        "format", "network", "authority", "nonce",
        "objective", "issued", "expires",
        "budget", "actions", "human_override"
    ))

    p.need(contract["format"] == FORMAT, "Unknown mission format")

    for field in (
        "network", "authority", "nonce", "objective"
    ):
        p.hash_field(contract[field])

        p.need(
            contract[field] != p.ZERO,
            "Zero mission commitment"
        )

    p.need(
        contract["network"] == p.hash_field(expected_network)
        and contract["authority"] == p.hash_field(expected_authority),
        "Unexpected authority or network"
    )

    integer(now, 0, p.MAX_SEQUENCE)
    integer(contract["issued"], 0, p.MAX_SEQUENCE)
    integer(contract["expires"], 0, p.MAX_SEQUENCE)

    p.need(
        contract["issued"] <= now < contract["expires"]
        and 0 < contract["expires"] - contract["issued"] <= 86400,
        "Expired, future or excessive mission lifetime"
    )

    p.need(
        contract["human_override"] is True,
        "Human override must be required"
    )

    budget = contract["budget"]

    p.exact(
        budget,
        ("wall_ms", "memory_bytes", "io_bytes", "max_actions")
    )

    integer(budget["wall_ms"], 1, 3600000)
    integer(budget["memory_bytes"], 1, 1073741824)
    integer(budget["io_bytes"], 0, 1073741824)
    integer(budget["max_actions"], 1, MAX_ACTIONS)

    actions = contract["actions"]

    p.need(
        type(actions) is list
        and 1 <= len(actions) <= budget["max_actions"],
        "Mission action count exceeds budget"
    )

    seen = set()

    for action in actions:
        p.exact(action, (
            "id", "kind", "target",
            "precondition", "postcondition",
            "depends_on"
        ))

        identifier(action["id"])

        p.need(
            action["id"] not in seen
            and action["kind"] in KINDS,
            "Invalid action identity or kind"
        )

        for field in (
            "target", "precondition", "postcondition"
        ):
            p.hash_field(action[field])

            p.need(
                action[field] != p.ZERO,
                "Missing action commitment"
            )

        deps = action["depends_on"]

        p.need(
            type(deps) is list
            and len(deps) <= MAX_ACTIONS,
            "Invalid dependency list"
        )

        for dep in deps:
            identifier(dep)

        p.need(
            deps == sorted(set(deps))
            and all(dep in seen for dep in deps),
            "Unknown, duplicate or cyclic dependency"
        )

        seen.add(action["id"])

    p.need(
        len(p.canon(contract)) <= MAX_WIRE,
        "Mission contract too large"
    )

    return contract


def verify(raw, expected_network, expected_authority, now):
    p.need(
        type(raw) is bytes and 0 < len(raw) <= MAX_WIRE,
        "Invalid mission wire size"
    )

    contract = p.decode(raw)

    p.need(
        p.canon(contract) == raw,
        "Mission requires exact canonical encoding"
    )

    validate(
        contract, expected_network,
        expected_authority, now
    )

    return {
        "status": "MISSION_SCHEMA_VALIDATED",
        "mission_id": p.digest(
            "AUNEYA-MISSION-CONTRACT-V220", contract
        ),
        "actions": len(contract["actions"]),
        "authorization_signature_verified": False,
        "authority_granted": False,
        "execution_permitted": False,
        "resources_enforced": False,
        "human_override_required": True,
    }
