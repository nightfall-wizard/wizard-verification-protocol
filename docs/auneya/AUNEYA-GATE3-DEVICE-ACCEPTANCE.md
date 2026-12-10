# Gate 3: real-device acceptance contract

**OPEN: not yet independently demonstrated.**

1. Operate producer and recipient on two truly separate physical devices, with recipient-controlled trust pins and storage.
2. Transfer an authenticated v1.12 capsule from the v1.11 quorum and independently verify it against the recipient high-water floor.
3. Attack stale replay, forged signatures, bad pins, insufficient quorum, same-height conflicts and producer rollback; keep recipient state intact.
4. Record actual commit IDs, hashes, device separation, expected and observed verdicts, and sanitized logs for independent review.

Local Termux tests and multiple signing keys cannot prove independent physical storage. Gate 3 remains partial; Gates 4/5 open; Gate 6 blocked. No economic activation.

[Independent governance](../PROJECT-INDEPENDENCE.md).

## v1.15 Cross-Language Verification Requirement

A real Gate 3 acceptance experiment must use
genuinely separate physical devices and independently
controlled recipient trust and storage.

The recipient must verify the complete v1.12 quorum
and maintain its durable high-water floor.

The v1.15 Node.js verifier provides an additional,
independently implemented v1.13 ACK signature check.

The externally supplied expected ACK SHA-256 must
be retained outside the producer rollback domain.

Record actual device separation, immutable source
commit IDs, transferred artifacts, observed verdicts
and sanitized logs.

Simulated devices and test signing keys cannot
establish independent physical-device acceptance.

Independent review remains required.

## v1.25 local recovery conformance

The authenticated recovery runner provides
reproducible local rollback and recovery test evidence
for two consecutive signed recipient artifact sets.

See [v1.25 recovery research](AUNEYA-RECOVERY-V1.25.md).

A successful local rehearsal is not a real physical
second-device experiment and does not complete Gate 3.

## Integrated research progression v1.26-v1.30

The five research steps form a cumulative architecture:

- [v1.26 signed recovery](AUNEYA-ANCHOR-EVIDENCE-V1.26.md)
- [v1.27 persistent admission](AUNEYA-PERSISTENT-STORE-V1.27.md)
- [v1.28 portable field evidence](AUNEYA-PORTABLE-FIELD-V1.28.md)
- [v1.29 controlled mutual TLS](AUNEYA-REMOTE-TRANSPORT-V1.29.md)
- [v1.30 multi-witness quorum](AUNEYA-WITNESS-QUORUM-V1.30.md)

## Remaining path to production-quality research

These are future engineering targets, not implemented
milestones or authorized production releases.

### Stage A: operational independence

- Real separately controlled physical-device trials.
- Externally retained state commitments.
- Actual producer and recipient rollback experiments.
- Interrupted transfer and remote outage experiments.
- Independent reproduction of results.

### Stage B: lifecycle and resilient networking

- Authenticated signer rotation and revocation.
- Compromised-key recovery and trust migration.
- Version negotiation and backwards compatibility.
- Bounded queues, backpressure and connection budgets.
- Peer availability, fault injection and soak testing.
- Independently reviewable network traces.

### Stage C: normative protocol conformance

- Stable normative wire and evidence schemas.
- Independent implementation of new verification paths.
- Portable deterministic positive and negative vectors.
- Machine-readable public conformance reports.
- Reproducible build and software provenance evidence.
- Formal safety and threat-model documentation.

### Stage D: phone-first scalability

- Android resource and battery measurements.
- Offline-first evidence scheduling.
- Privacy-preserving witness participation.
- Adversarial load and abuse-resistance research.
- Independent identity and Sybil-resistance analysis.
- Explicit distributed safety and liveness assumptions.

### Stage E: external validation

- Independent cryptographic and security assessment.
- Independent physical-device and operator evidence.
- Privacy, abuse, legal and economic assessments.
- Governance review and transparent remediation.

### Stage F: production decision

Production requires explicit approval after all
mandatory evidence and review requirements are met.

The phone-first witness network remains the long-term
vision. No automatic economic or network activation.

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


## v2.3 recipient catch-up field-trial extension

A recipient can verify and atomically admit multiple
contiguous v2.0 quorum certificates against external
old and target floor commitments.

The real-device experiment must independently retain
the old and latest accepted floors, restore an older
recipient database and demonstrate rejection relative
to the correctly retained external floor.

Local tests do not establish device independence.

See AUNEYA-QUORUM-CATCHUP-V2.3.md.

Gate 3 remains PARTIALLY IMPLEMENTED.
No mainnet or economic activation.

<!-- ACCELERATED-EVOLUTION:START -->
## Accelerated Evolution dependency

The [Accelerated Evolution Roadmap](AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md)
requires genuine independent witness retention.

Development speed does not replace independent physical-device
acceptance evidence.

Local simulations, test keys and multiple local databases
cannot establish physical or operator independence.

Existing Gate 3 acceptance requirements remain binding.

No independent device acceptance or economic activation
is established by this strategic extension.
<!-- ACCELERATED-EVOLUTION:END -->

## AUNEYA v2.5 - Persistent Keeper Retention

Experimental non-value research.

Authenticated local keeper retention combines
v2.0 quorum certificates, v2.3 bounded sequential
admission and v2.4 signed keeper heads.

The implementation verifies externally supplied
current and target floors and advances the retained
state using an atomic SQLite transaction.

External retention and independent physical-device
acceptance remain unproven.

See [v2.5 specification](AUNEYA-PERSISTENT-KEEPER-RETENTION-V2.5.md).

Next dependency: v2.6 challenge-bound responses.

## AUNEYA v2.6 - Authenticated Keeper Challenge Protocol

Capability 2.6.0 introduces fresh verifier-generated challenges,
Ed25519 challenge responses over retained v2.5 evidence,
externally pinned trust context, bounded validity and atomic
single-use challenge admission.

See [v2.6 specification](AUNEYA-KEEPER-CHALLENGE-V2.6.md).

The next engineering dependency is v2.7 authenticated keeper
quorum. Independent physical-device trials and external
retention remain mandatory. Existing gates are unchanged.
No public network or economic activation is authorized.


## AUNEYA v2.7 - Authenticated Keeper Quorum

The v2.7 capability extends authenticated persistent
keeper responses with independently pinned quorum policies,
distinct keeper identity verification and group-bound
challenge derivation.

A quorum is accepted only when every supplied response
is valid and the required distinct threshold is satisfied.

Successful admission consumes the persisted group challenge
atomically. Incomplete or invalid groups cannot consume it.

See [v2.7 protocol specification](AUNEYA-KEEPER-QUORUM-V2.7.md).

The next architectural dependency is authenticated
recipient recovery (v2.8).

Independent physical-device acceptance, production and
economic activation gates remain unchanged.

## AUNEYA v2.8 - Authenticated Recipient Recovery

The recipient recovery capability binds an
externally authorized target floor to fresh
keeper quorum evidence and verifies a contiguous
certificate batch before atomic admission.

Real separately controlled devices and external
floor retention remain required for Gate 3.

See [v2.8 specification](AUNEYA-RECIPIENT-RECOVERY-V2.8.md).


## AUNEYA v2.9 - Portable Recovery Bundles

The v2.9 implementation transports authenticated
recovery evidence in a bounded canonical document.

Independent policy and quorum pins, previous and
target floors remain mandatory. Offline verification
does not modify persistent state. Admission reuses
the v2.8 atomic recovery transaction and checks the
transported challenge against the stored challenge.

See [v2.9 specification](AUNEYA-PORTABLE-RECOVERY-V2.9.md).

Independent physical-device validation, external
retention, independent audit and production and
economic activation gates remain outstanding.

Next architectural dependency: v2.10 policy
transition authorization.
