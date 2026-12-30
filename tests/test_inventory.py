"""Exercise the inventory API with disposable on-disk databases."""

import sqlite3
import unittest
from contextlib import closing
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api import app
from src.database import initialize_database, save_scan
from src.history import get_detailed_scan_history


NOW = datetime(2026, 12, 20, 12, tzinfo=UTC)


class TestInventory(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "private #1.db"
        self.enterContext(patch("src.api.DB_PATH", self.path))
        self.clock = self.enterContext(patch("src.api.datetime"))
        self.clock.now.return_value = NOW
        self.scanner = self.enterContext(patch("src.assessments.scanner.scan"))
        self.addCleanup(self.scanner.assert_not_called)
        self.client = self.enterContext(TestClient(app))

    def inventory(self, status=200):
        response = self.client.get("/api/inventory")
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        return response.json()

    def test_empty_states_do_not_create_or_initialize_storage(self):
        empty = {"count": 0, "domains": []}
        self.assertEqual(self.inventory(), empty)
        self.assertEqual(get_detailed_scan_history("missing.test", self.path), [])
        self.assertFalse(self.path.exists())
        self.path.touch()
        self.assertEqual(self.inventory(), empty)
        self.assertEqual(self.path.stat().st_size, 0)
        initialize_database(self.path)
        self.assertEqual(self.inventory(), empty)

    def test_latest_and_counts_match_history(self):
        initialize_database(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            db.executemany(
                "INSERT INTO scans (hostname, scan_time, key_exchange) VALUES (?, ?, ?)",
                [
                    ("a.test", "2026-12-19 12:00:00", "X25519"),
                    ("b.test", "2026-12-19 12:00:00", "X25519"),
                    ("a.test", "2026-12-19 12:00:00", None),
                    ("a.test", "2026-12-17 12:00:00", "X25519"),
                    ("  ", "2026-12-20 12:00:00", None),
                ],
            )
            db.commit()
        before = self.path.read_bytes()
        data = self.inventory()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(data["count"], 2)
        a, b = data["domains"]
        self.assertEqual((a["hostname"], a["scan_count"], a["latest"]["id"]), ("a.test", 3, 3))
        self.assertEqual((b["hostname"], b["scan_count"], b["latest"]["id"]), ("b.test", 1, 2))
        self.assertIsNone(a["latest"]["key_exchange"])
        lookup = partial(get_detailed_scan_history, db_path=self.path)
        with patch("src.api.get_detailed_scan_history", lookup):
            history = self.client.get("/api/history?hostname=a.test").json()
        self.assertEqual(a["latest"], history["scans"][0])

    def test_expiration_recomputed_for_each_lookup(self):
        initialize_database(self.path)
        save_scan(
            "test.example", "TLSv1.3", "ECC", 256, "Vulnerable",
            "X25519MLKEM768", "Hybrid post-quantum", db_path=self.path,
            issuer="CN=Example", not_valid_after_utc="2026-12-21T14:00:00+02:00",
        )
        latest = self.inventory()["domains"][0]["latest"]
        self.assertEqual(latest["issuer"], "CN=Example")
        self.assertEqual(latest["expiration_status"], "Expiring soon")
        self.assertEqual(latest["days_remaining"], 1)
        self.clock.now.return_value = NOW + timedelta(days=1)
        expired = self.inventory()["domains"][0]["latest"]
        self.assertEqual(expired["expiration_status"], "Expired")
        self.assertEqual(expired["days_remaining"], 0)

    def test_legacy_table_without_metadata_stays_unchanged(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE scans (id INTEGER PRIMARY KEY, hostname TEXT, scan_time TEXT)")
            db.execute("INSERT INTO scans VALUES (1, 'old.test', '2026-10-01 12:00:00')")
            db.commit()
        before = self.path.read_bytes()
        latest = self.inventory()["domains"][0]["latest"]
        lookup = partial(get_detailed_scan_history, db_path=self.path)
        with patch("src.api.get_detailed_scan_history", lookup):
            history = self.client.get("/api/history?hostname=old.test").json()
        self.assertEqual(history["scans"], [latest])
        self.assertIsNone(latest["issuer"])
        self.assertIsNone(latest["days_remaining"])
        self.assertEqual(latest["expiration_status"], "Unknown")
        self.assertEqual(self.path.read_bytes(), before)

    def test_corrupt_database_returns_generic_error(self):
        self.path.write_bytes(b"Not a database")
        with self.assertLogs("src.api") as logs:
            self.assertEqual(self.inventory(503), {"detail": "Saved inventory is unavailable."})
        self.assertNotIn(str(self.path), str(logs.output))

    def test_inventory_does_not_query_history_per_domain(self):
        initialize_database(self.path)
        with closing(sqlite3.connect(self.path)) as db:
            db.executemany("INSERT INTO scans (hostname) VALUES (?)",
                           [(f"host{i}.test",) for i in range(30)])
            db.commit()
        queries = []
        connect = sqlite3.connect

        def traced_connect(*args, **kwargs):
            connection = connect(*args, **kwargs)
            connection.set_trace_callback(queries.append)
            return connection

        with patch("src.history.sqlite3.connect", traced_connect):
            self.assertEqual(self.inventory()["count"], 30)
        self.assertLessEqual(len(queries), 2)
