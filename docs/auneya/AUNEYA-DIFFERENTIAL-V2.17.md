# AUNEYA v2.17.0 - Differential Adversarial Testing

Vision 2226 - Engineering Now.

## Implemented capability

API: variants, verdict, campaign.

Deterministic positive and negative cross-runtime campaign.
Tests external trust pins, challenge expiry, weakened policies,
missing and duplicate votes, unknown fields and response
signature bit flips.

Acceptance requires matching Python and Node verdicts and
matching the independently specified expected verdict.
Runtime infrastructure errors fail the campaign rather than
being counted as successful cryptographic rejection.

This is a finite regression corpus, not exhaustive fuzzing.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v217.py -v

Source: `tools/auneya/auneya_differential_v217.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
