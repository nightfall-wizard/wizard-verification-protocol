"""Single-hop scoped delegation and signed handoff."""

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_mission_contract_v220 as mission

VERSION = "2.31.0"


def delegate(context, child, scope, expires, nonce, parent_key):

    p.need(
        p.signer_id(p.public_key(parent_key)) == context["actor"],
        "Delegator key mismatch"
    )

    return auth.sign(
        "delegation",
        {
            "format": "auneya-delegation-v231",
            "parent_grant": auth.grant_id(context["grant"]),
            "parent": context["actor"],
            "child": p.hash_field(child),
            "scope": scope,
            "expires": expires,
            "nonce": p.hash_field(nonce),
        },
        parent_key
    )


def delegation_id(delegation):
    return p.digest(
        "AUNEYA-DELEGATION-V231", delegation
    )


def accept(delegation, action, child_key):

    return auth.sign(
        "handoff",
        {
            "format": "auneya-handoff-v231",
            "delegation": delegation_id(delegation),
            "action": action,
        },
        child_key
    )


def verify(context, delegation, handoff, action):

    approval = auth.check(context, action)

    body = auth.verify_signature(
        "delegation", delegation, approval["actor"]
    )

    p.exact(body, (
        "format", "parent_grant", "parent",
        "child", "scope", "expires", "nonce"
    ))

    p.need(
        body["format"] == "auneya-delegation-v231"
        and body["parent_grant"] == approval["grant"]
        and body["parent"] == approval["actor"],
        "Delegation parent mismatch"
    )

    p.hash_field(body["child"])
    p.hash_field(body["nonce"])

    p.need(
        body["child"] not in (p.ZERO, body["parent"])
        and body["nonce"] != p.ZERO,
        "Invalid delegation identity"
    )

    mission.integer(body["expires"], 0, p.MAX_SEQUENCE)

    p.need(
        context["now"] < body["expires"]
        <= context["grant"]["body"]["expires"],
        "Invalid delegation lifetime"
    )

    scope = body["scope"]

    p.need(
        type(scope) is list
        and 1 <= len(scope) <= mission.MAX_ACTIONS,
        "Invalid delegation scope"
    )

    for item in scope:
        mission.identifier(item)

    p.need(
        scope == sorted(set(scope))
        and set(scope) <= set(context["grant"]["body"]["scope"])
        and action in scope,
        "Delegation privilege expansion"
    )

    did = delegation_id(delegation)

    p.need(
        did not in context["revoked"]
        and body["child"] not in context["revoked"],
        "Delegation revoked"
    )

    accepted = auth.verify_signature(
        "handoff", handoff, body["child"]
    )

    p.need(
        p.canon(accepted) == p.canon({
            "format": "auneya-handoff-v231",
            "delegation": did,
            "action": action,
        }),
        "Handoff mismatch"
    )

    return {
        "status": "SCOPED_HANDOFF_VERIFIED",
        "delegation": did,
        "child": body["child"],
        "action": action,
        "transitive_authority": False,
        "execution_authority_granted": False,
    }
