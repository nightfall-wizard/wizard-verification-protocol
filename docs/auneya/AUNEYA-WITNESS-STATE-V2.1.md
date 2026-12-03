# AUNEYA v2.1 - Persistent Witness State Machine

Status: experimental non-value research.

The witness database binds a fixed signing
identity to a fixed trusted v2 policy.

Initialization is exclusive and never silently
overwrites an existing database.

Each sequence admits one signed statement.

SQLite BEGIN IMMEDIATE serializes concurrent
writers. FULL synchronous mode is requested.

The signature is durably committed through
SQLite before it is returned to the caller.

Every mutation requires the expected current
witness state commitment.

Repeated requests for the latest committed
statement return its existing verified signature.

Advancement requires a valid quorum certificate
for the previous checkpoint and the same locally
signed predecessor.

Conflicting votes, sequence gaps, stale state
commitments and unauthorized keys are rejected.

## Threat boundaries

The database and its external state commitment
must be retained in separate rollback domains.

A compromised private key, modified implementation,
or restored database together with an old state
commitment can defeat local sign-once protection.

The status command does not create an independent
external anchor merely by reading the database.

A witness that missed a previous checkpoint
cannot automatically catch up in this profile.

This is not a view-change or Byzantine consensus
protocol. Quorum progress is not guaranteed.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_state_v21.py -v

## Interfaces

    python3 tools/auneya/auneya_state_v21.py --help

No production readiness or economic activation.
