# AUNEYA v2.10.0 - Policy Transition Authorization

Vision 2226 - Engineering Now.

## Implemented capability

The existing certificate policy and the independently pinned
candidate policy must each authorize the same transition.

API: statement, sign, assemble, verify.

The signed payload includes a transition-specific format and
an explicit old/new role inside the existing authenticated
Ed25519 payload domain. Epoch, network, policy commitments,
checkpoint and previous transition identity are bound.

The verifier requires a separately supplied expected statement.
It does not activate the new policy in a live witness store.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v210.py -v

Source: `tools/auneya/auneya_policy_transition_v210.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
