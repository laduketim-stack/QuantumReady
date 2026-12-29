import sqlite3
import unittest

from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric import ec

from src import scanner
from tests.test_certificate_metadata import make_certificate


class TestScanner(unittest.TestCase):

    def setUp(self):

        # Create a temporary database directory

        folder = TemporaryDirectory()

        self.addCleanup(folder.cleanup)

        self.path = Path(folder.name) / "test.db"

        # Generate a local testing certificate

        key = ec.generate_private_key(
            ec.SECP384R1()
        )

        cert = make_certificate(key.public_key())

        # Suppress scanner terminal output during tests

        self.enterContext(
            patch("builtins.print")
        )

        # Simulate certificate retrieval

        self.read = self.enterContext(
            patch.object(
                scanner,
                "read_certificate",
            )
        )

        self.read.return_value = (
            cert,
            "TLSv1.3",
            None,
        )

        # Simulate key exchange retrieval

        self.exchange = self.enterContext(
            patch.object(
                scanner.key_exchange,
                "get_key_exchange",
            )
        )

        self.exchange.return_value = "X25519MLKEM768"

        self.enterContext(
            patch.object(
                scanner.key_exchange,
                "classify_key_exchange",
                return_value="Hybrid post-quantum",
            )
        )

    def test_dashboard_timeout_has_no_private_details(self):
        self.read.side_effect = TimeoutError("private.test")
        with patch("builtins.print") as output, self.assertLogs(scanner.logger) as logs:
            result = scanner.scan("private.test", db_path=self.path, verbose=False)
        self.assertIsNone(result)
        output.assert_not_called()
        self.assertEqual(logs.records[0].getMessage(), "Assessment event: timeout")

    def test_dashboard_partial_result_hides_certificate(self):
        self.exchange.side_effect = scanner.key_exchange.KeyExchangeError("private.test")
        with patch("builtins.print") as output, self.assertLogs(scanner.logger) as logs:
            result = scanner.scan("private.test", db_path=self.path, verbose=False)
        self.assertIsNotNone(result)
        output.assert_not_called()
        self.assertEqual(logs.records[0].getMessage(), "Assessment event: exchange_unavailable")

    def saved_row(self):

        scan_id = scanner.scan(
            "example.test",
            db_path=self.path,
        )

        self.assertIsNotNone(scan_id)

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            conn.row_factory = sqlite3.Row

            return conn.execute(
                "SELECT * FROM scans WHERE id = ?",
                (scan_id,),
            ).fetchone()

    def test_metadata_saved(self):

        row = self.saved_row()

        self.assertEqual(
            row["curve"],
            "secp384r1",
        )

        self.assertEqual(
            row["signature_algorithm"],
            "ECDSA_WITH_SHA256",
        )

        self.assertEqual(
            row["issuer"],
            "CN=QuantumReady Test CA",
        )

        self.assertEqual(
            row["not_valid_before_utc"],
            "2026-01-01T00:00:00+00:00",
        )

        self.assertEqual(
            row["not_valid_after_utc"],
            "2027-01-01T00:00:00+00:00",
        )

        self.assertEqual(
            row["key_exchange"],
            "X25519MLKEM768",
        )

    def test_exchange_failure_preserves_certificate(self):

        self.exchange.side_effect = (
            scanner.key_exchange.KeyExchangeError(
                "Test failure"
            )
        )

        row = self.saved_row()

        self.assertEqual(
            row["issuer"],
            "CN=QuantumReady Test CA",
        )

        self.assertIsNone(row["key_exchange"])

        self.assertIsNone(row["key_exchange_risk"])

    def test_timeout_skips_save(self):

        self.read.side_effect = TimeoutError()

        self.assertIsNone(
            scanner.scan(
                "example.test",
                db_path=self.path,
            )
        )

        self.exchange.assert_not_called()

        self.assertFalse(self.path.exists())