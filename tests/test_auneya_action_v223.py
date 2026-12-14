import copy
import unittest
import tempfile
import time
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1] / "tools/auneya")
)

from auneya_action_fixture import *

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import auneya_task_store_v223 as m


class PersistentTaskTests(Fixture):

    def test_restart_and_duplicate_effect(self):
        db = self.database()

        first = m.execute(db, self.context, "action")
        second = m.execute(db, self.context, "action")

        self.assertEqual(first["status"], "COMMITTED")
        self.assertEqual(second["status"], "ALREADY_COMMITTED")
        self.assertEqual(first["effect"], second["effect"])
        self.assertEqual(m.current(db)["value"], 1)

    def test_atomic_failure(self):
        db = self.database()

        with sqlite3.connect(str(db)) as connection:
            connection.executescript("""
                CREATE TRIGGER injected_failure
                BEFORE INSERT ON effects
                BEGIN
                    SELECT RAISE(ABORT,'injected failure');
                END;
            """)

        with self.assertRaises(sqlite3.Error):
            m.execute(db, self.context, "action")

        self.assertEqual(m.current(db)["value"], 0)

    def test_concurrent_replay(self):
        db = self.database()

        with ThreadPoolExecutor(2) as pool:
            result = list(pool.map(
                lambda _: m.execute(
                    db, self.context, "action"
                )["status"],
                range(2)
            ))

        self.assertEqual(
            sorted(result),
            ["ALREADY_COMMITTED", "COMMITTED"]
        )

        self.assertEqual(m.current(db)["value"], 1)
