"""Dual-quorum certificate-policy transition authorization."""

import auneya_proof_v20 as p
import auneya_catchup_v23 as c
import auneya_keeper_challenge_v26 as h

VERSION = "2.10.0"
FORMAT = "auneya-policy-transition-v210"


def statement(network, old_pin, new_pin, epoch,
              sequence, checkpoint, previous):

    for value in (network, old_pin, new_pin, previous):
        p.hash_field(value)

    p.need(
        p.ZERO not in (network, old_pin, new_pin)
        and old_pin != new_pin,
        "Invalid policy transition"
    )

    p.need(
        type(epoch) is int
        and 0 <= epoch < p.MAX_SEQUENCE,
        "Invalid epoch"
    )

    c.validate_position(sequence, checkpoint)

    p.need(
        (epoch == 0) == (previous == p.ZERO),
        "Invalid previous transition"
    )

    return {
        "format": FORMAT,
        "network": network,
        "old_policy": old_pin,
        "new_policy": new_pin,
        "old_epoch": epoch,
        "new_epoch": epoch + 1,
        "sequence": sequence,
        "checkpoint": checkpoint,
        "previous": previous,
    }


def validate(body):
    p.exact(body, (
        "format", "network", "old_policy", "new_policy",
        "old_epoch", "new_epoch", "sequence",
        "checkpoint", "previous"
    ))

    expected = statement(
        body["network"], body["old_policy"],
        body["new_policy"], body["old_epoch"],
        body["sequence"], body["checkpoint"],
        body["previous"]
    )

    p.need(
        p.canon(body) == p.canon(expected),
        "Invalid transition statement"
    )


def payload(body, role):
    validate(body)
    p.need(role in ("old", "new"), "Invalid role")

    return {
        "format": "auneya-transition-vote-v210",
        "role": role,
        "statement": body,
    }


def sign(body, role, private_key):
    return {
        "signer": p.signer_id(p.public_key(private_key)),
        "signature": h.sign_payload(
            payload(body, role), private_key
        ),
    }


def quorum(body, role, votes, policy, pin):
    keys = p.validate_policy(policy, pin)

    p.need(
        policy["network"] == body["network"],
        "Network mismatch"
    )

    p.need(
        type(votes) is list
        and policy["threshold"] <= len(votes) <= len(keys),
        "Invalid quorum size"
    )

    seen = []

    for vote in votes:
        p.exact(vote, ("signer", "signature"))
        signer = p.hash_field(vote["signer"])

        p.need(
            signer in keys and signer not in seen,
            "Unauthorized or duplicate signer"
        )

        h.verify_signature(
            payload(body, role),
            vote["signature"],
            keys[signer]
        )

        seen.append(signer)

    p.need(seen == sorted(seen), "Noncanonical vote order")
    return seen


def assemble(body, old, new, old_votes, new_votes):
    return p.canon({
        "statement": body,
        "old_policy": old,
        "new_policy": new,
        "old_votes": sorted(old_votes, key=lambda x: x["signer"]),
        "new_votes": sorted(new_votes, key=lambda x: x["signer"]),
    })


def verify(raw, expected_statement):
    bundle = p.decode(raw)

    p.exact(bundle, (
        "statement", "old_policy", "new_policy",
        "old_votes", "new_votes"
    ))

    body = bundle["statement"]
    validate(body)
    validate(expected_statement)

    p.need(
        p.canon(body) == p.canon(expected_statement),
        "External transition pin mismatch"
    )

    old = quorum(
        body, "old", bundle["old_votes"],
        bundle["old_policy"], body["old_policy"]
    )

    new = quorum(
        body, "new", bundle["new_votes"],
        bundle["new_policy"], body["new_policy"]
    )

    return {
        "status": "DUAL_QUORUM_AUTHORIZED",
        "transition_id": p.digest(
            "AUNEYA-POLICY-TRANSITION-V210", body
        ),
        "new_epoch": body["new_epoch"],
        "old_signers": len(old),
        "new_signers": len(new),
        "overlap": len(set(old) & set(new)),
        "state_modified": False,
        "physical_independence_proven": False,
    }
