# AUNEYA v2.4 - Signed Keeper Heads

Maintainer: nightfall-wizard.

Status: experimental non-value research.

## Purpose

This milestone implements the signed keeper head
target of the Accelerated Evolution Roadmap.

WVP remains the technical verification core.

AUNEYA v2.4 authenticates a keeper statement about
an explicitly selected v2.0 quorum certificate and
its corresponding v2.3 recipient floor.

## Verification contract

The verifier requires:

- A complete v2.0 quorum certificate.
- An independently obtained policy commitment.
- An independently obtained keeper identity.
- An independently obtained expected recipient floor.
- A canonical signed keeper head.

The signed body binds:

- Protocol format.
- Policy commitment.
- Keeper signing identity.
- Checkpoint sequence.
- Checkpoint identity.
- Recipient floor.
- Complete certificate commitment.

All fields are covered by a domain-separated
Ed25519 signature.

The keeper identity is the SHA-256 digest of its
Ed25519 DER SubjectPublicKeyInfo.

The keeper signature domain is the ASCII string
AUNEYA-KEEPER-HEAD-V24 followed by a zero byte
and canonical JSON.

The certificate commitment uses the existing
domain-separated digest construction with domain
AUNEYA-KEEPER-CERTIFICATE-V24.

The complete certificate is independently verified
using the existing v2.0 quorum verifier.

## Threat model

Rejected inputs include modified signatures,
incorrect keeper identities, incorrect policy pins,
changed checkpoints, insufficient quorum, conflicting
certificates, unexpected fields and old heads that
do not match the independently supplied floor.

A correct signature alone does not demonstrate
freshness. Replay rejection depends on the correctness
and provenance of the externally supplied floor.

The signer is assumed to operate in a trusted local
process. Compromised local processes and compromised
private keys remain outside this milestone.

## Reproduction

From the repository root:

    python3 tools/auneya/auneya_keeper_v24.py --help
    python3 -m unittest discover -s tests -p test_auneya_keeper_v24.py -v

The test suite uses real OpenSSL Ed25519 signatures.

No additional Python package is required.

## Contribution opportunities

- Independently reproduce the cryptographic tests.
- Produce additional adversarial input vectors.
- Review canonical encoding and signature domains.
- Prepare independently controlled keeper retention.
- Prepare separate-device field experiments.

See the repository contribution guide.

## Remaining work

v2.5: persistent keeper retention.

v2.6: challenge-bound authenticated responses.

v2.7: authenticated keeper quorum.

These are future engineering targets, not claims
of completed implementation.

## Assurance boundaries

No independent physical-device operation is proven.

No persistent or external retention is proven.

No global freshness, consensus, factual truth,
Sybil resistance or independent audit is proven.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No token issuance, mainnet, monetary rewards,
value transfer or economic activation is authorized.

The whitepaper remains a research draft.
