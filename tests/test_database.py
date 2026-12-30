import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from src.database import initialize_database, save_scan
from src.history import get_scan_history, get_risk_summary


class TestDatabase(unittest.TestCase):

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "test.db"
        initialize_database(self.db)

    def add_scan(self, host="example.com", group="X25519MLKEM768",
                 risk="Hybrid post-quantum"):
        return save_scan(
            host, "TLSv1.3", "ECC", 256, "Vulnerable",
            group, risk, db_path=self.db
        )

    def test_upgrade_indexes_existing_history_without_reordering_ties(self):
        ids = [self.add_scan() for _ in range(3)]
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("DROP INDEX scans_by_host_time")
            db.execute("UPDATE scans SET scan_time = '2026-01-01 00:00:00'")
            db.commit()
        initialize_database(self.db)
        initialize_database(self.db)
        with closing(sqlite3.connect(self.db)) as db:
            columns = db.execute("PRAGMA index_xinfo(scans_by_host_time)").fetchall()
            self.assertEqual([(row[2], row[3]) for row in columns if row[5]],
                             [("hostname", 0), ("scan_time", 1), ("id", 1)])
        rows = get_scan_history("example.com", self.db)
        self.assertEqual([row[0] for row in rows], ids[::-1])

    def test_empty_database(self):
        self.assertEqual(get_scan_history("example.com", self.db), [])

    def test_saved_scan(self):
        scan_id = self.add_scan()
        row = get_scan_history("example.com", self.db)[0]

        self.assertEqual(row[0], scan_id)
        self.assertTrue(row[1])
        self.assertEqual(row[2:], (
            "Vulnerable", "X25519MLKEM768", "Hybrid post-quantum"
        ))

    def test_filter_by_domain(self):
        self.add_scan()
        self.add_scan("other.test")
        rows = get_scan_history("example.com", self.db)
        self.assertEqual(len(rows), 1)

    def test_newest_first(self):
        first = self.add_scan()
        second = self.add_scan()
        rows = get_scan_history("example.com", self.db)
        self.assertEqual([row[0] for row in rows], [second, first])

    def test_matching_scans(self):
        self.add_scan()
        self.add_scan()
        summary = get_risk_summary("example.com", self.db)

        self.assertEqual(summary, [
            ("Vulnerable", "X25519MLKEM768", "Hybrid post-quantum", 2)
        ])

    def test_different_configurations(self):
        self.add_scan()
        self.add_scan(group="X25519", risk="Quantum-vulnerable")
        summary = get_risk_summary("example.com", self.db)
        self.assertEqual(len(summary), 2)

    def test_missing_key_exchange(self):
        self.add_scan(group=None, risk=None)
        row = get_scan_history("example.com", self.db)[0]
        self.assertEqual(row[2:], ("Vulnerable", None, None))

    def test_reinitializing_keeps_history(self):
        self.add_scan()
        initialize_database(self.db)
        self.assertEqual(len(get_scan_history("example.com", self.db)), 1)


if __name__ == "__main__":
    unittest.main()