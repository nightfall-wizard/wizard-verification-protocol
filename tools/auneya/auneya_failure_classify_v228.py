"""Conservative effect-state classification."""

import auneya_proof_v20 as p

VERSION = "2.28.0"


def classify(
    authorized, started, committed,
    evidence_verified, rollback_verified
):

    for value in (
        authorized, started, committed,
        evidence_verified, rollback_verified
    ):
        p.need(
            value is None or type(value) is bool,
            "Invalid observation state"
        )

    if committed is True and rollback_verified is True:
        return "INCONSISTENT_EVIDENCE"

    if started is False and committed is True:
        return "INCONSISTENT_EVIDENCE"

    if authorized is False and committed is True:
        return "UNAUTHORIZED_EFFECT"

    if (
        authorized is False
        and started is False
        and committed is False
    ):
        return "REJECTED"

    if (
        authorized is True
        and started is True
        and committed is True
        and evidence_verified is True
        and rollback_verified is not True
    ):
        return "VERIFIED_SUCCESS"

    if (
        committed is False
        and rollback_verified is True
        and started is True
    ):
        return "FAILED_NO_RETAINED_EFFECT"

    if (
        authorized is True
        and started is False
        and committed is False
    ):
        return "NOT_STARTED"

    return "INDETERMINATE"
