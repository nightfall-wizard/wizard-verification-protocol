# AUNEYA v2.5 - Persistent Keeper Retention

Maintainer: nightfall-wizard.

Status: experimental non-value research.

Strategic direction: Vision 2226 - Engineering Now.

## Objective

Provide authenticated persistent keeper state on
resource-constrained devices.

WVP remains the technical evidence verification core.
AUNEYA retains authenticated checkpoint commitments.

## Trust model

The operator independently obtains and pins:

- The quorum policy commitment.
- The keeper signing identity.
- The current expected recipient floor.
- The authorized target floor.

The database and process operate within a private,
operator-controlled local storage domain.

A local database is not an independent external anchor.

## Admission contract

1. Validate the pinned v2.0 witness policy.
2. Authenticate the v2.4 signed keeper head.
3. Match the independently provided target floor.
4. Start an immediate SQLite transaction.
5. Revalidate the retained signed head and certificate.
6. Match the independently provided current floor.
7. Verify every consecutive quorum certificate.
8. Reject gaps, forks, replay and invalid signatures.
9. Atomically replace the retained head and certificate.
10. Commit before reporting successful admission.

A failed transition cannot legitimately advance the
retained keeper position.

Only the latest authenticated head and certificate
are retained. Historical auditing is a separate target.

## Storage and resource boundaries

- SQLite synchronous FULL.
- Private database and parent directory checks.
- Exclusive initialization.
- Bounded canonical JSON documents.
- Bounded certificate batches inherited from v2.3.
- No additional Python package.
- Real OpenSSL Ed25519 verification.
- No private signing keys stored in the database.
- No automatic network access.

The keeper signing process remains separate.

This milestone does not prevent an independently
compromised signing key from producing conflicting
signatures outside this retention mechanism.

## Rollback model

A restored older database is rejected when checked
against the correct newer externally retained floor.

An attacker controlling both the database and all
trusted floor records is outside the demonstrated
protection boundary.

The caller must retain the successful new floor
outside the rollback domain.

If a process stops after commit but before reporting,
the caller can verify the retained state using the
previously authorized target floor.

## Termux reproduction

    python3 tools/auneya/auneya_keeper_store_v25.py --help
    python3 -m unittest discover -s tests -p test_auneya_keeper_store_v25.py -v

The tests use real generated Ed25519 keys.

## Adversarial acceptance

The test suite exercises:

- Valid sequential advancement.
- Persistent restart verification.
- Invalid and forged signatures.
- Incorrect policy context and keeper pins.
- Replay and incorrect external floors.
- Sequence gaps and conflicting predecessors.
- Atomic rejection of invalid batches.
- Database rollback and stored-head manipulation.
- Transaction interruption through injected SQL failure.
- Concurrent state advancement.
- Resource limits and exclusive initialization.
- Command-line reproduction.
- Explicit non-production boundaries.

## Next engineering dependency

v2.6: challenge-bound authenticated keeper responses.

A subsequent challenge must bind a fresh externally
selected nonce to authenticated retained state.

v2.7: authenticated keeper quorum.

v2.8: authenticated recipient recovery.

See [Accelerated Evolution Roadmap](AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md).

## Assurance boundaries

Gate 2 remains PARTIALLY IMPLEMENTED.

Gate 3 remains PARTIALLY IMPLEMENTED.

Gate 4 remains INCOMPLETE.

Gate 5 remains NOT COMPLETED.

Gate 6 remains BLOCKED.

Independent physical-device operation, external
retention, trusted global freshness, global consensus,
independent security audit and production readiness
are not established by this milestone.

No mainnet, token issuance, monetary rewards,
transferability or economic activation is authorized.

The whitepaper remains a research draft.
