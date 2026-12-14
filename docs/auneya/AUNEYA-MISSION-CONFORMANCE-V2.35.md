# AUNEYA v2.35.0 - Integrated Mission Conformance

Vision 2226 - Engineering Now.

Maintainer: nightfall-wizard.

## Scope

Publicly distributable offline software for the bounded
local counter execution profile.

WVP remains the technical verification core at v0.6.0.

## Implemented capability

The integrated interface connects existing mission contracts,
signed grants, signed invocations, bounded plans, persistent
task execution, resource reservations, signed receipts and
outcome verification.

Every planned invocation is authenticated before execution
of the first action.

The interface requires externally supplied commitments for
the mission, plan, grant, network, authority and actor.

The caller supplies the decision time and revocation policy.
The software does not establish trusted wall-clock time.

## API

Source: `tools/auneya/auneya_mission_conformance_v235.py`.

- `preflight(document, policy)`
- `execute(path, document, policy, actor_key, wall_ms=3000)`
- `verify(document, policy, bundle, expected_bundle)`
- `bundle_id(bundle)`

The task store must already be initialized using the existing
v2.23 task store implementation. Use a dedicated store for
the mission execution profile.

The mission document contains:

- contract
- plan
- grant
- invocations indexed by action identity
- authority_key

The separately trusted policy contains:

- mission
- plan
- grant
- network
- authority
- actor
- now
- revoked

The Python API accepts a set or frozenset for revoked
identities. The CLI accepts a JSON array.

## Evidence profile

The result contains ordered effects, actor-signed receipts,
a mission commitment and the final bounded state.

The portable bundle is domain-separated and hash committed.

Verification requires an expected bundle commitment obtained
through a trusted channel independent of the submitted bundle.

A commitment calculated by the executor is an identifier,
not automatic evidence of an independent observer.

The verifier checks both current admission policy and the
historical decision context of each recorded effect.

## Execution and interruption semantics

Each existing task-store action commits independently.

Previously committed actions are recovered as a contiguous
prefix. Their receipts can be reconstructed without applying
the effect a second time.

There is no mission-wide atomic transaction. A failure can
leave a committed prefix. Resource reservations may remain
consumed after a failed attempt.

The interface is not a distributed execution coordinator.
Concurrent unrelated missions on the same store are outside
this profile.

Compensation and recovery beyond prefix continuation remain
subject to their existing dedicated protocol interfaces.

## CLI

Run:

    python3 tools/auneya/auneya_mission_conformance_v235.py --help

    python3 tools/auneya/auneya_mission_conformance_v235.py execute --help

    python3 tools/auneya/auneya_mission_conformance_v235.py verify --help

## Acceptance

Run:

    python3 -m unittest discover -s tests -p test_auneya_action_v235.py -v

Acceptance covers ordered two-action execution, replay,
interruption after commitment, forged authorization, expiry,
revocation, incorrect signing identity, modified receipts,
missing and reordered evidence and fabricated final state.

## Claim boundaries

No arbitrary shell execution is authorized by this profile.

No physical-world outcome, distributed consensus, trusted
time, independent device, independent observer, independent
security audit, mainnet, economic activation or legal
clearance is asserted.

All existing independent validation and production gates
remain binding.

## Next architectural dependency

AUNEYA v3.0 - Verifiable Autonomous Action Protocol.

The next major version requires broader integration,
explicit authority lifecycle management, independent
acceptance, controlled recovery and documented deployment
boundaries.

NO CLAIM WITHOUT PROOF.
