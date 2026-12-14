"""Fixed-criteria comparison of pinned measurements."""

import auneya_proof_v20 as p
import auneya_mission_contract_v220 as mission

VERSION = "2.33.0"


def criteria_id(criteria):
    return p.digest(
        "AUNEYA-ADAPTATION-CRITERIA-V233",
        criteria
    )


def measurement_id(measurement):
    return p.digest(
        "AUNEYA-ADAPTATION-MEASUREMENT-V233",
        measurement
    )


def validate_measurement(record, expected_pin, criteria):

    p.exact(record, (
        "format", "mission", "plan", "dataset",
        "outcome", "implementation",
        "elapsed_ms", "peak_rss_kib", "samples",
        "failures"
    ))

    p.need(
        record["format"] == "auneya-measurement-v233"
        and measurement_id(record) == p.hash_field(expected_pin),
        "Untrusted measurement commitment"
    )

    for field in (
        "mission", "plan", "dataset",
        "outcome", "implementation"
    ):
        p.hash_field(record[field])

    for field in (
        "mission", "plan", "dataset", "outcome"
    ):
        p.need(
            record[field] == criteria[field],
            "Comparison context changed"
        )

    for field in (
        "elapsed_ms", "peak_rss_kib", "samples"
    ):
        mission.integer(
            record[field], 1, p.MAX_SEQUENCE
        )

    mission.integer(
        record["failures"], 0, record["samples"]
    )

    p.need(
        record["samples"] == criteria["samples"]
        and record["failures"] == 0,
        "Insufficient successful measurements"
    )


def evaluate(
    criteria, expected_criteria,
    baseline, baseline_pin,
    candidate, candidate_pin
):

    p.exact(criteria, (
        "format", "mission", "plan", "dataset",
        "outcome", "samples",
        "max_elapsed_ms", "max_rss_kib",
        "min_improvement_bps"
    ))

    p.need(
        criteria["format"] == "auneya-adaptation-criteria-v233"
        and criteria_id(criteria) == p.hash_field(expected_criteria),
        "Evaluation criteria pin mismatch"
    )

    for field in (
        "mission", "plan", "dataset", "outcome"
    ):
        p.hash_field(criteria[field])

    mission.integer(criteria["samples"], 3, 100000)
    mission.integer(criteria["max_elapsed_ms"], 1, p.MAX_SEQUENCE)
    mission.integer(criteria["max_rss_kib"], 1, p.MAX_SEQUENCE)
    mission.integer(criteria["min_improvement_bps"], 1, 10000)

    validate_measurement(
        baseline, baseline_pin, criteria
    )

    validate_measurement(
        candidate, candidate_pin, criteria
    )

    p.need(
        baseline["implementation"] != candidate["implementation"],
        "Candidate implementation unchanged"
    )

    improvement = (
        baseline["elapsed_ms"] - candidate["elapsed_ms"]
    ) * 10000 // baseline["elapsed_ms"]

    accepted = (
        candidate["elapsed_ms"] <= criteria["max_elapsed_ms"]
        and candidate["peak_rss_kib"] <= criteria["max_rss_kib"]
        and candidate["peak_rss_kib"] <= baseline["peak_rss_kib"]
        and improvement >= criteria["min_improvement_bps"]
    )

    return {
        "status": (
            "CANDIDATE_MEETS_FIXED_CRITERIA"
            if accepted else
            "CANDIDATE_REJECTED"
        ),
        "improvement_bps": improvement,
        "criteria": expected_criteria,
        "candidate": candidate_pin,
        "self_modification_permitted": False,
        "automatic_deployment_permitted": False,
    }
