#!/usr/bin/env python3
"""WVP bounded commit-bound source archive verification."""

import argparse
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

FORMAT = "wvp-source-verification-v1"

MAX_ARCHIVE = 128 * 1024 * 1024
MAX_TAR = 256 * 1024 * 1024
MAX_FILE = 32 * 1024 * 1024
MAX_FILES = 10000
MAX_MEMBERS = 30000
CHUNK = 1024 * 1024

CLAIMS = {
    "independent_audit": False,
    "independent_devices": False,
    "binary_safety": False,
    "signed_binary": False,
    "reproducible_binary_build": False,
    "mainnet_active": False,
    "token_active": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(
        [
            "git",
            "--no-replace-objects",
            "-C",
            str(repo),
            *args,
        ],
        stderr=subprocess.PIPE,
        timeout=120,
    )


def canonical(value):
    return (
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ) + "\n"
    ).encode("ascii")


def safe_path(path):
    require(
        isinstance(path, str)
        and 0 < len(path) <= 4096,
        "Invalid path length",
    )

    require(
        not path.startswith("/")
        and "\\" not in path
        and all(
            32 <= ord(c) != 127
            for c in path
        ),
        "Unsafe path",
    )

    require(
        all(
            p not in ("", ".", "..")
            for p in path.split("/")
        ),
        "Unsafe path component",
    )

    return path


def expected_tree(repo, commit):
    require(
        re.fullmatch(r"[0-9a-f]{40}", commit),
        "Full pinned commit required",
    )

    resolved = git(
        repo,
        "rev-parse",
        "--verify",
        commit + "^{commit}",
    ).decode().strip()

    require(
        resolved == commit,
        "Commit mismatch",
    )

    raw = git(
        repo,
        "ls-tree",
        "-r",
        "-l",
        "-z",
        commit,
    )

    require(
        raw.endswith(b"\0"),
        "Malformed or empty Git tree",
    )

    records = raw[:-1].split(b"\0")

    require(
        0 < len(records) <= MAX_FILES,
        "File count limit",
    )

    result = {}
    total = 0

    for record in records:
        meta, name = record.split(b"\t", 1)
        mode, kind, oid, size = meta.split()

        path = safe_path(
            name.decode("utf-8", "strict")
        )

        require(
            path not in result,
            "Duplicate Git path",
        )

        require(
            kind == b"blob"
            and mode in (b"100644", b"100755"),
            "Unsupported Git entry: " + path,
        )

        size = int(size)

        require(
            0 <= size <= MAX_FILE,
            "Git blob size limit",
        )

        total += size

        require(
            total <= MAX_TAR,
            "Git tree byte limit",
        )

        content = git(
            repo,
            "cat-file",
            "blob",
            oid.decode("ascii"),
        )

        require(
            len(content) == size,
            "Git blob length mismatch",
        )

        result[path] = {
            "path": path,
            "bytes": size,
            "mode": mode.decode("ascii"),
            "sha256": hashlib.sha256(
                content
            ).hexdigest(),
        }

    return result


def bounded_copy(source, target, limit):
    digest = hashlib.sha256()
    size = 0

    while True:
        block = source.read(CHUNK)

        if not block:
            break

        size += len(block)

        require(
            size <= limit,
            "Resource budget exceeded",
        )

        digest.update(block)
        target.write(block)

    require(size > 0, "Empty input")

    return size, digest.hexdigest()


def member_hash(source, size):
    digest = hashlib.sha256()
    remaining = size

    while remaining:
        block = source.read(
            min(CHUNK, remaining)
        )

        require(
            bool(block),
            "Truncated member",
        )

        remaining -= len(block)
        digest.update(block)

    require(
        not source.read(1),
        "Unexpected member data",
    )

    return digest.hexdigest()


def expected_dirs(expected, prefix):
    dirs = {prefix}

    for path in expected:
        parts = path.split("/")

        for i in range(1, len(parts)):
            dirs.add(
                prefix + "/" + "/".join(parts[:i])
            )

    return dirs


def check_tar(raw, expected, prefix):
    seen = set()
    seen_dirs = set()
    seen_files = set()
    dirs = expected_dirs(expected, prefix)

    with tarfile.open(
        fileobj=raw,
        mode="r:",
    ) as archive:

        for member in archive:
            require(
                len(seen) < MAX_MEMBERS,
                "Archive member limit",
            )

            name = safe_path(member.name)

            require(
                name not in seen,
                "Duplicate archive path: " + name,
            )

            seen.add(name)

            require(
                not (member.mode & 0o7000),
                "Special permission bits",
            )

            require(
                not member.issparse(),
                "Sparse archive member",
            )

            if member.isdir():
                require(
                    member.size == 0
                    and name in dirs,
                    "Unexpected directory: " + name,
                )

                seen_dirs.add(name)
                continue

            require(
                member.type in (
                    tarfile.REGTYPE,
                    tarfile.AREGTYPE,
                ),
                "Unsupported archive member: " + name,
            )

            require(
                name.startswith(prefix + "/"),
                "Incorrect archive prefix",
            )

            path = name[len(prefix) + 1:]

            require(
                path in expected,
                "Unexpected file: " + path,
            )

            row = expected[path]

            require(
                member.size == row["bytes"],
                "File size mismatch: " + path,
            )

            require(
                bool(member.mode & 0o111)
                == (row["mode"] == "100755"),
                "Executable mode mismatch: " + path,
            )

            source = archive.extractfile(member)

            require(
                source is not None,
                "Unreadable archive member",
            )

            with source:
                observed = member_hash(
                    source,
                    member.size,
                )

            require(
                observed == row["sha256"],
                "Digest mismatch: " + path,
            )

            seen_files.add(path)

        archive_end = archive.offset

    require(
        seen_files == set(expected),
        "Missing source files",
    )

    require(
        seen_dirs == dirs,
        "Missing directories",
    )

    raw.seek(archive_end)
    padding = 0

    while True:
        block = raw.read(CHUNK)

        if not block:
            break

        padding += len(block)

        require(
            not any(block),
            "Nonzero trailing archive data",
        )

    require(
        padding >= 1024
        and padding % 512 == 0,
        "Invalid TAR termination",
    )


def verify(repo, commit, tag, artifact):
    require(
        re.fullmatch(
            r"v(?:0|[1-9][0-9]*)"
            r"\.(?:0|[1-9][0-9]*)"
            r"\.(?:0|[1-9][0-9]*)",
            tag,
        ),
        "Invalid release tag",
    )

    expected = expected_tree(
        repo,
        commit,
    )

    with tempfile.TemporaryFile() as compressed:

        flags = os.O_RDONLY | os.O_NONBLOCK
        flags |= getattr(os, "O_NOFOLLOW", 0)

        fd = os.open(artifact, flags)

        with os.fdopen(fd, "rb") as source:
            meta = os.fstat(source.fileno())

            require(
                stat.S_ISREG(meta.st_mode),
                "Archive must be regular file",
            )

            require(
                meta.st_size <= MAX_ARCHIVE,
                "Compressed size limit",
            )

            archive_size, archive_sha = bounded_copy(
                source,
                compressed,
                MAX_ARCHIVE,
            )

        compressed.seek(0)

        with tempfile.TemporaryFile() as raw:

            with gzip.GzipFile(
                fileobj=compressed,
                mode="rb",
            ) as stream:

                tar_size, _ = bounded_copy(
                    stream,
                    raw,
                    MAX_TAR,
                )

            raw.seek(0)

            check_tar(
                raw,
                expected,
                "wvp-" + tag,
            )

    rows = [
        expected[p]
        for p in sorted(expected)
    ]

    tree = git(
        repo,
        "rev-parse",
        commit + "^{tree}",
    ).decode().strip()

    return {
        "format": FORMAT,
        "status": "verified-source-content",
        "tag_label": tag,
        "source_commit": commit,
        "source_tree": tree,
        "archive_sha256": archive_sha,
        "archive_bytes": archive_size,
        "tar_bytes": tar_size,
        "file_count": len(rows),
        "file_manifest_sha256": hashlib.sha256(
            canonical(rows)
        ).hexdigest(),
        "files": rows,
        "claims": dict(CLAIMS),
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
    )

    parser.add_argument(
        "--repo",
        type=Path,
        required=True,
    )

    parser.add_argument(
        "--commit",
        required=True,
    )

    parser.add_argument(
        "--tag",
        required=True,
    )

    parser.add_argument(
        "archive",
        type=Path,
    )

    args = parser.parse_args()

    try:
        report = verify(
            args.repo,
            args.commit,
            args.tag,
            args.archive,
        )

    except (
        ValueError,
        OSError,
        EOFError,
        tarfile.TarError,
        subprocess.SubprocessError,
    ) as error:

        print(
            "WVP FAIL CLOSED: " + str(error),
            file=sys.stderr,
        )

        return 1

    sys.stdout.buffer.write(
        canonical(report)
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
