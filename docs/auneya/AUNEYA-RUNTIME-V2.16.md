# AUNEYA v2.16.0 - Independent Runtime Verification

Vision 2226 - Engineering Now.

## Implemented capability

API: python_verify, node_verify, verify.

Independent Node.js implementation validates the defined
v2.6 keeper response profile using Node native Ed25519.

The implementation verifies the externally supplied challenge,
policy commitment, certificate threshold and signatures,
checkpoint, floor, keeper-head signature and challenge-response
signature. It does not import or call Python verification logic.

The Python wrapper compares normalized authenticated results.
The profile is bounded to canonical ASCII protocol documents
and a 1 MiB request.

Independent implementation does not mean independent audit,
independent hardware or independent underlying crypto library.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v216.py -v

Source: `tools/auneya/auneya_runtime_v216.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
