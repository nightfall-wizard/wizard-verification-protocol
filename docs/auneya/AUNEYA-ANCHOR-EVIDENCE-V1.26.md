# AUNEYA v1.26 - Challenge-bound signed recovery evidence

Status: research implementation.
## Verification

The receipt binds a verifier-selected 32-byte challenge,
expected source commit label, pinned Ed25519 anchor identity,
recipient identity, trust configuration and the complete
v1.25 recovery report commitment.

Signing requires successful v1.25 recovery verification.
Verification checks the signature and independently
reproduces the underlying recovery result.

The anchor key and recipient key must be different.

Receipts are bounded canonical ASCII JSON with LF framing.

The signature domain is AUNEYA/SIGNED-RECOVERY/V1.26
followed by a zero byte and the canonical receipt body.

## Operator interface

    python3 tools/auneya/auneya_anchor_v126.py issue --help
    python3 tools/auneya/auneya_anchor_v126.py verify --help

The configuration contains v1.25 input paths and their
independently expected commitments, plus expected_source,
anchor_public and anchor_pin.

The expected_source value is a source identity label,
not proof of source-to-executable correspondence.

The private signing key must be in private owned storage.

A signature proves key possession, not physical identity
or independent operation.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_anchor_v126.py -v

Source: `tools/auneya/auneya_anchor_v126.py`.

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
