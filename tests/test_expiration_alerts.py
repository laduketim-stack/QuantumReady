import sqlite3
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.database import initialize_database
from tools import expiration_alerts as alerts

NOW = datetime(2026, 12, 1, tzinfo=UTC)


class TestExpirationAlerts(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test #1.db"
        initialize_database(self.path)

    def insert(self, host, expiry, scanned="2026-11-01 00:00:00"):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("""
                INSERT INTO scans(hostname, not_valid_after_utc, scan_time)
                VALUES (?, ?, ?)
            """, (host, expiry, scanned))
            db.commit()

    def test_boundaries_and_unknown(self):
        for days in (0, 0.5, 1, 30, 31):
            self.insert(f"day{days}.test", (NOW + timedelta(days=days)).isoformat())
        self.insert("bad.test", "invalid")
        self.insert("absent.test", None)
        before = self.path.read_bytes()
        text = alerts.report(self.path, NOW)
        self.assertIn("Expired", text)
        self.assertIn("Under 24 hours", text)
        self.assertIn("1 full day left", text)
        self.assertIn("30 full days left", text)
        self.assertNotIn("day31.test", text)
        self.assertEqual(text.count("Unknown expiration"), 2)
        self.assertEqual(before, self.path.read_bytes())

    def test_latest_timestamp_then_id(self):
        self.insert("renewed.test", NOW.isoformat())
        self.insert("renewed.test", (NOW + timedelta(days=50)).isoformat())
        self.insert("renewed.test", None, "2026-10-01 00:00:00")
        self.assertIn("No expiration alerts", alerts.report(self.path, NOW))
        self.insert("renewed.test", None)
        self.assertIn("scan #4", alerts.report(self.path, NOW))

    def test_legacy_without_migration(self):
        self.path.unlink()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TABLE scans AS SELECT 1 id, 'old.test' hostname, 1 scan_time")
        before = self.path.read_bytes()
        self.assertIn("Unknown expiration", alerts.report(self.path, NOW))
        self.assertEqual(before, self.path.read_bytes())

    def test_one_shot_empty(self):
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(alerts.main(["--database", str(self.path)]), 0)
        self.assertIn("No saved scans", output.getvalue())

    def test_missing_database_is_not_created(self):
        self.path.unlink()
        with redirect_stderr(StringIO()):
            self.assertEqual(alerts.main(["--database", str(self.path)]), 1)
        self.assertFalse(self.path.exists())

    def test_watch_recalculates_and_suppresses_duplicates(self):
        self.insert("portal.test", (NOW + timedelta(hours=1)).isoformat())
        with (
            patch.object(alerts, "datetime") as clock,
            patch.object(alerts.time, "sleep", side_effect=[None, None, KeyboardInterrupt]),
            redirect_stdout(StringIO()) as output,
        ):
            clock.now.side_effect = [NOW, NOW, NOW + timedelta(hours=1)]
            self.assertEqual(alerts.main(["--database", str(self.path), "--watch", "60"]), 0)
        self.assertEqual(output.getvalue().count("Under 24 hours"), 1)
        self.assertIn("Expired", output.getvalue())

    def test_invalid_interval(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            alerts.main(["--watch", "0"])
        self.assertEqual(error.exception.code, 2)
