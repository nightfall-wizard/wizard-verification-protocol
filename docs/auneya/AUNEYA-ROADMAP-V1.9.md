# AUNEYA/WVP Engineering Roadmap v1.9

Status: Post-v1.5 research development.

No mainnet or economic activation is authorized.

## GATE 1 — Authenticated Peer Evidence v1.6

Implementation status:
Local research capability implemented.

Requirements:

- Canonical framed messages.
- Ed25519 signature verification.
- Independently pinned identities.
- Bounded resource consumption.
- Research network domain separation.
- Persistent replay sequence.
- Atomic SQLite transactions.
- Real cryptographic tests.
- Adversarial failure injection.

Acceptance evidence:

- Passing local regression tests.
- Passing GitHub Actions checks.
- Reviewed source diff.
- Reproducible signed test vectors.

This gate does not prove a functioning peer-to-peer network.

## GATE 2 — Actual Peer Transport

Status:
PARTIALLY IMPLEMENTED (v1.8 authenticated loopback receipts).

Implemented:

- Bounded localhost TCP.
- Signed v1.6 envelope admission.
- Private pinned peer enrollment.
- Operator-controlled rotation and revocation.
- Strict framing.
- Request read deadlines.
- Local persistent replay protection.
- Adversarial TCP regression tests.

Additional v1.8 capability:

- Ed25519-signed responder receipts.
- Independent responder-key pinning.
- Cryptographic request/response binding.
- Fresh client nonces.
- Authenticated status verification.
- Adversarial forged-response tests.

Not implemented:

- Authenticated remote transport.
- Independent physical-device tests.
- Public peer discovery.
- Network-wide rate limiting.
- Independently trusted time.
- End-to-end packet trace certification.


Requirements:

- Explicit identity enrollment.
- Public-key rotation.
- Public-key revocation.
- Authenticated transport.
- Local socket test harness.
- Controlled second-device experiments.
- Read deadlines.
- Connection limits.
- Rate limits.
- Input budgets.
- Backpressure.
- Forged-peer rejection.
- Slow-reader tests.
- Message-flood tests.
- Reproducible packet traces.

## GATE 3 — External Replay Anchors

Status:
PARTIALLY IMPLEMENTED (v1.9 operator-signed offline replay snapshots).

v1.9 checks SQLite replay history, signs a canonical complete state digest,
verifies externally supplied checkpoints, and rejects historical rollback.

Independent checkpoint retention, remote witness storage, availability
and anti-rollback high-water marks are NOT implemented.

Requirements:

- Externally retained monotonic checkpoints.
- Independently verified state commitments.
- Crash recovery.
- Ledger migration procedures.
- Clock-fault testing.
- Storage rollback testing.
- Independent state restoration testing.

Local SQLite alone is insufficient for network-wide replay resistance.

## GATE 4 — Public Technical Reproducibility

Status:
INCOMPLETE.

Requirements:

- Machine-readable WVP acceptance evidence.
- Cross-implementation signed test vectors.
- High unsigned 64-bit integer interoperability.
- Deterministic verification outcomes.
- Stable normative schemas.
- Versioned formal protocol whitepaper.
- Independently reproducible test reports.
- Independent maintainer/operator reviews.

## GATE 5 — External Validation

Status:
NOT COMPLETED.

Requirements:

- Independent physical-device experiments.
- Independent cryptographic review.
- Privacy assessment.
- Abuse-resistance review.
- Legal assessment.
- Economic model review.
- Independent security audit.
- Governance approval.

## GATE 6 — Production Decision

Status:
BLOCKED.

Production deployment requires explicit authorization.

No automated promotion to mainnet.

No silent token issuance.

No unreviewed economic activation.

Every proposed release must distinguish:

1. Research implementation.
2. Tested technical capability.
3. Reviewed capability.
4. Published software release.
5. Independently audited production system.

Those categories are not interchangeable.


## v1.8 Security Boundary

AUNEYA v1.8 authenticates local responder
acknowledgments.

It does not prove independent physical devices,
public network security, global consensus,
external storage integrity or trusted time.

The next priority is Gate 3:
externally anchored monotonic replay state.

Reference:

AUNEYA-AUTHENTICATED-RECEIPTS-V1.8.md

## v1.9 next security checkpoint

Operator-signed offline checkpoint tooling is implemented
as a Gate 3 research sub-step.

See AUNEYA-EXTERNAL-REPLAY-ANCHORS-V1.9.md.

Independent storage and cross-device tests remain blocked
pending real external validation.

No claims of production readiness or economic activation.


## v1.10: independent offline keeper high-water (research)

Implemented:

- Separate signer-bound keeper store.
- Chained authenticated witness receipts.
- Monotonic checkpoint admission.
- External high-water receipt checking.
- Database rollback regression tests.
- Adversarial signature and replay tests.
- Interrupted receipt export recovery.

Not completed:

- Independent physical-device trials.
- Remote witness availability.
- Independent retention certification.
- Rollback immunity without an outside receipt.
- Trusted time.
- Signing-key compromise recovery.
- Public reproducibility validation.
- Independent security audit.

Gate 3 remains partially implemented.

Reference:
AUNEYA-INDEPENDENT-HIGHWATER-V1.10.md.

## v1.11: Authenticated Multi-Keeper Quorum

Status: Implemented as offline research capability.

New capabilities:

- Multiple authenticated keeper receipts.
- Explicit minimum signer quorum.
- Independently configured signer fingerprints.
- Deterministic WVP verification report.
- Signed checkpoint predecessor continuity.
- Signed keeper receipt predecessor continuity.
- Detection of supplied same-height equivocation.
- Adversarial cryptographic regression tests.
- Automated GitHub Actions checks.

Source:

tools/auneya/auneya_quorum_v111.py

Specification:

docs/auneya/AUNEYA-MULTI-KEEPER-QUORUM-V1.11.md

Tests:

tests/test_auneya_quorum_v111.py

Remaining Gate 3 work:

- Independent physical-device experiments.
- Authenticated external retention.
- Durable external high-water floors.
- Real remote outage experiments.
- Signing-key compromise recovery.
- Independent operator validation.
- Real-world equivocation detection experiments.

Gate 3 remains PARTIALLY IMPLEMENTED.

Gate 4 remains INCOMPLETE.

Gate 5 remains NOT COMPLETED.

Gate 6 remains BLOCKED.

No production or economic activation is authorized.

## v1.12 Portable quorum capsules and recipient high-water floors

Status: Experimental implementation only.

Implemented:

- Portable canonical quorum evidence.
- Strict bounded resource consumption.
- Separately configured signer pins.
- Existing v1.11 signature validation.
- Deterministic WVP classification.
- Atomic recipient high-water floors.
- Contiguous signed predecessor checks.
- Replay and same-height conflict rejection.
- Adversarial cryptographic regression tests.
- Automated GitHub Actions checks.

Not completed:

- Independent physical-device experiments.
- Independent external retention certification.
- Operator-diversity verification.
- Remote outage recovery experiments.
- Compromised-key recovery.
- Independent protocol audit.

Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No mainnet or economic activation is authorized.

## Independent project and next Gate 3 milestone

WVP/AUNEYA is independently led by nightfall-wizard, not owned, operated or governed by nightfallcoin.org or any external crypto project. See [governance](../PROJECT-INDEPENDENCE.md). The next technical priority is [real-device Gate 3 acceptance](AUNEYA-GATE3-DEVICE-ACCEPTANCE.md). No mainnet or economic activation.

## v1.13 — Recipient-signed Gate 3 acceptance

Status: Experimental research implementation.

Implemented:

- Independently pinned recipient signatures.
- Ed25519 acceptance statements.
- Portable capsule commitments.
- Signed anchor commitments.
- Recipient trust-policy commitments.
- Recipient high-water floor commitments.
- Canonical bounded evidence.
- Adversarial regression tests.
- Automated GitHub CI.
- Deterministic README integration.

Not completed:

- Independent physical-device acceptance.
- Independently certified external retention.
- Remote outage experiments.
- Signing-key recovery.
- Independent protocol replication.
- Independent security review.

Gate 3: PARTIALLY IMPLEMENTED.
Gate 4: INCOMPLETE.
Gate 5: NOT COMPLETED.
Gate 6: BLOCKED.

No public network or economic activation.

## v1.14 — Independent offline recipient-history audit

Status: Implemented as experimental, non-value offline research tooling.

- Complete v1.12 signed multi-keeper quorum is independently re-verified.
- Each v1.13 recipient ACK is independently signature/pin-verified.
- Recipient and quorum commitments are compared exactly.
- Signed predecessor, contiguous sequence, replay and duplicate rejection.
- External latest ACK SHA-256 must be supplied out of band.
- No state mutation during verification; optional exclusive private report.
- Real Ed25519 two-sequence regression tests and CI.
- Deterministic README evidence synchronization.

Gate 3: PARTIALLY IMPLEMENTED. A pin stored beside a compromised producer
is insufficient to prove independent retention. Physical second-device
acceptance, outage/rollback, recovery and independent review remain open.

Gate 4: INCOMPLETE.
Gate 5: NOT COMPLETED.
Gate 6: BLOCKED.

No public P2P, mainnet or economic activation.

See AUNEYA-GATE3-OFFLINE-AUDIT-V1.14.md.

## v1.15 — Independent Cross-Language Recipient ACK Verification

Status: Experimental non-value research.

Implemented:

- Independent Node.js Ed25519 recipient ACK verification.
- Python/Node cross-language conformance.
- Canonical lossless JSON verification.
- Large integer interoperability.
- Deterministic signed public test vectors.
- Independent recipient public-key pin checking.
- Externally supplied latest ACK head checking.
- Optional capsule commitment verification.
- Optional recipient high-water commitment verification.
- Adversarial regression tests.
- Dedicated GitHub Actions CI.

Remaining work:

- Independent full-quorum cross-language verification.
- Normative schemas.
- Real independent physical-device experiments.
- External retention validation.
- Remote outage and rollback recovery experiments.
- Independent security review.

Gate 3: PARTIALLY IMPLEMENTED.
Gate 4: INCOMPLETE.
Gate 5: NOT COMPLETED.
Gate 6: BLOCKED.

No public network activation.
No mainnet activation.
No economic activation.

Reference:
AUNEYA-GATE3-CROSS-LANGUAGE-V1.15.md.

## v1.16 — Independent full-quorum cross-language verification

Status: experimental non-value research.

A separate Node.js implementation re-validates v1.12 signed quorum
capsules and the exact v1.11 WVP report commitment, with optional
v1.15 ACK binding.

Signed predecessor continuity, full pin checking and adversarial
Python/Node regression tests are included.

Remaining engineering requirements:

- Normative cross-implementation schemas.
- Larger-capsule parser parity.
- Independent physical-device acceptance.
- External durable retention.
- Real outage and rollback evidence.
- Trusted-time design.
- Independent protocol and security review.

Gate 3: PARTIALLY IMPLEMENTED.

Gate 4: INCOMPLETE.

Gate 5: NOT COMPLETED.

Gate 6: BLOCKED.

No mainnet, public-network launch or economic activation.

Reference: AUNEYA-GATE3-FULL-QUORUM-V1.16.md.

## v1.17 research — dual-runtime quorum acceptance

Cryptographic Python/Node quorum agreement and deterministic WVP evidence.
Independent devices, external retention and audits are still missing;
no mainnet or economic activation is authorized.

## v1.18 — Offline dual-runtime evidence contract (research)

Gate 4 gains a canonical machine-readable report with an exact JSON Schema,
strong typed non-claims, SHA-256 links, deterministic re-verification and
adversarial negative tests.

This is not protocol consensus standardization.

Gate 3 remains PARTIALLY IMPLEMENTED pending real two-device acceptance,
independent retention and rollback/recovery experiments.

Gate 4 remains INCOMPLETE pending independent replication, normative wire
schemas and outside review.

Gate 5 is NOT COMPLETED.

Gate 6 remains BLOCKED.

See [v1.18 contract](AUNEYA-GATE4-DUAL-EVIDENCE-V1.18.md).

## v1.19 — Deterministic adversarial dual-runtime conformance (research)

Implemented: Python and Node.js independently reject 15 deterministically
mutated quorum capsules, including forged signed records and untrusted receipt
substitution. Each attack is individually rehashed, so cryptographic/parser
checks rather than an old external hash must reject it. A reproducible WVP
report records case hashes and two explicit rejection results. Dedicated CI and
README evidence integration verify the regression suite.

Gate 3 remains PARTIAL: separate real devices and external durable anchors
remain unproven. Gate 4 remains INCOMPLETE: normative wire schemas, independent
reproduction and independent review are outstanding. Gates 5/6 remain blocked.
No network, token, audit or economic activation occurs.

See [v1.19 conformance](AUNEYA-GATE4-ADVERSARIAL-V1.19.md).

## v1.20 candidate wire conformance

Bounded structural schema, genuine dual-runtime Ed25519 checks,
15 rehashed adversarial negatives and deterministic report.
Gate 3 partial: two independently operated devices still missing.
Gate 4 incomplete: outside replication and normative review missing.
Gates 5/6 blocked; no production/economic activation.

## v1.21 — Deterministic Differential Rejection Research

Status: experimental, non-value offline implementation.

Implemented:

- 100+ deterministic adversarial mutations.
- Real cryptographically signed baseline evidence.
- Python and Node.js verification agreement.
- Fail-closed rejection requirements.
- Independent expected SHA-256 commitment input.
- Deterministic machine-readable results.
- Runtime resource budgets.
- CI integration.
- Generated README traceability.
- Regression tests.

Gate 3 remains partially implemented.

Gate 4 remains incomplete.

Gate 5 remains incomplete.

Gate 6 remains blocked.

Next external engineering milestone:

Real second-device acceptance, independent high-water
retention, rollback/recovery experiments, signed recipient
ACK preservation and independently reviewed test evidence.

No production network or economic activation.

See AUNEYA-GATE4-DIFFERENTIAL-V1.21.md.

## v1.22 — Gate 3 offline field-trial verifier (research)

Implemented: bounded, read-only composite verification of existing v1.12
signed quorum, v1.13 recipient ACK, Python/Node verification and actual
recipient high-water floor against independently supplied SHA-256 digests.
Includes genuine signed adversarial fixtures, CI, and generated README.

This does **not** establish physically independent devices, independently
controlled trust/retention, real outage or rollback/recovery trials, or
outside review. Two actual separately operated devices remain necessary.
Gate 3 PARTIALLY IMPLEMENTED; Gate 4 INCOMPLETE; Gate 5 NOT COMPLETED;
Gate 6 BLOCKED. No mainnet or economic activation.

See AUNEYA-GATE3-FIELDTRIAL-V1.22.md.

## v1.23 — Offline Evidence Transparency (research)

Verified v1.22 recipient ACK + quorum reports can now be committed to a
bounded append-only SHA-256 Merkle journal. Inclusion membership is checked
independently in Python/Node; two fully retained snapshot histories can be
compared for truncation, equivocation and prefix rewrites against independently
pinned roots. All append operations require real v1.22 cryptographic checks.

This does not show independent external retention, physical-device diversity,
actual multi-device rollback/outage recovery or an independent security audit.

Gate 3 PARTIALLY IMPLEMENTED. Gate 4 INCOMPLETE. Gate 5 NOT COMPLETED.
Gate 6 BLOCKED. No mainnet or economic activation.

See AUNEYA-TRANSPARENCY-V1.23.md.

## v1.24 — Compact Merkle prefix consistency (research)

AUNEYA now emits RFC 9162-style bounded consistency proofs from the validated
v1.23 journal and verifies them independently in Python and Node.js against
externally retained old/new sizes and SHA-256 roots. Cross-runtime adversarial
vectors reject forks, altered proofs, changed pins, and same-height conflicts.
This closes the compact proof-format gap, NOT the external-retention gate.
Gate 3 PARTIALLY IMPLEMENTED, Gate 4 INCOMPLETE, Gate 5 NOT COMPLETED,
Gate 6 BLOCKED. Next: actual two-device independent retention, real outage,
rollback and recovery trials, external audit and approved normative standard.
No mainnet or economic activation. See AUNEYA-CONSISTENCY-V1.24.md.

## v1.23/v1.24 input hardening

The Merkle readers enforce descriptor-based bounded input and consistent
v1.24 proof limits. Existing Gate 3–6 acceptance boundaries are unchanged.

## WVP v0.6.0 source identity

Commit-bound source verification strengthens Gate 4
public reproducibility preparation and supports Gate 3
controlled device-trial source identity.

See [source verification specification](../release/WVP-V060-SOURCE-VERIFICATION.md).

GATE 3 remains PARTIALLY IMPLEMENTED.
GATE 4 remains INCOMPLETE.
GATE 5 remains not completed.
GATE 6 remains BLOCKED.

Independent physical-device trials and independent
review remain outstanding.

## v1.25 — Authenticated rollback and recovery research

A bounded local conformance runner independently
rechecks consecutive v1.22 signed artifact sets,
verifies signed predecessor continuity, rejects stale
replay, simulates local storage rollback, detects it
against an external commitment and reconstructs the
pinned recipient floor using authenticated evidence.

Original artifacts remain unchanged.

Real independent-device retention, remote outage
recovery and independent operator review remain open.

Gate 3: PARTIALLY IMPLEMENTED.
Gate 4: INCOMPLETE.
Gate 5: NOT COMPLETED.
Gate 6: BLOCKED.

See [v1.25 recovery research](AUNEYA-RECOVERY-V1.25.md).

No network or economic activation.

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

## AUNEYA 2.x - Proof network research architecture

The 2.x research track introduces a unified
checkpoint certificate profile.

- [v2.0 portable proof certificates](AUNEYA-PROOF-CERTIFICATES-V2.0.md)
- [v2.1 persistent witness state](AUNEYA-WITNESS-STATE-V2.1.md)
- [v2.2 fork accountability and WVP bridge](AUNEYA-FORK-ACCOUNTABILITY-V2.2.md)

Next research acceptance priorities:

1. Integrate the authenticated v1.29 transport.
2. Run independent physical-device experiments.
3. Demonstrate externally retained witness state.
4. Implement safe catch-up and membership transitions.
5. Produce independent cross-runtime v2 test vectors.
6. Obtain independent security and privacy review.

Historical v1.x evidence remains unchanged.

The new profile does not establish consensus
liveness, Sybil resistance or public networking.

Existing research gates and production blockers
remain unchanged.


## v2.3 - Persistent Quorum Catch-up

Experimental recipient recovery admission provides
bounded atomic certificate batches, external floor
binding, contiguous predecessor validation and
adversarial rollback regression tests.

Remaining: actual independent physical-device trials,
authenticated external retention, witness signing-state
migration, remote receipts and independent review.

Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

See AUNEYA-QUORUM-CATCHUP-V2.3.md.
No economic activation.

<!-- ACCELERATED-EVOLUTION:START -->
## Strategic direction: Accelerated Evolution

The canonical long-term development direction is:

[Accelerated Evolution Roadmap - Vision 2226, Engineering Now](AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md).

The long-horizon scenario analysis identifies enduring
verification requirements.

It does not schedule development in future calendar years.

Engineering begins as soon as dependencies permit.

Independent workstreams may proceed in parallel.

The proposed research sequence is:

- v2.4-v2.19: authenticated witness infrastructure.
- v2.20-v2.35: verifiable autonomous action.
- v3.0-v4.0: autonomous execution and coordination.
- v5.0-v6.0: universal evidence and physical verification.
- v7.0-v8.0: infrastructure and cross-domain verification.
- v9.0-v10.0: resilient universal verification architecture.

These targets are not implementation claims.

Existing Gates 1-6 remain binding.

Additional autonomy Gates 7-12 require their own evidence.

No gate is closed by this strategic extension.

Independent device evidence, independent reproduction
and external security review remain mandatory.

No production or economic activation.
<!-- ACCELERATED-EVOLUTION:END -->

## AUNEYA v2.4 - Signed Keeper Heads

Experimental non-value research.

The signed keeper head implementation authenticates
a keeper statement bound to a verified v2.0 quorum
certificate and the corresponding v2.3 recipient floor.

The verifier requires independently obtained policy,
keeper identity and floor commitments.

The implementation does not prove persistence,
external retention, physical-device independence,
global freshness or independent audit.

Persistent keeper retention and challenge-bound
responses remain subsequent engineering targets.

Reference: AUNEYA-SIGNED-KEEPER-HEADS-V2.4.md.

All production and economic restrictions remain.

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

### v2.10 engineering capability

[Policy Transition Authorization](AUNEYA-POLICY-TRANSITION-V2.10.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.11 engineering capability

[Witness History Audit](AUNEYA-WITNESS-HISTORY-V2.11.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.12 engineering capability

[Bounded Wire Framing](AUNEYA-WIRE-FRAMING-V2.12.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.13 engineering capability

[Authenticated TLS Transport](AUNEYA-AUTHENTICATED-TLS-V2.13.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.14 engineering capability

[Persistent Offline Outbox](AUNEYA-OFFLINE-OUTBOX-V2.14.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.15 engineering capability

[Field-Trial Artifact Commitments](AUNEYA-ARTIFACT-COMMITMENTS-V2.15.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.16 engineering capability

[Independent Runtime Verification](AUNEYA-RUNTIME-V2.16.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.17 engineering capability

[Differential Adversarial Testing](AUNEYA-DIFFERENTIAL-V2.17.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.18 engineering capability

[Phone-First Resource Profiling](AUNEYA-RESOURCE-PROFILE-V2.18.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.19 engineering capability

[Integrated Retention Conformance](AUNEYA-RETENTION-CONFORMANCE-V2.19.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.20 engineering capability

[Machine-Readable Mission Contracts](AUNEYA-MISSION-CONTRACT-V2.20.md). See the versioned specification, implementation and conformance tests for the exact capability and remaining acceptance boundaries.

### v2.21 engineering capability

[Cryptographic Action Authorization](AUNEYA-ACTION-AUTH-V2.21.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.22 engineering capability

[Bounded Autonomous Planning](AUNEYA-BOUNDED-PLAN-V2.22.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.23 engineering capability

[Persistent Task Execution](AUNEYA-TASK-STORE-V2.23.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.24 engineering capability

[Isolated Action Execution](AUNEYA-ISOLATED-ACTION-V2.24.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.25 engineering capability

[Before-and-After Evidence](AUNEYA-STATE-EVIDENCE-V2.25.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.26 engineering capability

[Signed Action Receipts](AUNEYA-SIGNED-RECEIPT-V2.26.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.27 engineering capability

[Independent Outcome Verification](AUNEYA-OUTCOME-VERIFY-V2.27.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.28 engineering capability

[Automated Failure Classification](AUNEYA-FAILURE-CLASSIFY-V2.28.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.29 engineering capability

[Controlled Recovery](AUNEYA-CONTROLLED-RECOVERY-V2.29.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.30 engineering capability

[Retry and Reconciliation](AUNEYA-RETRY-RECONCILE-V2.30.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.31 engineering capability

[Verifiable Agent Coordination](AUNEYA-AGENT-COORDINATION-V2.31.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.32 engineering capability

[Enforceable Resource Budgets](AUNEYA-RESOURCE-BUDGET-V2.32.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.33 engineering capability

[Evidence-Based Adaptation](AUNEYA-EVIDENCE-ADAPTATION-V2.33.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.

### v2.34 engineering capability

[Adversarial Autonomy Conformance](AUNEYA-AUTONOMY-CONFORMANCE-V2.34.md). Controlled local research implementation. See the versioned specification and tests for the exact acceptance boundaries.
