# AUNEYA v2.8.0 - Authenticated Recipient Recovery

Maintainer: nightfall-wizard.

Strategic direction: Vision 2226 - Engineering Now.

## Objective

Provide an operational offline recipient recovery
capability combining authenticated keeper quorum
evidence with contiguous certificate admission.

The public software release does not authorize
public network or economic activation.

## Normative local recovery contract

1. Independently pin the certificate policy.
2. Independently pin the keeper quorum policy.
3. Independently obtain the current recipient floor.
4. Independently authorize the target floor.
5. Issue a bounded, single-use quorum challenge.
6. Verify all supplied keeper responses.
7. Require the configured distinct-keeper threshold.
8. Verify every consecutive quorum certificate.
9. Require agreement between the keeper quorum
   and the certificate batch.
10. Atomically update the recipient position,
    consume the challenge and advance the local
    clock high-water mark.
11. Report success only after SQLite commit.

Invalid evidence cannot legitimately advance
the recipient state.

## Reused verification infrastructure

- v2.3 persistent recipient certificate admission.
- v2.6 authenticated keeper challenge responses.
- v2.7 authenticated keeper quorum verification.
- Existing WVP verification and evidence boundaries.

No new signature algorithm is introduced.

## Storage and trust

Recovery state and challenge consumption share
one local SQLite transaction and rollback domain.

The existing v2.3 recipient database is reused.
Recovery tables are initialized during issuance.

The caller supplies independently retained
current and target floors. After a successful
commit the new floor must be retained externally.

Restoring the database and every external trust
record together remains outside the demonstrated
rollback protection boundary.

The operator-controlled database is trusted
against arbitrary direct modification.

## Operational interface

    python3 tools/auneya/auneya_recipient_recovery_v28.py --help

Initialize a private recipient database using
the existing v2.3 catch-up interface.

Use the v2.8 issue command to create a challenge
for the independently authorized target floor.

Use the existing v2.7 member-challenge interface
and v2.6 responder to collect keeper responses.

Use the v2.8 recover command with the original
external floor pins, response bundle and
contiguous certificate batch.

## Conformance

    python3 -m unittest discover -s tests -p test_auneya_recipient_recovery_v28.py -v

Coverage includes real Ed25519 verification,
insufficient quorum, duplicate identities,
modified evidence, invalid certificate chains,
external floor mismatch, expiry, replay,
concurrent admission and injected SQL failure.

## Assurance boundaries

Local software verification does not establish
independent physical devices, distributed
retention, trusted global time, Sybil resistance,
global consensus or independent audit.

Existing production, privacy, security,
legal and economic gates remain binding.

## Next dependency

AUNEYA v2.9: portable recovery bundles with
bounded canonical decoding and malformed-input
rejection.
