"""Deterministic cross-runtime adversarial campaign."""

import copy

import auneya_runtime_v216 as runtime

VERSION = "2.17.0"


def verdict(verifier, request):
    try:
        return ("ACCEPT", verifier(request))
    except (ValueError, KeyError, TypeError):
        return ("REJECT", None)


def variants(request):
    yield "valid", copy.deepcopy(request), "ACCEPT"

    for field in ("nonce", "policy", "keeper", "floor"):
        bad = copy.deepcopy(request)

        value = bad["challenge"][field]
        bad["challenge"][field] = (
            ("0" if value[0] != "0" else "1")
            + value[1:]
        )

        yield "challenge-" + field, bad, "REJECT"

    bad = copy.deepcopy(request)
    bad["now"] = bad["challenge"]["expires"]
    yield "expired", bad, "REJECT"

    bad = copy.deepcopy(request)
    bad["now"] = bad["challenge"]["issued"] - 1
    yield "future-challenge", bad, "REJECT"

    bad = copy.deepcopy(request)
    bad["policy"]["threshold"] = 1
    yield "weakened-policy", bad, "REJECT"

    bad = copy.deepcopy(request)
    bad["response"]["unexpected"] = True
    yield "unknown-field", bad, "REJECT"

    bad = copy.deepcopy(request)
    bad["response"]["payload"]["certificate"]["votes"].pop()
    yield "missing-quorum", bad, "REJECT"

    bad = copy.deepcopy(request)
    votes = bad["response"]["payload"]["certificate"]["votes"]
    votes[1] = votes[0]
    yield "duplicate-vote", bad, "REJECT"

    for index in range(32):
        bad = copy.deepcopy(request)

        signature = bytearray.fromhex(
            bad["response"]["signature"]
        )

        signature[index] ^= 1

        bad["response"]["signature"] = signature.hex()

        yield f"response-bitflip-{index}", bad, "REJECT"


def campaign(request):
    results = []

    for name, value, expected in variants(request):
        a = verdict(runtime.python_verify, value)
        b = verdict(runtime.node_verify, value)

        if a != b or a[0] != expected:
            raise AssertionError(
                f"Differential conformance failure: {name}"
            )

        results.append({
            "case": name,
            "verdict": a[0]
        })

    return {
        "status": "DIFFERENTIAL_CONFORMANCE_PASSED",
        "cases": len(results),
        "accepted": sum(
            x["verdict"] == "ACCEPT" for x in results
        ),
        "rejected": sum(
            x["verdict"] == "REJECT" for x in results
        ),
        "results": results,
    }
