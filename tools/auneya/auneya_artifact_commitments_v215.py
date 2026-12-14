"""Externally pinned bounded evidence-file manifests."""

import hashlib
import os
import re
import stat

from pathlib import PurePosixPath

import auneya_proof_v20 as p

VERSION = "2.15.0"
FORMAT = "auneya-artifact-manifest-v215"

MAX_FILES = 64
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024


def components(name):
    p.need(
        type(name) is str
        and 1 <= len(name) <= 512
        and "\\" not in name
        and re.fullmatch(r"[A-Za-z0-9._/-]+", name),
        "Invalid artifact path"
    )

    parts = name.split("/")

    p.need(
        all(part not in ("", ".", "..") for part in parts),
        "Unsafe artifact path"
    )

    return parts


def artifact(root, name):
    parts = components(name)

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW

    directory = os.open(root, flags)

    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child

        fd = os.open(
            parts[-1],
            os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
            dir_fd=directory
        )

        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())

            p.need(
                stat.S_ISREG(before.st_mode)
                and before.st_size <= MAX_FILE,
                "Invalid artifact file"
            )

            sha = hashlib.sha256()
            count = 0

            while True:
                block = stream.read(65536)

                if not block:
                    break

                count += len(block)
                p.need(count <= MAX_FILE, "Artifact too large")
                sha.update(block)

            after = os.fstat(stream.fileno())

            p.need(
                count == before.st_size == after.st_size
                and before.st_mtime_ns == after.st_mtime_ns
                and before.st_ctime_ns == after.st_ctime_ns,
                "Artifact modified during read"
            )

            return {
                "path": name,
                "bytes": count,
                "sha256": sha.hexdigest(),
            }
    finally:
        os.close(directory)


def create(root, source_commit, names):
    p.need(
        type(source_commit) is str
        and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}",
                         source_commit),
        "Invalid source commit"
    )

    p.need(
        type(names) is list
        and 1 <= len(names) <= MAX_FILES,
        "Invalid artifact count"
    )

    for name in names:
        components(name)

    p.need(
        len(set(names)) == len(names),
        "Duplicate artifact path"
    )

    entries = []
    total = 0

    for name in sorted(names):
        entry = artifact(root, name)
        total += entry["bytes"]

        p.need(total <= MAX_TOTAL, "Artifact budget exceeded")

        entries.append(entry)

    return {
        "format": FORMAT,
        "source_commit": source_commit,
        "artifacts": entries,
    }


def manifest_id(manifest):
    return p.digest(
        "AUNEYA-ARTIFACT-MANIFEST-V215", manifest
    )


def verify(root, raw, expected_source, expected_pin):
    manifest = p.decode(raw)

    p.exact(
        manifest, ("format", "source_commit", "artifacts")
    )

    p.hash_field(expected_pin)

    p.need(
        manifest["format"] == FORMAT
        and manifest["source_commit"] == expected_source
        and manifest_id(manifest) == expected_pin,
        "External manifest commitment mismatch"
    )

    entries = manifest["artifacts"]

    p.need(
        type(entries) is list
        and 1 <= len(entries) <= MAX_FILES,
        "Invalid manifest entries"
    )

    for entry in entries:
        p.exact(entry, ("path", "bytes", "sha256"))

    rebuilt = create(
        root, expected_source,
        [entry["path"] for entry in entries]
    )

    p.need(
        p.canon(rebuilt) == p.canon(manifest),
        "Artifact evidence changed"
    )

    return {
        "status": "PINNED_ARTIFACTS_VERIFIED",
        "manifest_id": expected_pin,
        "source_commit": expected_source,
        "artifacts": len(entries),
        "physical_independence_proven": False,
    }
