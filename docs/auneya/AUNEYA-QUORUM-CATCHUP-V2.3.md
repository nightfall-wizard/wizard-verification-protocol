# AUNEYA v2.3 - Persistent Quorum Catch-up

Status: experimental non-value research.

## Purpose

Recipients that have been offline must be able to
advance their trusted checkpoint position without
accepting missing links, forged certificates, replayed
evidence or an independently detectable state rollback.

The implementation reuses the AUNEYA v2.0 Ed25519
quorum certificate verifier without modifying its
signature format or quorum policy.

WVP remains the technical evidence-verification core.

## Admission contract

1. Configure an independently obtained policy pin.
2. Maintain a private recipient SQLite database.
3. Obtain the expected current recipient floor from
   separately controlled trusted storage.
4. Obtain an independently trusted target floor.
5. Supply an ordered batch of quorum certificates.
6. Verify all signatures and quorum requirements.
7. Require contiguous checkpoint sequence numbers.
8. Require exact predecessor checkpoint linkage.
9. Require the exact external target commitment.
10. Commit the new position atomically.

No partial batch may advance the stored position.

The floor is a domain-separated SHA-256 commitment
to the policy, sequence and checkpoint identifier.

## Security invariants

- A recipient is bound to one pinned policy.
- Sequence numbers advance contiguously.
- Every admitted certificate satisfies the existing
  AUNEYA v2.0 cryptographic quorum policy.
- The complete batch must reach its pinned target.
- Concurrent stale updates are rejected.
- Database initialization never overwrites existing state.
- Inputs must be canonical, bounded regular files.
- Symbolic links and special files are rejected.
- Private database directories and files are required.
- Reports explicitly preserve non-claims.

## Phone-first resource limits

Maximum batch: eight certificates.

Maximum individual document: the existing v2.0
document limit of 262144 bytes.

Signature verification uses the existing OpenSSL
Ed25519 implementation.

No additional third-party Python package is required.

## CLI

Run the following command for the complete interface:

    python3 tools/auneya/auneya_catchup_v23.py --help

Commands:

- init: initialize a new private recipient database.
- status: inspect the local, untrusted current position.
- floor: calculate a commitment to a known position.
- admit: verify and atomically admit a certificate batch.

The floor command does not authenticate the source of
its inputs. Operators must obtain trusted positions
through a separately controlled process.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_catchup_v23.py -v

The regression suite uses actual Ed25519 signatures.

Tests cover recovery, replay, fork conflicts, sequence
gaps, invalid quorum, signature tampering, database
rollback, concurrent admission, transaction failure,
input bounds and filesystem restrictions.

## Physical-device field trial

Run the producer and recipient on separate physical
devices under separately controlled storage.

Retain the recipient floor outside the rollback domain
of the recipient database.

Record the exact source commit, certificate commitments,
old and new floors, expected and observed verdicts.

Attempt replay, database restoration, interrupted
admission and conflicting certificates.

Retain sanitized evidence for independent review.

## Limitations

This component is a recipient checkpoint admission
mechanism, not witness signing-state migration.

It does not replace v2.1 witness signing safeguards.

It does not independently verify the factual truth of
an evidence digest or re-execute WVP source verification.

It does not authenticate the origin of external floor
pins or provide their remote storage automatically.

Local rollback detection depends on independently
retained correct external state commitments.

The database stores the current position, not a complete
independently auditable certificate history.

The local process and its private directory are assumed
trusted. A hostile process with the same OS identity
is outside this component's guarantees.

No authenticated v2.3 remote receipt, membership
rotation, cross-runtime implementation, public consensus,
Sybil resistance or trusted time is claimed.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No physical-device independence, external retention,
independent security audit or production readiness
is established by local regression tests.

No token issuance, mainnet, monetary rewards,
value transfer or economic activation is authorized.
