# AUNEYA v2.11.0 - Witness History Audit

Vision 2226 - Engineering Now.

## Implemented capability

API: audit and compare.

Verify ordered certificate and signed keeper-head history
between externally pinned starting and ending floors.
Reject gaps, duplicate positions, invalid signatures and
conflicting predecessor commitments.

Compare two independently authenticated retained histories
and report observed conflicts. Absence of an observed conflict
is not proof that no other history exists.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v211.py -v

Source: `tools/auneya/auneya_witness_history_v211.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
