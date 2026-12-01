# AUNEYA v1.28 - Portable pinned physical-device field evidence

Status: research implementation.
## Portable evidence

A bounded canonical package contains the signed recovery
receipt, public verification keys, trust configuration
and consecutive authenticated v1.25 evidence artifacts.

No private signing keys are included by the package format.

The recipient supplies independently expected artifact
commitments and the package SHA-256.

Verification extracts only explicitly permitted names
into isolated private temporary storage.

Every original cryptographic verification is repeated.
A fresh outer hash cannot legitimize forged inner evidence.

## Operator interface

    python3 tools/auneya/auneya_field_v128.py pack --help
    python3 tools/auneya/auneya_field_v128.py verify --help
    python3 tools/auneya/auneya_field_v128.py admit --help

Perform field trials using separately operated physical
devices, independently retained commitments and actual
recorded transfer and rejection observations.

Package verification alone does not establish that
a physical-device experiment occurred.

Only distribute lawfully shareable evidence and review
the included artifacts for privacy before transfer.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_field_v128.py -v

Source: `tools/auneya/auneya_field_v128.py`.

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
