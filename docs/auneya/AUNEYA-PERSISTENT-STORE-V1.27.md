# AUNEYA v1.27 - Transactional challenge consumption and high-water admission

Status: research implementation.
## Persistent admission

SQLite transactions atomically consume challenges and
advance authenticated recipient high-water state.

Challenges are generated using the operating system
cryptographic random generator and bound to expected
trust and evidence commitments.

Unknown, consumed and wrong-scope challenges are rejected.

Subsequent accepted evidence must extend the exact
previous authenticated sequence, anchor and floor.

The first admission relies on independently expected
input commitments. It does not certify genesis.

Storage is bounded. Capacity exhaustion fails closed.
Consumed challenges are not silently evicted.

A deterministic logical store commitment supports
independent out-of-band state retention.

## Operator interface

    python3 tools/auneya/auneya_store_v127.py init --help
    python3 tools/auneya/auneya_store_v127.py snapshot --help
    python3 tools/auneya/auneya_store_v127.py challenge --help
    python3 tools/auneya/auneya_store_v127.py admit --help

Use --expected-state with a commitment retained
outside the local rollback domain.

Retain each successful returned state commitment
independently before relying on subsequent admission.

Local SQLite cannot prevent restoration of the entire
database together with its locally stored commitment.

Trust rotation, database migration, external retention
availability and compromised-key recovery remain open.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_store_v127.py -v

Source: `tools/auneya/auneya_store_v127.py`.

## Assurance boundaries

Experimental non-value research only.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No physical-device independence, external retention,
independent audit, public network or production readiness
is asserted.

No token issuance, mainnet, value transfer, rewards,
economic activation or legal clearance is authorized.
