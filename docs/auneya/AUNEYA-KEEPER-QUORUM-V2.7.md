# AUNEYA v2.7 - Authenticated Keeper Quorum

Maintainer: nightfall-wizard.

Capability version: 2.7.0.

Vision 2226 - Engineering Now.

## Purpose

Operational offline authentication of multiple keeper
responses against one recipient-generated group challenge.

WVP remains the technical verification core.
Existing AUNEYA v2.4-v2.6 wire formats remain unchanged.

## Trust architecture

The recipient independently obtains:

- The certificate policy commitment.
- The keeper quorum policy commitment.
- The expected retained floor.
- The authorized keeper identities.
- The required minimum number of distinct keepers.

The quorum policy is separately domain-separated and binds
the underlying certificate policy, sorted unique keeper
identities and explicit threshold.

The policy threshold is between two and sixteen keepers,
subject to the roster size.

The threshold is a local acceptance rule, not proof of
Byzantine consensus safety.

## Challenge protocol

The recipient generates a random 256-bit group nonce.

The persisted group challenge binds the quorum policy,
certificate policy, expected floor and validity interval.

A domain-separated SHA-256 commitment derives a unique
v2.6 challenge nonce for each authorized keeper.

Each keeper uses the existing v2.6 signing procedure.

The verifier rejects unauthorized, duplicate, stale,
malformed or cryptographically invalid responses.

Every admitted response must authenticate the same
expected floor, checkpoint and sequence.

Every supplied response must pass validation. Invalid
extra responses are not silently ignored.

The entire successful quorum consumes the original group
challenge in one SQLite immediate transaction.

Failure does not partially consume the group.

## Operator interface

    python3 tools/auneya/auneya_keeper_quorum_v27.py --help

Commands:

- make-policy: create a canonical keeper roster.
- policy-id: calculate its commitment.
- init: initialize a dedicated private quorum journal.
- issue: persist a group challenge.
- member-challenge: derive a keeper-specific v2.6 challenge.
- bundle: collect existing signed v2.6 response documents.
- verify: authenticate and atomically consume the quorum.

Use the existing v2.6 respond command for keeper signing.

Policy pins must be obtained independently, not trusted
solely because an untrusted response supplies them.

Use a separate private journal for v2.7 groups.
Never share private signing keys or verifier journals.

## Resource limits

- Maximum authorized keepers: 16.
- Maximum retained group entries: 128.
- Maximum challenge TTL: 300 seconds.
- Group and roster documents: 4096 bytes each.
- Response bundles: bounded by the v2.6 response budget.
- SQLite synchronous FULL and immediate transactions.
- No new Python dependencies.
- No network service or automatic network access.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_keeper_quorum_v27.py -v

Tests use actual Ed25519 keys and retained keeper state.

## Assurance boundaries

Distinct cryptographic identities do not establish physical
device independence or distinct administrative control.

The verifier depends on independently supplied trust pins,
its retained journal and a reasonably correct local clock.

Rollback of the entire verifier journal, compromised keys
and compromised external trust pins remain outside the
demonstrated protection boundary.

No global consensus, physical truth, external retention,
independent security audit or production network activation
is established by this component.

Gate 2 remains PARTIALLY IMPLEMENTED.
Gate 3 remains PARTIALLY IMPLEMENTED.
Gate 4 remains INCOMPLETE.
Gate 5 remains NOT COMPLETED.
Gate 6 remains BLOCKED.

## Next dependency

AUNEYA v2.8 - Authenticated recipient recovery.

See [Accelerated Evolution Roadmap](AUNEYA-ACCELERATED-EVOLUTION-ROADMAP.md).
