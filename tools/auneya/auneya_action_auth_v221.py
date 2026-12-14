"""Explicit root grants and actor proof of possession."""

import subprocess
import tempfile
from pathlib import Path

import auneya_proof_v20 as p
import auneya_keeper_v24 as keeper
import auneya_mission_contract_v220 as mission

VERSION = "2.21.0"
FORMAT = "auneya-action-grant-v221"
DOMAIN = b"AUNEYA-ACTION-AUTH-V221\x00"

PURPOSES = (
    "grant", "invocation",
    "receipt", "delegation", "handoff"
)


def message(purpose, body):
    p.need(purpose in PURPOSES, "Invalid signature purpose")

    raw = p.canon({
        "purpose": purpose,
        "body": body
    })

    p.need(
        len(raw) <= p.MAX_DOCUMENT,
        "Signature document exceeds limit"
    )

    return DOMAIN + raw


def sign(purpose, body, key):
    key = keeper.validate_private_key(key)

    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "message"
        path.write_bytes(message(purpose, body))

        signature = p.openssl(
            "pkeyutl", "-sign", "-rawin",
            "-inkey", key, "-in", path
        )

    p.need(len(signature) == 64, "Invalid signature")

    return {
        "body": body,
        "public_key": p.public_key(key),
        "signature": signature.hex(),
    }


def verify_signature(purpose, envelope, expected_signer):
    p.exact(
        envelope,
        ("body", "public_key", "signature")
    )

    public = envelope["public_key"]

    p.need(
        p.signer_id(public) == p.hash_field(expected_signer),
        "Untrusted signing identity"
    )

    signature = p.hexbytes(envelope["signature"], 64)

    with tempfile.TemporaryDirectory() as d:
        root = Path(d)

        (root / "key").write_bytes(bytes.fromhex(public))
        (root / "message").write_bytes(
            message(purpose, envelope["body"])
        )
        (root / "signature").write_bytes(signature)

        try:
            p.openssl(
                "pkeyutl", "-verify", "-rawin",
                "-pubin", "-keyform", "DER",
                "-inkey", root / "key",
                "-in", root / "message",
                "-sigfile", root / "signature"
            )
        except subprocess.CalledProcessError:
            raise ValueError("Invalid Ed25519 signature") from None

    return envelope["body"]


def grant_id(grant):
    return p.digest("AUNEYA-GRANT-ID-V221", grant)


def sign_grant(body, key):
    return sign("grant", body, key)


def invoke(grant, action, key):
    mission.identifier(action)

    return sign(
        "invocation",
        {
            "format": "auneya-invocation-v221",
            "grant": grant_id(grant),
            "action": action,
        },
        key
    )


def check(context, action):

    mission.identifier(action)

    contract = context["contract"]
    authority = p.signer_id(context["authority_key"])
    now = context["now"]

    mission.validate(
        contract, context["network"], authority, now
    )

    mid = p.digest(
        "AUNEYA-MISSION-CONTRACT-V220",
        contract
    )

    plan_pin = p.digest(
        "AUNEYA-PLAN-V222",
        context["plan"]
    )

    grant = context["grant"]

    body = verify_signature("grant", grant, authority)

    p.exact(body, (
        "format", "network", "authority",
        "mission", "plan", "actor",
        "scope", "issued", "expires", "nonce"
    ))

    p.need(body["format"] == FORMAT, "Unknown grant format")

    for field in (
        "network", "authority",
        "mission", "plan", "actor", "nonce"
    ):
        p.hash_field(body[field])
        p.need(body[field] != p.ZERO, "Zero grant commitment")

    p.need(
        body["network"] == context["network"]
        and body["authority"] == authority
        and body["mission"] == mid
        and body["plan"] == plan_pin
        and body["actor"] == context["actor"],
        "Grant trust context mismatch"
    )

    mission.integer(body["issued"], 0, p.MAX_SEQUENCE)
    mission.integer(body["expires"], 0, p.MAX_SEQUENCE)

    p.need(
        contract["issued"] <= body["issued"]
        <= now < body["expires"] <= contract["expires"],
        "Grant expired or outside mission lifetime"
    )

    scope = body["scope"]

    p.need(
        type(scope) is list
        and 1 <= len(scope) <= mission.MAX_ACTIONS,
        "Invalid grant scope"
    )

    for item in scope:
        mission.identifier(item)

    allowed = {x["id"] for x in contract["actions"]}

    p.need(
        scope == sorted(set(scope))
        and set(scope) <= allowed
        and action in scope,
        "Action outside authorized scope"
    )

    revoked = context["revoked"]

    p.need(
        type(revoked) in (set, frozenset)
        and len(revoked) <= 4096,
        "Externally supplied revocation set required"
    )

    for item in revoked:
        p.hash_field(item)

    gid = grant_id(grant)

    p.need(
        gid not in revoked
        and authority not in revoked
        and body["actor"] not in revoked,
        "Authorization revoked"
    )

    invocation = verify_signature(
        "invocation",
        context["invocation"],
        body["actor"]
    )

    p.need(
        p.canon(invocation) == p.canon({
            "format": "auneya-invocation-v221",
            "grant": gid,
            "action": action,
        }),
        "Invocation scope mismatch"
    )

    return {
        "status": "ACTION_AUTHORIZED",
        "grant": gid,
        "mission": mid,
        "plan": plan_pin,
        "actor": body["actor"],
        "action": action,
    }
