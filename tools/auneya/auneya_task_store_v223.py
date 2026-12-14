"""Atomic local task and effect persistence."""

import os
import sqlite3
import time
from contextlib import contextmanager

import auneya_proof_v20 as p
import auneya_catchup_v23 as paths
import auneya_action_auth_v221 as auth
import auneya_bounded_plan_v222 as plan

VERSION = "2.23.0"


def initialize(path, network, value=0):
    p.hash_field(network)
    plan.state_pin(value)

    path = paths.checked_db_path(path, existing=False)

    fd = os.open(
        path,
        os.O_CREAT | os.O_EXCL |
        os.O_WRONLY | os.O_NOFOLLOW,
        0o600
    )

    os.close(fd)

    db = sqlite3.connect(str(path))

    try:
        db.execute("PRAGMA synchronous=FULL")

        db.executescript("""
            CREATE TABLE state(
                id INTEGER PRIMARY KEY CHECK(id=1),
                network TEXT NOT NULL,
                value INTEGER NOT NULL
            );

            CREATE TABLE effects(
                mission TEXT NOT NULL,
                action TEXT NOT NULL,
                document BLOB NOT NULL,
                compensation TEXT UNIQUE,
                PRIMARY KEY(mission, action)
            );

            CREATE TABLE attempts(
                mission TEXT NOT NULL,
                action TEXT NOT NULL,
                count INTEGER NOT NULL,
                PRIMARY KEY(mission, action)
            );

            CREATE TABLE budgets(
                mission TEXT PRIMARY KEY,
                attempts INTEGER NOT NULL,
                wall_ms INTEGER NOT NULL,
                io_bytes INTEGER NOT NULL
            );

            PRAGMA user_version=223;
        """)

        db.execute(
            "INSERT INTO state VALUES(1,?,?)",
            (network, value)
        )

        db.commit()

    finally:
        db.close()


@contextmanager
def transaction(path):
    db = paths.connect(path)

    try:
        db.execute("PRAGMA busy_timeout=1000")

        p.need(
            db.execute("PRAGMA user_version").fetchone()[0] == 223,
            "Invalid task store"
        )

        db.execute("BEGIN IMMEDIATE")

        yield db

        db.commit()

    except BaseException:
        db.rollback()
        raise

    finally:
        db.close()


def read_effect(db, mission, action):
    row = db.execute(
        """
        SELECT document FROM effects
        WHERE mission=? AND action=?
        """,
        (mission, action)
    ).fetchone()

    if row is None:
        return None

    return p.decode(row[0])


def lookup(path, mission, action):
    with transaction(path) as db:
        return read_effect(db, mission, action)


def current(path):
    with transaction(path) as db:
        row = db.execute(
            "SELECT network,value FROM state WHERE id=1"
        ).fetchone()

        p.need(row is not None, "Missing local state")
        plan.state_pin(row[1])

        return {"network": row[0], "value": row[1]}


def effect_id(effect):
    return p.digest("AUNEYA-EFFECT-V223", effect)


def execute(
    path, context, action,
    observed=None, deadline=None,
    compensates=None
):
    approval = auth.check(context, action)
    trace = plan.trace(context)

    p.need(action in trace, "Unknown task")

    target = trace[action]

    if compensates is not None:
        p.hash_field(compensates)

    effect = {
        "format": "auneya-local-effect-v223",
        "network": context["network"],
        "mission": approval["mission"],
        "plan": approval["plan"],
        "action": action,
        "actor": approval["actor"],
        "grant": approval["grant"],
        "before": target["before"],
        "after": target["after"],
        "decision_time": context["now"],
        "compensates": compensates,
    }

    if observed is not None:
        p.need(
            type(observed) is int
            and observed == target["after"],
            "Independent worker result mismatch"
        )

    with transaction(path) as db:

        prior = read_effect(
            db, approval["mission"], action
        )

        if prior is not None:
            expected = dict(
                effect,
                decision_time=prior["decision_time"]
            )

            p.need(
                p.canon(expected) == p.canon(prior),
                "Stored effect identity mismatch"
            )

            return {
                "status": "ALREADY_COMMITTED",
                "effect": prior,
            }

        if deadline is not None:
            p.need(
                time.monotonic() < deadline,
                "Execution deadline exceeded"
            )

        row = db.execute(
            "SELECT network,value FROM state WHERE id=1"
        ).fetchone()

        p.need(
            row == (
                context["network"],
                target["before"]
            ),
            "Persistent state precondition mismatch"
        )

        ordered = list(trace)
        position = ordered.index(action)

        for dependency in ordered[:position]:
            p.need(
                read_effect(
                    db, approval["mission"], dependency
                ) is not None,
                "Required predecessor not committed"
            )

        if compensates is not None:

            p.need(
                db.execute(
                    "SELECT 1 FROM effects WHERE compensation=?",
                    (compensates,)
                ).fetchone() is None,
                "Effect already compensated"
            )

        update = db.execute(
            """
            UPDATE state SET value=?
            WHERE id=1 AND network=? AND value=?
            """,
            (
                target["after"],
                context["network"],
                target["before"]
            )
        )

        p.need(update.rowcount == 1, "State transition failed")

        db.execute(
            "INSERT INTO effects VALUES(?,?,?,?)",
            (
                approval["mission"], action,
                p.canon(effect), compensates
            )
        )

        if deadline is not None:
            p.need(
                time.monotonic() < deadline,
                "Deadline exceeded before commit"
            )

        return {
            "status": "COMMITTED",
            "effect": effect,
        }
