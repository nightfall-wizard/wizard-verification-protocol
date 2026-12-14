# AUNEYA v2.15.0 - Field-Trial Artifact Commitments

Vision 2226 - Engineering Now.

## Implemented capability

API: create, manifest_id, verify.

A domain-separated manifest commitment binds source-commit
identity, sorted artifact paths, byte counts and SHA-256
file digests. Verification requires independently supplied
source and manifest commitments.

Bounded reads, regular-file enforcement, directory-relative
opens and symlink rejection are implemented.

This checks the supplied source identity and named artifacts.
It does not establish that the Git commit exists, prove a
complete directory inventory or authenticate the origin of
physical measurements.

## Reproduction

    python3 -m unittest discover -s tests -p test_auneya_accel_v215.py -v

Source: `tools/auneya/auneya_artifact_commitments_v215.py`.

## Assurance boundaries

This is publicly distributable software for the specified
local capability. It does not establish independent device
ownership, global consensus, an independent security audit,
external rollback protection, production readiness or
economic activation.

NO CLAIM WITHOUT PROOF.
