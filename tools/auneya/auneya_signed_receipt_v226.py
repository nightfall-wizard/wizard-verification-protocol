"""Actor-signed action and outcome receipts."""

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_state_evidence_v225 as evidence

VERSION = "2.26.0"


def issue(effect, context, action, before, after, key):

    report = evidence.verify(
        effect, context, action, before, after
    )

    p.need(
        p.signer_id(p.public_key(key)) == effect["actor"],
        "Receipt signing identity mismatch"
    )

    return auth.sign(
        "receipt",
        {
            "format": "auneya-action-receipt-v226",
            "mission": effect["mission"],
            "grant": effect["grant"],
            "actor": effect["actor"],
            "action": action,
            "effect": report["effect_id"],
            "before": before,
            "after": after,
        },
        key
    )


def verify(receipt, effect, context, action, before, after):

    report = evidence.verify(
        effect, context, action, before, after
    )

    body = auth.verify_signature(
        "receipt", receipt, context["actor"]
    )

    expected = {
        "format": "auneya-action-receipt-v226",
        "mission": effect["mission"],
        "grant": effect["grant"],
        "actor": effect["actor"],
        "action": action,
        "effect": report["effect_id"],
        "before": before,
        "after": after,
    }

    p.need(
        p.canon(body) == p.canon(expected),
        "Receipt evidence mismatch"
    )

    return {
        "status": "ACTION_RECEIPT_VERIFIED",
        "receipt_id": p.digest(
            "AUNEYA-RECEIPT-V226", receipt
        ),
        "effect_id": report["effect_id"],
    }
