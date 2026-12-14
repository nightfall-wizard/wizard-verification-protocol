"""Persistent conservative worker-resource reservations."""

import time

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan
import auneya_task_store_v223 as store
import auneya_isolated_action_v224 as worker

VERSION = "2.32.0"
IO_RESERVATION = 8192
MAX_WORKER_WALL = 10000


def reserve(path, context, action, wall_ms):

    approved = auth.check(context, action)

    plan.trace(context)

    limits = context["contract"]["budget"]

    p.need(
        type(wall_ms) is int
        and 1 <= wall_ms <= MAX_WORKER_WALL,
        "Invalid execution reservation"
    )

    p.need(
        16777216 <= limits["memory_bytes"] <= 1073741824,
        "Worker address-space budget unsupported"
    )

    with store.transaction(path) as db:

        row = db.execute(
            """
            SELECT attempts,wall_ms,io_bytes
            FROM budgets WHERE mission=?
            """,
            (approved["mission"],)
        ).fetchone()

        count, used_wall, used_io = (
            row if row else (0, 0, 0)
        )

        p.need(
            all(
                type(x) is int and x >= 0
                for x in (count, used_wall, used_io)
            ),
            "Invalid resource ledger"
        )

        count += 1
        used_wall += wall_ms
        used_io += IO_RESERVATION

        p.need(
            count <= limits["max_actions"]
            and used_wall <= limits["wall_ms"]
            and used_io <= limits["io_bytes"],
            "Cumulative mission resource budget exhausted"
        )

        db.execute(
            """
            INSERT INTO budgets VALUES(?,?,?,?)
            ON CONFLICT(mission)
            DO UPDATE SET
                attempts=excluded.attempts,
                wall_ms=excluded.wall_ms,
                io_bytes=excluded.io_bytes
            """,
            (
                approved["mission"],
                count, used_wall, used_io
            )
        )

    return {
        "attempts": count,
        "reserved_wall_ms": used_wall,
        "reserved_io_bytes": used_io,
        "memory_limit_bytes": limits["memory_bytes"],
    }


def execute(path, context, action, wall_ms=3000):

    approved = auth.check(context, action)

    prior = store.lookup(
        path, approved["mission"], action
    )

    if prior is not None:
        return store.execute(
            path, context, action
        )

    start = time.monotonic()

    reservation = reserve(
        path, context, action, wall_ms
    )

    target = plan.trace(context)[action]

    deadline = start + wall_ms / 1000

    remaining = int(
        (deadline - time.monotonic()) * 1000
    )

    p.need(
        remaining > 0,
        "Resource reservation deadline exceeded"
    )

    observed = worker.evaluate(
        target["op"],
        target["before"],
        reservation["memory_limit_bytes"],
        remaining
    )

    result = store.execute(
        path, context, action,
        observed=observed,
        deadline=deadline
    )

    result["resource_reservation"] = reservation

    return result
