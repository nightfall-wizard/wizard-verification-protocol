# AUNEYA v2.13.0 - Authenticated TLS Transport

Vision 2226 - Engineering Now.

## Implemented capability

API: context, authenticate, send, receive.

TLS 1.3 mutual certificate authentication, CA verification,
client hostname verification and externally supplied SHA-256
DER certificate pins. Transport uses the v2.12 bounded
framing profile and monotonic deadlines.

Callers must use the authenticated socket returned by
authenticate. Certificate provisioning and rotation require
separate trusted administration. Local TLS tests do not
establish independent physical peers.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v213.py -v

Source: `tools/auneya/auneya_authenticated_tls_v213.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
