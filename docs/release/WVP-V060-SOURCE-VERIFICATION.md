# WVP v0.6.0 - Commit-bound source verification

## Purpose

Verify complete regular-file source content against an
explicitly pinned Git commit without extracting or
executing the distributed archive.

## Verification contract

- Complete Git tree file inventory.
- Independent SHA-256 calculation for every Git blob.
- File size and executable mode comparison.
- Missing and unexpected file rejection.
- Duplicate archive path rejection.
- Absolute path and traversal rejection.
- Symbolic links and hard links rejected.
- Special permissions and sparse members rejected.
- Bounded compressed and decompressed input.
- Valid gzip and TAR termination.
- Deterministic machine-readable evidence.

## Resource limits

- Compressed input: 128 MiB.
- Decompressed TAR: 256 MiB.
- Individual Git blob: 32 MiB.
- Git files: 10000.
- Archive members: 30000.

Submodules, symbolic links and transformations that
change Git blob content are intentionally unsupported.

## Usage

    python3 tools/wvp_source_verify.py \
      --repo . \
      --commit FULL_PINNED_COMMIT \
      --tag v0.6.0 \
      wvp-v0.6.0-source.tar.gz

## Tests

    python3 -m unittest discover \
      -s tests \
      -p test_wvp_source_verify.py \
      -v

## Evidence

The canonical JSON report records the source commit,
source tree, archive SHA-256, full file inventory and
canonical inventory commitment.

Identical verified inputs produce identical reports.

## Trust boundaries

The caller must independently obtain the expected
commit and use a trusted verifier and Git object store.

The tag label defines the archive prefix. Authenticity
of the tag-to-commit relationship is established separately.

Source identity is not proof of code safety, binary
reproducibility, independent audit or device independence.

## AUNEYA integration boundary

This module strengthens Gate 4 public reproducibility
preparation and supports exact source identity during
Gate 3 controlled device trials.

Gate 3 remains partially implemented.
Gate 4 remains incomplete.
Gate 5 remains not completed.
Gate 6 remains blocked.

No mainnet, token or economic activation.
