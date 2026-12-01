# AUNEYA v1.30 - Pinned multi-witness quorum recovery admission

Status: research implementation.
## Quorum contract

The verifier configures three to sixteen distinct
Ed25519 signer identities with independently pinned keys.

The threshold must exceed two thirds of the configured
roster size.

Duplicate signer keys are rejected using their canonical
DER key identity, not merely their PEM file digest.

Every receipt must sign the same verifier-selected
challenge and the same reproduced recovery result.

Unknown signers, duplicate receipts, insufficient quorum
and conflicting recovery evidence are rejected.

A successful quorum can advance the v1.27 persistent
high-water store and consume a quorum-scoped challenge.

## Operator interface

    python3 tools/auneya/auneya_network_v130.py challenge --help
    python3 tools/auneya/auneya_network_v130.py verify --help
    python3 tools/auneya/auneya_network_v130.py admit --help

The policy JSON contains threshold and signers.
Each signer contains anchor_public and anchor_pin.

Quorum verification is not a consensus algorithm.

Distinct cryptographic identities do not prove
independent operators or Sybil resistance.

This version does not automatically collect remote
witness signatures or implement distributed consensus.

## Reproduce

    python3 -m unittest discover -s tests -p test_auneya_network_v130.py -v

Source: `tools/auneya/auneya_network_v130.py`.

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
