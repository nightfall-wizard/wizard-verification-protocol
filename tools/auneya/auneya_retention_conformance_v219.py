"""Authenticated local queued portable-recovery admission."""

import auneya_proof_v20 as p
import auneya_wire_framing_v212 as wire
import auneya_offline_outbox_v214 as outbox
import auneya_runtime_v216 as runtime
import auneya_portable_recovery_v29 as portable
import auneya_keeper_quorum_v27 as quorum
import auneya_keeper_challenge_v26 as challenge

VERSION = "2.19.0"


def enqueue(queue, raw):
    portable.decode(raw)
    return outbox.put(queue, wire.encode(raw))


def admit(queue, item, database, policy, policy_pin,
          roster, quorum_pin, previous_floor, target_floor):

    raw = wire.decode(outbox.get(queue, item))
    bundle = portable.decode(raw)

    portable.pinned_context(
        bundle, policy, policy_pin, roster,
        quorum_pin, previous_floor, target_floor
    )

    now = challenge.clock_now()

    quorum.validate_group(
        bundle["group"], roster, quorum_pin, now
    )

    for response in bundle["responses"]:
        keeper = response["payload"]["challenge"]["keeper"]

        expected = quorum.member_challenge(
            bundle["group"], roster, quorum_pin,
            keeper, now=now
        )

        runtime.verify({
            "policy": policy,
            "challenge": expected,
            "response": response,
            "now": now,
        })

    report = portable.apply(
        raw, database, policy, policy_pin,
        roster, quorum_pin, previous_floor, target_floor
    )

    p.need(
        report["state_committed"] is True
        and report["challenge_consumed"] is True
        and report["floor"] == target_floor,
        "Admission not committed"
    )

    outbox.acknowledge(queue, item)

    return {
        "status": "INTEGRATED_RETENTION_COMMITTED",
        "floor": report["floor"],
        "bundle_id": report["bundle_id"],
        "state_committed": True,
        "challenge_consumed": True,
        "outbox_acknowledged": True,
        "physical_independence_proven": False,
        "external_retention_proven": False,
    }
