# AUNEYA v2.21.0 - Cryptographic Action Authorization

Vision 2226 - Engineering Now.

## Implemented capability


Ed25519 root grants bind mission identity, plan commitment,
actor identity, scope, validity interval and nonce.

Actor-signed invocations prove possession of the scoped key.

Verification requires externally supplied authority identity,
time and revocation state. Revocation distribution and trusted
global time are not established by this module.


## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_action_v221.py -v

Source: `tools/auneya/auneya_action_auth_v221.py`.

## Assurance boundary

Controlled local research software.

No independent security audit, production network,
physical device independence, unrestricted autonomous
execution or economic activation is established.

NO CLAIM WITHOUT PROOF.
