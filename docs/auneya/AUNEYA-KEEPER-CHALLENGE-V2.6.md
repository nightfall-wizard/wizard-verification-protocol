# AUNEYA v2.6 - Authenticated Keeper Challenge Protocol

Maintainer: nightfall-wizard.

Capability version: 2.6.0.

Strategic direction: Vision 2226 - Engineering Now.

## Purpose

Provide an operational, bounded, offline challenge-response
component for authenticated persistent keeper state.

This component builds upon the existing v2.4 signed keeper
heads, v2.5 persistent retention and v2.0 quorum certificates.

WVP remains the technical verification core.

## Protocol

1. The verifier independently obtains the policy commitment,
   keeper identity and expected floor.
2. The verifier generates a cryptographically random 256-bit
   challenge and retains it in a private SQLite journal.
3. The challenge has a bounded validity period.
4. The keeper verifies its retained v2.5 state against the
   requested policy, keeper identity and floor.
5. The keeper signs the complete challenge, retained head
   and certificate with Ed25519.
6. The verifier independently validates the keeper head,
   quorum certificate, external floor and response signature.
7. Successful admission atomically consumes the challenge.
8. Subsequent admission attempts using that challenge fail.

## Cryptographic domain

AUNEYA-KEEPER-RESPONSE-V26 followed by a zero byte and the
existing canonical JSON encoding of the response payload.

The response signature must match the pinned keeper identity
and the public key in the authenticated retained head.

## Resource limits

- Challenge nonce: 256 bits.
- Maximum challenge lifetime: 300 seconds.
- Default challenge lifetime: 120 seconds.
- Maximum retained challenge entries: 1024.
- Maximum challenge size: 4096 bytes.
- Response size: bounded relative to v2.0 certificate limits.
- SQLite immediate transactions and synchronous FULL.
- Private local journal and private signing-key requirements.
- No additional Python package.
- No automatic network access.

## Operator interface

The executable provides the following commands:

- init: initialize an exclusive private verifier journal.
- issue: persist a challenge against externally pinned state.
- respond: create an authenticated keeper response.
- verify: authenticate and atomically consume a challenge.

Run the executable with --help for exact command syntax.

The verifier must store its journal outside the keeper's
rollback domain for operational independence.

## Security model

The verifier controls challenge generation, expected nonce,
trust pins and the challenge journal.

Verifier and keeper require reasonably correct local clocks.
The journal rejects rollback behind its retained successful
transaction time.

A response authenticates a challenge-specific statement about
the pinned keeper state. It does not prove that the keeper
has independent physical storage or that the asserted
observations are factually true.

A compromised signing key, compromised verifier, restored
verifier journal or compromised external trust pins are
outside the demonstrated protection boundary.

The transport and access-control layer is a separate target.
Untrusted remote callers must not receive direct access to
the signing operation.

## Reproduction

    python3 tools/auneya/auneya_keeper_challenge_v26.py --help
    python3 -m unittest discover -s tests -p test_auneya_keeper_challenge_v26.py -v

Tests exercise real Ed25519 signatures, persistent replay,
wrong challenges, wrong floors, wrong identities, tampering,
expiration, resource limits and concurrent admission.

## Release boundary

This component may be distributed as public source software
without asserting production readiness of the entire network.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

No independent audit, independent physical-device operation,
global consensus, trusted global time, mainnet, token issuance,
transferable units or economic activation is established.

## Next dependency

AUNEYA v2.7: authenticated keeper quorum.

Multiple independently authorized keeper responses must
be checked against one challenge and an explicit quorum
policy without counting duplicate keeper identities.
