"""Python/Node.js independent keeper-profile verification."""

import json
import subprocess
from pathlib import Path

import auneya_proof_v20 as p
import auneya_keeper_challenge_v26 as h

VERSION = "2.16.0"
MAX_INPUT = 1024 * 1024
NODE = Path(__file__).with_suffix(".js")


def python_verify(request):
    p.exact(
        request, ("policy", "challenge", "response", "now")
    )

    p.need(
        type(request["now"]) is int
        and 0 <= request["now"] <= p.MAX_SEQUENCE,
        "Invalid externally supplied verification time"
    )

    report = h.verify_payload(
        request["challenge"],
        request["response"],
        request["policy"],
        request["now"]
    )

    return {
        "status": "VERIFIED",
        "sequence": report["sequence"],
        "checkpoint": report["checkpoint"],
        "floor": report["floor"],
        "keeper": report["keeper"],
    }


def node_verify(request):
    raw = p.canon(request)

    p.need(
        len(raw) <= MAX_INPUT,
        "Runtime input budget exceeded"
    )

    result = subprocess.run(
        ["node", str(NODE)],
        input=raw,
        capture_output=True,
        timeout=30
    )

    if result.returncode == 1:
        raise ValueError(
            "Independent runtime rejected evidence"
        )

    if result.returncode != 0:
        raise RuntimeError("Independent runtime unavailable")

    return json.loads(result.stdout)


def verify(request):
    primary = python_verify(request)
    independent = node_verify(request)

    p.need(
        primary == independent,
        "Cross-runtime verification disagreement"
    )

    return primary
