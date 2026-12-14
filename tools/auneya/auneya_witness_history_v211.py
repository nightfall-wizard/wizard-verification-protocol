"""Pinned authenticated keeper-history verification."""

import auneya_proof_v20 as p
import auneya_catchup_v23 as c
import auneya_keeper_v24 as k

VERSION = "2.11.0"
MAX_HISTORY = 128
MAX_BYTES = 16 * 1024 * 1024


def audit(records, policy, pin, keeper,
          start_sequence, start_checkpoint,
          start_floor, target_floor):

    p.validate_policy(policy, pin)
    p.hash_field(keeper)
    p.hash_field(target_floor)

    p.need(
        c.floor_id(
            pin, start_sequence, start_checkpoint
        ) == start_floor,
        "Untrusted starting floor"
    )

    p.need(
        type(records) is list
        and 1 <= len(records) <= MAX_HISTORY,
        "History count exceeded"
    )

    sequence = start_sequence
    checkpoint = start_checkpoint
    checkpoints = []
    total = 0

    for record in records:
        p.exact(record, ("certificate", "head"))

        total += len(p.canon(record))
        p.need(total <= MAX_BYTES, "History size exceeded")

        certificate = record["certificate"]
        body = certificate["statement"]

        p.need(
            body["sequence"] == sequence + 1
            and body["previous"] == checkpoint,
            "History gap, replay or fork"
        )

        next_checkpoint = p.checkpoint_id(body)

        floor = c.floor_id(
            pin, sequence + 1, next_checkpoint
        )

        report = k.verify_head(
            record["head"], certificate, policy,
            pin, keeper, floor
        )

        p.need(
            report["sequence"] == sequence + 1
            and report["checkpoint"] == next_checkpoint,
            "Signed history mismatch"
        )

        sequence += 1
        checkpoint = next_checkpoint

        checkpoints.append({
            "sequence": sequence,
            "checkpoint": checkpoint
        })

    p.need(
        c.floor_id(pin, sequence, checkpoint) == target_floor,
        "Unexpected final history floor"
    )

    return {
        "status": "WITNESS_HISTORY_VERIFIED",
        "sequence": sequence,
        "checkpoint": checkpoint,
        "checkpoints": checkpoints,
        "history_id": p.digest(
            "AUNEYA-HISTORY-V211", checkpoints
        ),
    }


def compare(left, right, policy, pin, keeper,
            start_sequence, start_checkpoint,
            start_floor, left_floor, right_floor):

    a = audit(
        left, policy, pin, keeper,
        start_sequence, start_checkpoint,
        start_floor, left_floor
    )

    b = audit(
        right, policy, pin, keeper,
        start_sequence, start_checkpoint,
        start_floor, right_floor
    )

    first = {
        x["sequence"]: x["checkpoint"]
        for x in a["checkpoints"]
    }

    conflicts = [
        x["sequence"] for x in b["checkpoints"]
        if x["sequence"] in first
        and first[x["sequence"]] != x["checkpoint"]
    ]

    return {
        "status": (
            "AUTHENTICATED_CONFLICT"
            if conflicts else "NO_OBSERVED_CONFLICT"
        ),
        "conflicting_sequences": conflicts,
    }
