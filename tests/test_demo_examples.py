import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from src.database import initialize_database
from src.expiration import expiration_info
from src.history import get_detailed_scan_history
from src.inventory import latest_scans
from tools.demo import seed_examples


class DemoExamples(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "demo.db"
        initialize_database(self.path)
        self.now = datetime(2026, 12, 30, 12, tzinfo=UTC)

    def test_fictional_domains_cover_filters_and_pagination(self):
        seed_examples(self.path, self.now)
        rows = latest_scans(self.path)
        self.assertEqual({
            row["hostname"]: expiration_info(row["not_valid_after_utc"], self.now)[1]
            for row in rows
        }, {
            "expired.example": "Expired", "unknown.example": "Unknown",
            "later.example": "Outside warning window", "soon.example": "Expiring soon",
        })
        scans = get_detailed_scan_history("soon.example", self.path)
        self.assertEqual(len(scans), 26)
        self.assertEqual([row["key_exchange"] for row in scans],
                         ["X25519MLKEM768"] * 10 + ["X25519"] * 16)
        self.assertTrue(all("Fictional" in row["issuer"] for row in rows))

    def test_never_appends_to_existing_records(self):
        seed_examples(self.path, self.now)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            seed_examples(self.path, self.now)
        self.assertEqual(self.path.read_bytes(), before)
