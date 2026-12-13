import unittest

from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api import app
from src.database import initialize_database, save_scan
from src.expiration import expiration_info
from src.history import get_detailed_scan_history


# Fixed reference time for repeatable tests

NOW = datetime(2026, 12, 13, tzinfo=UTC)


class TestExpiration(unittest.TestCase):

    def test_bad_dates(self):

        for value in [
            None,
            "",
            "invalid",
            "2026-12-14T00:00:00",
        ]:

            with self.subTest(value=value):

                self.assertEqual(
                    expiration_info(value, NOW),
                    (None, "Unknown"),
                )

    def test_expired(self):

        self.assertEqual(
            expiration_info(
                "2026-12-12T23:59:59Z",
                NOW,
            ),
            (0, "Expired"),
        )

        self.assertEqual(
            expiration_info(NOW.isoformat(), NOW),
            (0, "Expired"),
        )

    def test_last_day(self):

        self.assertEqual(
            expiration_info(
                "2026-12-13T23:59:59Z",
                NOW,
            ),
            (0, "Under 24 hours"),
        )

        self.assertEqual(
            expiration_info(
                "2026-12-14T00:00:00Z",
                NOW,
            ),
            (1, "Expiring soon"),
        )

    def test_warning_boundary(self):

        cutoff = NOW + timedelta(days=30)

        later = cutoff + timedelta(seconds=1)

        self.assertEqual(
            expiration_info(cutoff.isoformat(), NOW),
            (30, "Expiring soon"),
        )

        self.assertEqual(
            expiration_info(later.isoformat(), NOW),
            (30, "Outside warning window"),
        )

    def test_time_zone_offset(self):

        expiry = "2026-12-13T19:00:00-05:00"

        self.assertEqual(
            expiration_info(expiry, NOW),
            (1, "Expiring soon"),
        )


class TestHistoryAPI(unittest.TestCase):

    def setUp(self):

        folder = TemporaryDirectory()

        self.addCleanup(folder.cleanup)

        self.db = Path(folder.name) / "test.db"

        initialize_database(self.db)

        lookup = partial(
            get_detailed_scan_history,
            db_path=self.db,
        )

        self.lookup = self.enterContext(
            patch(
                "src.api.get_detailed_scan_history",
                wraps=lookup,
            )
        )

        # Control the application clock during tests

        self.clock = self.enterContext(
            patch("src.api.datetime")
        )

        self.clock.now.return_value = NOW

        self.client = self.enterContext(
            TestClient(app)
        )

    def history(self, host="example.org"):

        return self.client.get(
            "/api/history",
            params={"hostname": host},
        )

    def add_scan(self, host="example.org", **metadata):

        return save_scan(
            host,
            "TLSv1.3",
            "ECC",
            256,
            "Vulnerable",
            "X25519MLKEM768",
            "Hybrid post-quantum",
            db_path=self.db,
            **metadata,
        )

    def test_missing_hostname(self):

        response = self.client.get("/api/history")

        self.assertEqual(response.status_code, 422)

        self.lookup.assert_not_called()

    def test_invalid_hostname(self):

        for host in [
            "hello world",
            "example..com",
            "-example.com",
        ]:

            with self.subTest(host=host):

                self.assertEqual(
                    self.history(host).status_code,
                    422,
                )

        self.lookup.assert_not_called()

    def test_empty_history(self):

        response = self.history()

        self.assertEqual(response.status_code, 200)

        self.lookup.assert_called_once_with("example.org")

        self.assertEqual(
            response.json(),
            {
                "hostname": "example.org",
                "count": 0,
                "scans": [],
            },
        )

    def test_certificate_metadata(self):

        metadata = {
            "curve": "secp256r1",
            "signature_algorithm": "ECDSA_WITH_SHA256",
            "issuer": "CN=QuantumReady Test CA",
            "not_valid_before_utc": "2026-01-01T00:00:00+00:00",
            "not_valid_after_utc": "2027-01-01T00:00:00+00:00",
        }

        scan_id = self.add_scan(**metadata)

        response = self.history()

        self.assertEqual(response.status_code, 200)

        scan = response.json()["scans"][0]

        self.assertTrue(scan["scan_time"])

        self.assertEqual(
            scan,
            {
                "id": scan_id,
                "scan_time": scan["scan_time"],
                "certificate_risk": "Vulnerable",
                "key_exchange": "X25519MLKEM768",
                "key_exchange_risk": "Hybrid post-quantum",
                "tls_version": "TLSv1.3",
                "public_key": "ECC",
                "key_size": 256,
                "days_remaining": 19,
                "expiration_status": "Expiring soon",
                **metadata,
            },
        )

    def test_older_scan(self):

        self.add_scan()

        scan = self.history().json()["scans"][0]

        self.assertEqual(scan["public_key"], "ECC")

        self.assertIsNone(scan["days_remaining"])

        self.assertEqual(
            scan["expiration_status"],
            "Unknown",
        )

        for field in (
            "curve",
            "signature_algorithm",
            "issuer",
            "not_valid_before_utc",
            "not_valid_after_utc",
        ):

            self.assertIsNone(scan[field])

    def test_expiration_changes_without_a_new_scan(self):

        self.add_scan(
            not_valid_after_utc="2026-12-13T06:00:00Z"
        )

        first = self.history().json()["scans"][0]

        self.clock.now.return_value = (
            NOW + timedelta(hours=7)
        )

        later = self.history().json()["scans"][0]

        self.assertEqual(first["id"], later["id"])

        self.assertEqual(
            first["expiration_status"],
            "Under 24 hours",
        )

        self.assertEqual(
            later["expiration_status"],
            "Expired",
        )

    def test_filter_and_order(self):

        first = self.add_scan()

        self.add_scan("other.test")

        second = self.add_scan(
            issuer="CN=New CA"
        )

        data = self.history().json()

        self.assertEqual(data["count"], 2)

        self.assertEqual(
            [row["id"] for row in data["scans"]],
            [second, first],
        )

    def test_docs_and_schema(self):

        docs = self.client.get("/docs")

        self.assertEqual(docs.status_code, 200)

        self.assertIn("color-scheme: dark", docs.text)

        schema = self.client.get(
            "/openapi.json"
        ).json()

        fields = schema["components"]["schemas"][
            "SavedScan"
        ]["properties"]

        self.assertIn("issuer", fields)

        self.assertIn("not_valid_after_utc", fields)

        self.assertIn("days_remaining", fields)

        self.assertIn("expiration_status", fields)