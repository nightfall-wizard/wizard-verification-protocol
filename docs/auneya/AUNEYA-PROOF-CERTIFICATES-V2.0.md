# AUNEYA v2.0 - Portable Proof Certificates

Status: experimental non-value research.

The v2 architecture introduces a separate signed
checkpoint profile without rewriting historical
1.x evidence.

A certificate binds a policy commitment, sequence,
previous checkpoint and evidence digest to a
quorum of distinct Ed25519 public keys.

The verifier must obtain the expected policy
commitment through a trusted independent channel.

Policies contain 3 to 32 Ed25519 identities.
The threshold is floor(2n/3)+1.

All signed objects use deterministic sorted ASCII
JSON and domain-separated SHA-256 commitments.

Ed25519 public keys use canonical DER SPKI
representation. Signatures contain 64 bytes.

Checkpoint identity is independent of the exact
subset of qualifying signatures.

Duplicate fields, duplicate signers, unknown
signers, invalid signatures, policy substitution,
insufficient thresholds and noncanonical
certificate encodings are rejected.

The first checkpoint links to the all-zero
predecessor. Later checkpoints identify their
predecessor by its statement commitment.

Standalone certificate verification does not
prove predecessor availability or chain validity.

Signatures attest to a committed statement.
They do not automatically prove the statement
is true or that the referenced evidence exists.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_proof_v20.py -v

## Interfaces

    python3 tools/auneya/auneya_proof_v20.py --help

No Sybil resistance, global consensus, physical
device independence, public network operation,
token issuance or economic activation is claimed.
