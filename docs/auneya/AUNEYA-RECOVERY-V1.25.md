# AUNEYA/WVP v1.25 — Authenticated Rollback and Recovery

Status: experimental non-value protocol research.

## Purpose

Reproduce the behavior of authenticated recipient
high-water state during stale replay, simulated
storage rollback and recovery.

## Verification prerequisites

- Two authentic consecutive v1.12 quorum capsules.
- Corresponding v1.13 recipient-signed ACKs.
- Both matching recipient floor snapshots.
- Independently pinned trust policy.
- Independently pinned recipient Ed25519 public key.
- Separately obtained SHA-256 commitments.

The caller is responsible for external pin provenance.
A pin obtained from the same compromised storage
domain does not establish independent retention.

## Verification contract

1. Bounded input reads with SHA-256 commitments.
2. Independent Python and Node.js verification of
   both quorum capsules and recipient ACKs via v1.22.
3. Identical chain and recipient trust identity.
4. Contiguous signed sequence advancement.
5. Exact binding to the preceding signed anchor.
6. Rejection of stale evidence against intact state.
7. Idempotent verification of the latest capsule.
8. Simulated restoration of an older floor.
9. Detection against the externally supplied floor pin.
10. Recovery through authentic successor admission.
11. Exact recovery of the pinned new floor bytes.
12. Rejection of stale evidence after recovery.
13. Verification that original inputs remain unchanged.

All simulated state changes occur in an isolated
private temporary directory.

The report explicitly records that rolled-back
unprotected local state can accept the older head.
This limitation must not be hidden.

## Usage

    python3 tools/auneya/auneya_recovery_v125.py --help

Supply independently retained commitments through
the command-line arguments. The verifier never
generates its own trust pins as evidence of independence.

Optional report creation is exclusive and private.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_recovery_v125.py -v

The regression suite generates authentic Ed25519
signatures and locally simulates storage rollback.

## Threat boundaries

The caller must use a trusted implementation and
protected trust-policy storage. Host compromise,
adversarial concurrent mutation of the trusted
environment and operating-system compromise are
outside this research verification profile.

This implementation does not prove:

- Physical-device independence.
- Independently retained remote anchors.
- Real-world outage recovery.
- Distributed rollback immunity.
- Trusted time or global freshness.
- Independent security audit.
- Production readiness.

Gate 3 remains partially implemented.
Gate 4 remains incomplete.
Gate 5 remains not completed.
Gate 6 remains blocked.

No public network, token, mainnet, value or
economic activation is authorized.
