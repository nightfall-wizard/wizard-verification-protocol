# AUNEYA v2.20.0 - Machine-Readable Mission Contracts

Vision 2226 - Engineering Now.

## Implemented capability

API: validate and verify.

Strict canonical mission-contract schema binds network,
authority identity, objective commitment, nonce, validity
interval, human override requirement, resource declarations,
action targets, preconditions, postconditions and ordered
acyclic dependencies.

Reject unknown fields, invalid types, excessive budgets,
cyclic dependencies, expired contracts and mismatched external
authority identity.

Schema validity grants no authority to perform an action.
This module executes no shell commands or mission actions.
Cryptographic action authorization, revocation and enforced
execution budgets remain v2.21 and subsequent dependencies.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v220.py -v

Source: `tools/auneya/auneya_mission_contract_v220.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
