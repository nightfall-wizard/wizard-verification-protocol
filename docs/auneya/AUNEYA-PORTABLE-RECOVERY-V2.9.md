# AUNEYA v2.9.0 - Portable Recovery Bundles

Vision 2226 - Engineering Now.

## Purpose

Transport existing authenticated keeper responses,
a recovery challenge and contiguous proof certificates
in a single bounded canonical document.

This is an offline software capability intended for
public source distribution.

## Wire format

Format identifier:

    auneya-portable-recovery-v29

Exactly five top-level members are required:

- format
- previous_floor
- group
- responses
- certificates

The wire encoding is ASCII JSON with sorted object keys,
compact separators and no trailing newline. Non-ASCII
string content uses JSON escapes.

Duplicate members, floating-point values, non-finite
numbers, integers outside the safe portable range,
excessive nesting, unknown top-level members and
noncanonical encodings are rejected.

Resource limits derive from the existing v2.3, v2.6,
v2.7 and v2.8 components.

The local maximum nesting depth is 32 and the
validation budget is 200000 nodes.

No private keys are required or intentionally exported.

## Bundle identity

SHA-256 over the following concatenation:

    ASCII("AUNEYA:PORTABLE-RECOVERY:V2.9")
    || 0x00
    || canonical_bundle_bytes

This identity is a content commitment, not an
additional signature or an authorization credential.

## Trust model

The receiving operator independently supplies:

- certificate policy and its pin;
- keeper roster and its pin;
- previous recipient floor;
- authorized target floor.

The bundle cannot establish its own trust roots.

Existing Ed25519 signatures, quorum membership,
distinct keeper identity checks, time restrictions
and certificate continuity are reused.

The offline verify operation additionally requires
the previous sequence and checkpoint corresponding
to the independently supplied previous floor.

Verification does not consume challenges or advance
persistent recipient state.

The apply operation binds the transported group
to the locally issued v2.8 challenge inside the same
transaction as authenticated recovery.

Existing atomic advancement, challenge consumption,
replay rejection and clock rollback checks remain
authoritative.

Bundles remain subject to the original challenge
expiration. Transport does not extend their lifetime.

## CLI

Entry point:

    python3 tools/auneya/auneya_portable_recovery_v29.py

Commands:

- create: produce canonical bundle bytes.
- inspect: validate framing and calculate identity.
- verify: authenticate pinned evidence without mutation.
- apply: perform existing transactional recovery.

Inspect is not cryptographic verification.

Run command-specific --help for required arguments.

## Conformance

    python3 -m unittest discover -s tests -p test_auneya_portable_recovery_v29.py -v

Coverage includes authenticated acceptance, malformed
wire input, duplicate JSON members, resource limits,
wrong pins, challenge substitution, forged evidence,
insufficient quorum, duplicate keepers, expiration,
replay, concurrent admission and unsafe input paths.

Existing v2.8 conformance remains mandatory.

## Assurance boundaries

This component does not establish independent
physical-device retention, global consensus, trusted
global time, factual truth, independent audit status,
public production network readiness or economic activation.

No network, token, mainnet, monetary unit, transfer,
custody service or economic reward is activated.

The existing security and independent acceptance
requirements remain binding.

## Next architectural dependency

AUNEYA v2.10 - Policy Transition Authorization.

NO CLAIM WITHOUT PROOF.
