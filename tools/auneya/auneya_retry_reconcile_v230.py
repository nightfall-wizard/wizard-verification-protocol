"""Persistent bounded retries and effect reconciliation."""

import auneya_proof_v20 as p
import auneya_action_auth_v221 as auth
import auneya_task_store_v223 as store
import auneya_isolated_action_v224 as execution

VERSION = "2.30.0"
MAX_ATTEMPTS = 3


def reserve(path, mission, action):

    with store.transaction(path) as db:

        row = db.execute(
            """
            SELECT count FROM attempts
            WHERE mission=? AND action=?
            """,
            (mission, action)
        ).fetchone()

        count = 0 if row is None else row[0]

        p.need(
            type(count) is int
            and 0 <= count < MAX_ATTEMPTS,
            "Persistent retry budget exhausted"
        )

        db.execute(
            """
            INSERT INTO attempts VALUES(?,?,1)
            ON CONFLICT(mission,action)
            DO UPDATE SET count=count+1
            """,
            (mission, action)
        )

        return count + 1


def attempt(path, context, action):

    approved = auth.check(context, action)

    prior = store.lookup(
        path, approved["mission"], action
    )

    if prior is not None:
        return store.execute(
            path, context, action
        )

    reserve(path, approved["mission"], action)

    return execution.execute(
        path, context, action
    )


def reconcile(path, mission, action, expected_effect):

    effect = store.lookup(path, mission, action)

    if effect is None:
        return {
            "status": "INDETERMINATE",
            "retry_authorized": False
        }

    p.need(
        effect["mission"] == mission
        and effect["action"] == action
        and store.effect_id(effect) == p.hash_field(expected_effect),
        "Reconciliation commitment mismatch"
    )

    return {
        "status": "LOCAL_EFFECT_RECONCILED",
        "effect": effect,
        "retry_authorized": False,
    }
