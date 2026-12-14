# AUNEYA: Provable Web Witness Protocol

## Whitepaper v0.1 — Technical Research Draft

**Status:** Research draft.

**Core:** Wizard Verification Protocol (WVP).

**Maintainer:** nightfall-wizard.

**Network:** Not launched.

**Economic activation:** Disabled.

**Independent audit:** Not completed.

This is not an approved final protocol specification or a public launch whitepaper.

## 1. Mission

Public digital claims should be checked using reproducible, bounded and cryptographically bound evidence rather than popularity or reputation.

WVP classifies what technical evidence establishes.

AUNEYA researches how multiple independent phones might witness and exchange evidence about lawful public digital claims.

The system does not claim to establish absolute truth.

## 2. Threat model

The design assumes potentially malicious participants.

Relevant adversarial conditions include:

- Forged peer messages.
- Manipulated observations.
- Replayed evidence.
- Local clock rollback.
- Storage rollback.
- Malicious peer identities.
- Sybil identities.
- Hostile message framing.
- Oversized inputs.
- Forged release metadata.
- Unavailable communication networks.
- Cross-implementation inconsistencies.
- Unexpected process termination.
- Interrupted database transactions.

Publicly accessible information must not automatically be treated as trustworthy.

Private or unlawfully accessed data is excluded.

## 3. Existing technical capabilities

### WVP

Release-reality verification.

Evidence classification.

Source/release distinction.

Negative test vectors.

Reproducibility and provenance boundaries.

### AUNEYA

v0.5:
Signed challenges.

v0.6:
Registry checkpoint binding.

v0.7:
Pinned observations.

v0.8:
Multi-witness evidence.

v0.9:
Canonical evidence archives.

v1.0:
Atomic local evidence archiving.

v1.1:
Federation research.

v1.2:
Portable evidence verification.

v1.3:
Independent Ed25519 verification.

v1.4:
Lossless cross-language interoperability.

v1.5:
Local temporal evidence admission.

v1.6:
Authenticated offline peer-envelope verification and sequential replay state.

Every capability remains subject to its documented limitations.

## 4. Evidence protocol

The conceptual processing pipeline is:

Lawful public claim

→ explicit verification challenge

→ independently pinned checkpoint

→ signed observations

→ signed receipts

→ canonical evidence capsule

→ multi-witness evidence bundle

→ independent cryptographic verification

→ local temporal admission

→ optional authenticated peer evidence envelope.

Evidence hashes must originate from independently trusted sources when independence is claimed.

Copying evidence and a corresponding digest from the same potentially compromised device does not create independent trust.

## 5. Identity model

An authenticated research peer must provide:

- Explicit sender identifier.
- Research chain identity.
- Independently pinned public key.
- Current epoch.
- Contiguous counter.
- Issuance timestamp.
- Expiration timestamp.
- Checkpoint hash.
- Challenge hash.
- Manifest hash.
- Valid Ed25519 signature.

The signed payload uses canonical ASCII JSON and protocol-specific domain separation.

A cryptographic public key does not establish physical device uniqueness or human identity.

## 6. Transport preparation

The initial peer envelope format uses:

- Four-byte network-order message length.
- Bounded canonical JSON payload.
- Ed25519 authentication.
- Explicit expected network identity.
- External SHA-256 anchors.
- Persistent local replay protection.

This implementation defines an offline verification boundary.

It does not constitute a functioning peer-to-peer network.

Actual network transport requires separate development and adversarial testing.

## 7. Replay security

For each sender and research chain, the receiver maintains:

- Last accepted epoch.
- Last accepted counter.
- Last accepted local clock value.
- Previously accepted challenge identifiers.
- Previously accepted manifest identifiers.

Updates are performed atomically.

Repeated challenges or manifests are rejected.

Out-of-order counters are rejected.

Local clock rollback is rejected relative to persisted receiver state.

Local persistence does not prevent an attacker controlling storage from restoring an older database.

Externally anchored state remains a future requirement.

## 8. Reproducibility

A technically credible implementation requires adversarial regression tests covering:

- Forged signatures.
- Modified signed payloads.
- Incorrect public-key pins.
- Incorrect research network identity.
- Invalid challenge anchors.
- Truncated message frames.
- Trailing bytes.
- Duplicate JSON fields.
- Oversized messages.
- Expired messages.
- Replayed counters.
- Reused evidence identifiers.
- Invalid epoch transitions.
- Local clock rollback.
- Atomic database failure recovery.

Successful local tests do not establish production security.

## 9. Consensus and decentralization

The current implementation does not establish:

- Final network consensus.
- Leader selection.
- Permissionless membership security.
- Privacy-preserving witness independence.
- Censorship resistance.
- Network-wide replay protection.
- Distributed recovery.
- Finality.
- Production interoperability.
- Independent validator agreement.

Multiple signatures alone do not establish decentralization.

## 10. Proposed economic architecture

The existing AUNEYA Charter documents these research parameters:

Maximum supply:
108,000,000 AUNEYA.

Smallest unit:
neya.

One AUNEYA:
1,000,000,000 neya.

Proposed genesis supply:
0.

Premine:
No.

ICO:
No.

Staking:
No.

Halving:
No.

Emission, reservoir depletion, maintenance rewards, fees and burns remain research concepts.

They require a complete specification, independent economic validation and legal assessment before any consideration of transferable economic activity.

No token is created by this document.

No value, return, reward, allocation or listing is promised.

## 11. Privacy requirements

Only public or lawfully accessible digital information belongs within the proposed verification scope.

Excluded activities include:

- Private-account monitoring.
- Private-message collection.
- Surveillance of private individuals.
- Access-control bypass.
- Credential theft.
- Unauthorized collection.
- Hacked data processing.
- Unlawful scraping.

Future network development must undergo independent privacy and abuse-resistance review.

## 12. Graduation requirements

Before production consideration:

1. Independent threat-model review.
2. Authenticated bounded peer transport.
3. Externally anchored replay state.
4. Trusted-time strategy.
5. Key rotation and revocation.
6. Privacy and abuse-resistance analysis.
7. Independent physical-device experiments.
8. Reproducible network traces.
9. Cross-language conformance testing.
10. Formal network consensus specification.
11. Economic model formalization.
12. Independent security audit.
13. Independent legal assessment.
14. Public governance review.
15. Explicit release authorization.

No one-command script satisfies all independent requirements.

## 13. Normative research references

AUNEYA-PROTOCOL-CHARTER.md

AUNEYA-PROVABLE-WEB-SCOPE.md

AUNEYA-ADVERSARIAL-INVARIANT-MATRIX-V0.1.md

AUNEYA-CHAIN-IDENTITY-GENESIS-BOUNDARY-V0.1.md

AUNEYA-TEMPORAL-ADMISSION-V1.5.md

AUNEYA-PEER-EVIDENCE-GATE-V1.6.md

This document remains a draft until reviewed and formally approved.


## 14. v1.7 local transport research update (non-normative)

AUNEYA v1.7 adds a bounded localhost-only TCP
test transport around unmodified v1.6 signed
envelope verification and durable local
replay protection.

Operator-pinned peer enrollment, rotation
and revocation are local administrative actions.

Only the inbound peer statement is
Ed25519-authenticated.

The response acknowledgment is not authenticated.

This is a Gate 2 sub-step, not a functional
public decentralized network.

Remaining Gate 2, 3, 4, 5 and 6 requirements
are not waived.

References:

AUNEYA-TRANSPORT-V1.7.md

AUNEYA-ROADMAP-V1.7.md


## 15. Authenticated Receipts v1.8

Status: Local non-value research implementation.

AUNEYA v1.8 adds independently pinned
Ed25519 responder authentication to the
existing v1.7 bounded local transport.

A fresh sender-generated nonce binds the
response to an individual transport request.

The signed receipt also commits to the
complete v1.6 request-frame SHA-256.

The client rejects forged, replayed,
modified and incorrectly pinned responses.

The underlying v1.6 atomic local replay
ledger remains unchanged.

A committed local request may survive
loss of its signed response.

Therefore a transport failure does not
prove that the request was rolled back.

This capability does not establish
public P2P networking, trusted global
time, distributed consensus, independently
anchored storage or independent audit.

Economic activation remains prohibited
without a separate authorized process.

Research reference:

AUNEYA-AUTHENTICATED-RECEIPTS-V1.8.md

## 16. Signed Replay Checkpoints v1.9

Research implementation only.

Version 1.9 adds a canonical Ed25519-signed snapshot
of the v1.6 replay ledger.

Consecutive snapshots are cryptographically linked.

An external verifier can detect database rollback if
it independently obtains the correct latest signed
snapshot and independently trusted signer pin.

Local checkpoint generation does not establish
independent external retention.

No public peer-network integration, storage rollback
immunity, consensus, trusted time, token activation
or independent audit is claimed.

Reference:

AUNEYA-EXTERNAL-REPLAY-ANCHORS-V1.9.md

## 17. Authenticated Multi-Keeper Evidence v1.11

Status: Non-normative research implementation.

AUNEYA v1.11 introduces deterministic verification
of multiple v1.10 keeper receipts bound to one
Ed25519-signed v1.9 replay checkpoint.

The verifier enforces an explicitly configured
minimum quorum of distinct cryptographic signers.

Trust anchors are configured separately from
untrusted evidence bundles.

The system rejects forged signatures, duplicated
signer identities, conflicting supplied evidence,
invalid predecessor relationships and insufficient
signed quorums.

Its deterministic WVP report distinguishes
authenticated signatures from claims that have
not been independently established.

Multiple signing keys are not proof of
independent physical devices or human operators.

The implementation does not establish:

- Public decentralized networking.
- Independent storage availability.
- Trusted global latest checkpoints.
- Global anti-rollback guarantees.
- Sybil resistance.
- Distributed consensus.
- Independent security auditing.
- Legal authorization.
- Mainnet readiness.
- Economic activation.

Reference:

AUNEYA-MULTI-KEEPER-QUORUM-V1.11.md

## 18. Portable Quorum Evidence v1.12 (non-normative)

AUNEYA v1.12 adds a bounded portable exchange
format for authenticated v1.11 quorum evidence.

Recipients verify signed checkpoints and
keeper receipts against independently
configured trust anchors.

A recipient can maintain an atomic
monotonic high-water floor.

This enables local detection of:

- Stale evidence.
- Skipped checkpoint sequences.
- Invalid predecessor relationships.
- Conflicting signed same-height anchors.
- Modified signed evidence.
- Insufficient authenticated quorum.

A local floor is not independent external
retention unless operated outside the
producer's storage rollback domain.

Multiple signatures do not prove physical
device independence or operator diversity.

This implementation does not establish
network consensus, Sybil resistance,
trusted time, public networking,
production readiness or audit completion.

Reference:

AUNEYA-PORTABLE-QUORUM-CAPSULE-V1.12.md

Economic activation remains disabled.

## Independent WVP/AUNEYA research governance

WVP/AUNEYA is independently led by nightfall-wizard, not owned, operated or governed by nightfallcoin.org or any external crypto project. See [governance](../PROJECT-INDEPENDENCE.md). The next technical priority is [real-device Gate 3 acceptance](AUNEYA-GATE3-DEVICE-ACCEPTANCE.md). No mainnet or economic activation.

## 19. Recipient-signed acceptance research v1.13

Status: Non-normative research implementation.

Following v1.12 portable quorum verification,
a recipient can produce a separately signed
Ed25519 acceptance acknowledgment.

The acknowledgment cryptographically commits to
the accepted capsule, anchor, research chain,
recipient trust policy, high-water floor
and recipient signer fingerprint.

The historical v1.7 unauthenticated responder
limitation was separately addressed by the
v1.8 authenticated transport receipt capability.

The v1.13 recipient acknowledgment is a distinct
research capability.

It does not prove physical-device independence,
operator independence, factual truth, remote
availability, global consensus, trusted time,
independent audit or legal authorization.

The whitepaper remains a draft.

No mainnet or economic activation.

## 20. Recipient-history offline audit research v1.14

Version 1.14 creates a read-only audit path over the full sequence of
v1.12 quorum capsules and v1.13 recipient-signed confirmations.

It re-verifies signed Ed25519 quorum evidence, recipient signatures and
independently pinned identity/trust policy; requires contiguous history,
signed predecessor continuity and a separately supplied external latest
ACK SHA-256.

This does not prove external retention when the pin is not actually stored
outside the attacker's rollback domain.

The artifact and CI tests are reproducible research evidence, not a claim
that physical-device acceptance or independent replication has occurred.

Gate 3 stays partial.
Gates 4/5 remain open.
Gate 6 remains blocked.

No token issuance, mainnet activation, audit, consensus or legal approval.

Reference: AUNEYA-GATE3-OFFLINE-AUDIT-V1.14.md.

## v1.15 Independent Recipient ACK Interoperability

Status: Non-normative technical research update.

AUNEYA v1.15 adds a separately implemented Node.js
cryptographic verification path for existing v1.13
recipient-signed acknowledgement evidence.

Native Node.js Ed25519 verification validates
the original signed body and domain separation.

The implementation uses deterministic test vectors,
lossless JSON parsing and independently supplied
trust commitments.

The verifier rejects altered signatures, incorrect
key pins, noncanonical messages, unsupported security
claims and mismatching external ACK commitments.

A v1.15 signature verdict does not independently
authenticate the underlying v1.12 multi-keeper quorum.

The v1.14 offline auditor remains necessary for
full quorum and recipient-history verification.

Two software implementations running on one device
do not establish physical-device independence.

External retention and global freshness remain
unproven.

The whitepaper remains a research DRAFT.

Gate 3 remains partially implemented.
Gate 4 remains incomplete.
Gate 5 remains incomplete.
Gate 6 remains blocked.

No production readiness is claimed.
No independent security audit is claimed.
No public P2P network is activated.
No economic activation is authorized.

Reference:
AUNEYA-GATE3-CROSS-LANGUAGE-V1.15.md.

## v1.16 — independent full-quorum implementation note

Status: non-normative research implementation.

Node.js independently verifies complete v1.12 Ed25519 signed
multi-keeper capsules and their v1.11 WVP report commitments.

Optional binding to the v1.15 recipient ACK is offline and read-only.

This narrows a cross-language implementation gap.

It does not prove:

- Independent storage.
- Physical witness identity.
- Network security.
- Distributed consensus.
- Global freshness.
- Independent external audit.

The underlying protocols and economic restrictions remain unchanged.

Whitepaper v0.1 remains a research draft.

This section is not production authorization.

Reference: AUNEYA-GATE3-FULL-QUORUM-V1.16.md.

## v1.17 research — dual-runtime quorum acceptance

Cryptographic Python/Node quorum agreement and deterministic WVP evidence.
Independent devices, external retention and audits are still missing;
no mainnet or economic activation is authorized.

## 21. Gate 4 evidence contract v1.18 (non-normative research update)

AUNEYA v1.18 defines a bounded, canonical JSON Schema for an offline
Python/Node full-quorum double-verification artifact.

Its verifier rejects unsupported assurance claims and rechecks the
original signed evidence.

The supplied expected capsule hash must have a separate trust provenance.

The report alone does not certify independent retention, physical device
separation, factual correctness, reproducible builds or production readiness.

No network or economic activation is authorized.

Reference: AUNEYA-GATE4-DUAL-EVIDENCE-V1.18.md.

## 22. Adversarial cross-implementation conformance v1.19 (research)

The deterministic v1.19 campaign uses the existing authenticated v1.12
multi-keeper capsule and dual v1.18 verification as its positive baseline.
It then creates 15 bounded malformed or forged variants and rehashes each
attack before presenting it independently to Python and Node.js. Every variant
must be explicitly rejected by both implementations; disagreements and Node
crashes are fatal to conformance. The machine-readable result commits to the
baseline evidence digest and individual mutant hashes.

This is a repeatable local security regression experiment, not independent
verification by a second physical device, an approved normative specification,
a certified third-party audit or evidence of network/economic readiness.

See AUNEYA-GATE4-ADVERSARIAL-V1.19.md. All previous non-value and lawful
public-evidence boundaries remain in force.

## 23. Candidate capsule wire profile v1.20

Structural JSON Schema, canonical bounded encoding and actual
Python/Node signature checks with adversarial regression.
Not a final normative standard, independent physical-device
proof, external audit, token, network or economy.

## v1.21 — Differential Rejection Conformance

Status: non-normative technical research update.

AUNEYA v1.21 extends the established v1.19 adversarial
rejection tests with over 100 deterministic mutations.

The campaign checks malformed canonical framing,
modified cryptographic commitments, invalid protocol
identities, sequence boundaries and corrupted signed evidence.

Python and Node.js independently evaluate each mutation.

Every mutated capsule receives its own digest so that
cryptographic and semantic validation, rather than
comparison with the original external hash, must reject it.

An authentic independently pinned source capsule is required.

Results record deterministic attack identifiers,
SHA-256 commitments and independent rejection outcomes.

This improves local technical reproducibility.

It does not prove independent physical witnesses,
remote storage, global consensus, public P2P security,
trusted time, independent audit or legal authorization.

The whitepaper remains a research draft.

Gate 3 remains partial.
Gate 4 remains incomplete.
Gate 5 remains incomplete.
Gate 6 remains blocked.

No token issuance, mainnet or economic activation.

Reference: AUNEYA-GATE4-DIFFERENTIAL-V1.21.md.

## v1.22 research note — Gate 3 physical-device evidence boundary

An offline, deterministic, read-only field-trial verifier binds the real
signed v1.12 quorum, v1.13 recipient ACK, persisted recipient floor and
separately pinned trust/recipient Ed25519 identity. Both Python and Node.js
recheck each signature class, with external SHA-256 input commitments.

This is *cryptographic artifact verification*, not an independent-device
or retention attestation. The full Gate 3 acceptance contract still requires
actual physically separate devices, controlled out-of-band trust, rollback,
outage, recovery and independent review. The network is not launched;
the whitepaper remains a technical research draft. No token or economic
activation is authorized.

## v1.23 research note — transparent chronology of verified evidence

WVP/AUNEYA can derive a bounded, privacy-minimal Merkle journal from genuinely
rechecked v1.22 signed Gate 3 reports. Independently pinned Merkle roots and
sizes permit compact inclusion proofs checked by Python and Node.js, while
complete snapshots permit externally anchored prefix-history comparison.

Hashes alone are not device identity or proof of factual truth; a self-pinned
root does not establish independent retention. The whitepaper is still a draft.

Real independent device trials, durable outside anchors, security/privacy
review and legal/economic gates remain outstanding. No token or mainnet launch.

## v1.24 research note — compact append-only evidence continuity

The v1.23 Merkle log now supports a compact RFC 9162-style consistency path,
independently re-verified in Python and Node.js. A recipient can prove that
an earlier pinned (size, root) is a prefix of a later separately pinned
(size, root), without receiving both full journals. The format is bounded to
256 leaves and nine proof hashes. The journal hash does not prove the truth of
a claim, device independence, authenticated independent retention, or human
identity. Two authentic separately retained heads remain a prerequisite.
Real external rollback/outage/recovery experiments and independent review
remain missing; Gates 3–6 retain their published restrictions. The whitepaper
remains an unratified research draft. No network or economic activation.
See AUNEYA-CONSISTENCY-V1.24.md.

## Merkle evidence input boundary

The v1.23/v1.24 local readers use checked descriptors and bounded input.
No wire-format or trust-model change; no independent-retention claim.

## WVP v0.6.0 source identity extension

The WVP core includes a bounded source archive
verification profile against a separately supplied
Git commit.

The profile verifies complete regular-file inventories,
file content commitments and executable mode semantics.

It contributes to technical reproducibility preparation
without establishing independent devices, consensus,
binary safety or production readiness.

See [technical specification](../release/WVP-V060-SOURCE-VERIFICATION.md).

The whitepaper remains a research draft.

## v1.25 research note — authenticated state recovery

Two consecutive signed artifact sets are independently
verified using the existing Python and Node.js
implementations. A bounded local experiment checks
stale replay rejection, simulated state rollback,
externally pinned floor mismatch and exact restoration
through authenticated successor admission.

An unprotected rolled-back local floor can still
accept old authenticated evidence. Therefore external
trust provenance and genuinely independent retention
remain indispensable.

The experiment does not establish physical-device
independence, remote availability, distributed
rollback immunity or independent security review.

The whitepaper remains a technical research draft.
All non-value and production restrictions remain.

See [v1.25 recovery research](AUNEYA-RECOVERY-V1.25.md).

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

## Research architecture addendum - AUNEYA 2.x

The proposed proof network combines WVP
evidence verification with portable signed
checkpoint certificates.

A fixed policy defines the authorized Ed25519
signers and a threshold exceeding two thirds.

Checkpoint identities commit to a predecessor,
sequence and evidence digest independently of
the subset of qualifying witness signatures.

Persistent witnesses serialize signing decisions
and require a pinned previous state.

Conflicting signatures in the same checkpoint
slot constitute independently verifiable
equivocation evidence.

For quorum threshold t and roster size n,
two certificates have at least 2t-n common
signing identities.

Accountability does not imply Byzantine
consensus, liveness or independent operators.

WVP source verification can supply the evidence
commitment without changing WVP release identity.

The v2 research track does not alter genesis,
emission, economic or legal activation rules.


## v2.3 research extension - Recipient catch-up

The protocol research now includes a recipient-side
monotonic checkpoint position and atomic admission
of bounded contiguous v2.0 quorum certificate batches.

Acceptance requires independently supplied expected
and target floor commitments. The floor binds policy,
sequence and checkpoint through domain-separated hashing.

This is conditional rollback detection, not a proof
of distributed rollback immunity.

Independent physical retention, authenticated remote
receipts, signer lifecycle management and independent
validation remain outstanding.

Reference: AUNEYA-QUORUM-CATCHUP-V2.3.md.

No production or economic activation.

<!-- ACCELERATED-EVOLUTION:START -->
## Strategic architecture extension: Accelerated Evolution

The proposed long-term architecture separates planning,
authorization, execution, evidence, verification and governance.

Intelligence models are replaceable components.

Autonomous systems operate within explicit delegated authority.

WVP verifies technical evidence and its limitations.

AUNEYA researches authenticated witnesses, persistent trust
and accountable coordination.

Future evidence interfaces may support digital, physical,
industrial and scientific domains.

Physical measurements require calibration, provenance,
uncertainty and independent corroboration.

Biological and medical evidence additionally requires
consent, privacy and appropriate professional review.

The [Accelerated Evolution Roadmap](AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md)
defines the planned v2.4-v2.35 research sequence and major
architecture targets v3.0-v10.0.

Vision 2226 is a scenario horizon, not a development deadline.

This whitepaper remains an unratified research draft.

No future capability or production readiness is established
by this strategic extension.

No economic activation.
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

## AUNEYA v2.8 - Authenticated Recipient Recovery

Authenticated keeper quorum evidence is combined
with contiguous recipient certificate verification.

Recipient advancement and single-use challenge
consumption occur in one local atomic transaction.

See [v2.8 specification](AUNEYA-RECIPIENT-RECOVERY-V2.8.md).

Independent-device and external-retention
requirements remain unchanged.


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

### v2.35 engineering capability

[Integrated Mission Conformance](AUNEYA-MISSION-CONFORMANCE-V2.35.md).

The bounded local mission interface integrates existing
authorization, execution, resource reservation, persistent
effects and signed outcome verification.

Public software distribution is distinct from authorization
of a production network.

Independent validation and existing gates remain binding.

Next architectural dependency: v3.0 Verifiable Autonomous
Action Protocol.
