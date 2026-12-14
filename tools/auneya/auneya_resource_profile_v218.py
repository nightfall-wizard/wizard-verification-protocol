"""Measured bounded child-process verification profiling."""

import json
import resource
import subprocess
import sys
import time
from pathlib import Path

import auneya_proof_v20 as p
import auneya_runtime_v216 as runtime

VERSION = "2.18.0"


def profile(request, timeout_ms=30000,
            memory_mib=512, max_rss_kib=262144):

    p.need(
        type(timeout_ms) is int
        and 100 <= timeout_ms <= 60000,
        "Invalid time budget"
    )

    p.need(
        type(memory_mib) is int
        and 64 <= memory_mib <= 1024,
        "Invalid address-space budget"
    )

    p.need(
        type(max_rss_kib) is int
        and 1024 <= max_rss_kib <= memory_mib * 1024,
        "Invalid RSS budget"
    )

    raw = p.canon(request)

    p.need(
        len(raw) <= runtime.MAX_INPUT,
        "Profile input too large"
    )

    start = time.monotonic_ns()

    result = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--worker", str(memory_mib)
        ],
        input=raw,
        capture_output=True,
        timeout=timeout_ms / 1000
    )

    elapsed = (time.monotonic_ns() - start) // 1_000_000

    p.need(
        result.returncode == 0,
        "Verification worker failed"
    )

    report = json.loads(result.stdout)

    p.need(
        report["status"] == "VERIFIED",
        "Worker verification failed"
    )

    p.need(
        elapsed <= timeout_ms
        and report["peak_rss_kib"] <= max_rss_kib,
        "Measured resource budget exceeded"
    )

    return {
        "status": "RESOURCE_PROFILE_PASSED",
        "elapsed_ms": elapsed,
        "peak_rss_kib": report["peak_rss_kib"],
        "input_bytes": len(raw),
        "timeout_ms": timeout_ms,
        "address_space_limit_mib": memory_mib,
        "rss_limit_kib": max_rss_kib,
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "scope": "python-verifier-and-child-processes",
    }


def worker(memory_mib):
    limit = memory_mib * 1024 * 1024

    resource.setrlimit(
        resource.RLIMIT_AS, (limit, limit)
    )

    raw = sys.stdin.buffer.read(runtime.MAX_INPUT + 1)

    p.need(
        len(raw) <= runtime.MAX_INPUT,
        "Worker input exceeds budget"
    )

    request = json.loads(raw)

    p.need(
        p.canon(request) == raw,
        "Noncanonical worker input"
    )

    result = runtime.python_verify(request)

    own = resource.getrusage(
        resource.RUSAGE_SELF
    ).ru_maxrss

    children = resource.getrusage(
        resource.RUSAGE_CHILDREN
    ).ru_maxrss

    result["peak_rss_kib"] = max(own, children)

    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--worker":
        raise SystemExit("Internal resource-profile worker")

    worker(int(sys.argv[2]))
