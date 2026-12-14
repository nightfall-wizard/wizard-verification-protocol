"""Isolated fixed-instruction subprocess verification."""

import json
import subprocess
import sys
import time
from pathlib import Path

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store

VERSION = "2.24.0"

WORKER = Path(__file__).with_name(
    "auneya_fixed_worker_v224.py"
)


def evaluate(op, value, memory, wall_ms):

    p.need(
        type(memory) is int
        and 16777216 <= memory <= 1073741824,
        "Worker memory budget rejected"
    )

    p.need(
        type(wall_ms) is int
        and 1 <= wall_ms <= 60000,
        "Worker deadline rejected"
    )

    expected = plan.step(op, value)

    result = subprocess.run(
        [
            sys.executable,
            "-I", "-S",
            str(WORKER),
            str(memory)
        ],
        input=p.canon({"op": op, "value": value}),
        capture_output=True,
        timeout=wall_ms / 1000,
        check=False,
        env={
            "PATH": "",
            "LANG": "C",
        }
    )

    p.need(
        result.returncode == 0,
        "Isolated worker rejected operation"
    )

    p.need(
        len(result.stdout) <= 4096,
        "Worker output budget exceeded"
    )

    reply = json.loads(result.stdout)

    p.exact(reply, ("value",))

    p.need(
        type(reply["value"]) is int
        and reply["value"] == expected,
        "Independent worker disagreement"
    )

    return reply["value"]


def execute(path, context, action, wall_ms=None):

    auth.check(context, action)

    target = plan.trace(context)[action]
    budget = context["contract"]["budget"]

    wall = min(
        budget["wall_ms"],
        60000 if wall_ms is None else wall_ms
    )

    p.need(
        budget["io_bytes"] >= 4096,
        "Insufficient worker I/O budget"
    )

    deadline = time.monotonic() + wall / 1000

    after = evaluate(
        target["op"], target["before"],
        budget["memory_bytes"], wall
    )

    return store.execute(
        path, context, action,
        observed=after,
        deadline=deadline
    )
