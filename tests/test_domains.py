import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api import app


class TestDomains(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "test #1.db"
        self.enterContext(patch("src.domains.DB_PATH", self.path))
        self.client = self.enterContext(TestClient(app))

    def test_no_database_yet(self):
        response = self.client.get("/api/domains")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
        self.assertFalse(self.path.exists())

    def test_no_scans_table(self):
        self.path.touch()
        self.assertEqual(self.client.get("/api/domains").json(), [])
        self.assertEqual(self.path.stat().st_size, 0)

    def test_domain_counts_and_latest_first(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE scans (hostname TEXT, scan_time TEXT)")
            db.executemany("INSERT INTO scans VALUES (?, ?)", [
                ("app.example", "2026-01-01 13:00:00"),
                ("b.example", "2026-01-02 12:00:00"),
                ("a.example", "2026-01-02 12:00:00"),
                ("app.example", "2026-01-03 11:00:00"),
                ("  ", "2026-01-04 12:00:00"),
            ])
            db.commit()
        before = self.path.read_bytes()
        response = self.client.get("/api/domains")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.json(), [
            {"hostname": "app.example", "count": 2},
            {"hostname": "a.example", "count": 1},
            {"hostname": "b.example", "count": 1},
        ])
        self.assertEqual(self.path.read_bytes(), before)

    def test_unreadable_database(self):
        self.path.write_bytes(b"Invalid SQLite database")
        response = self.client.get("/api/domains")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(str(self.path), response.text)
