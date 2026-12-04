# AUNEYA v2.2 - Cryptographic Fork Accountability

Status: experimental non-value research.

This milestone introduces portable evidence of
equivocation and a concrete bridge to WVP source
verification.

Two valid certificates under the same pinned
policy that commit to different statements in
the same sequence constitute a certificate fork.

For n signers and threshold t, the intersection
of two quorums has at least 2t-n signers.

Each intersecting signer has signed both
conflicting statements.

The evidence contains both signed statements.
A third party can independently verify the
signatures against the trusted pinned policy.

Different signer subsets for an identical
statement do not constitute a fork.

Proof identifies a signing key, not necessarily
the human operator responsible for its use.

No automatic punishment, token slashing or
governance action is performed.

## WVP source bridge

The existing WVP source verifier is invoked
against an explicitly selected Git commit,
tag label and source archive.

Only a successful verified-source-content
report is converted into an AUNEYA checkpoint
evidence commitment.

The complete WVP report is returned so a
recipient can reproduce its commitment.

A checkpoint certificate alone does not
re-execute WVP verification.

WVP remains responsible for source verification.
AUNEYA remains responsible for witness signatures
and checkpoint accountability.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accountability_v22.py -v

## Interfaces

    python3 tools/auneya/auneya_accountability_v22.py --help

## Outstanding requirements

Authenticated transport integration.
Independent physical-device deployment.
Independent external state retention.
Witness catch-up and membership changes.
Cross-runtime v2 conformance.
External cryptographic and privacy review.

Gate 2 and Gate 3 remain PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No mainnet, monetary rewards, token issuance
or economic activation is authorized.


## Successor research

AUNEYA v2.3 adds recipient-side bounded quorum
certificate catch-up with external floor commitments.

See AUNEYA-QUORUM-CATCHUP-V2.3.md.

Witness signing-state migration remains a separate
engineering requirement.
