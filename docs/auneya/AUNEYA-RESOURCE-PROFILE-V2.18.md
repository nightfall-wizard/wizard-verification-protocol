# AUNEYA v2.18.0 - Phone-First Resource Profiling

Vision 2226 - Engineering Now.

## Implemented capability

API: profile.

Run an actual Python cryptographic verification in a separate
worker with an address-space limit and subprocess deadline.

Measure wall-clock latency and Linux/Android peak RSS in KiB.
The reported RSS is the maximum of the worker and its waited
children, not a simultaneous aggregate memory measurement.

Return actual platform and Python version with explicit
budgets. The caller must not relabel CI measurements as
physical Android measurements. Node resource profiling is
outside this profile.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v218.py -v

Source: `tools/auneya/auneya_resource_profile_v218.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
