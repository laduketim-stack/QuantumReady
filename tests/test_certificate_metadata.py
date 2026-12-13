import sqlite3
import unittest

from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import NameOID

from src.certificate_metadata import extract_certificate_metadata
from src.database import initialize_database, save_scan


def make_certificate(public_key):

    signer = ec.generate_private_key(ec.SECP256R1())

    return (
        x509.CertificateBuilder()

        .subject_name(
            x509.Name([
                x509.NameAttribute(
                    NameOID.COMMON_NAME,
                    "example.test",
                )
            ])
        )

        .issuer_name(
            x509.Name([
                x509.NameAttribute(
                    NameOID.COMMON_NAME,
                    "QuantumReady Test CA",
                )
            ])
        )

        .public_key(public_key)

        .serial_number(1)

        .not_valid_before(
            datetime(2026, 1, 1, tzinfo=UTC)
        )

        .not_valid_after(
            datetime(2027, 1, 1, tzinfo=UTC)
        )

        .sign(signer, hashes.SHA256())
    )


class TestCertificateMetadata(unittest.TestCase):

    def setUp(self):

        key = ec.generate_private_key(ec.SECP384R1())

        self.data = extract_certificate_metadata(
            make_certificate(key.public_key())
        )

    def test_curve(self):

        self.assertEqual(
            self.data["curve"],
            "secp384r1",
        )

    def test_issuer(self):

        self.assertEqual(
            self.data["issuer"],
            "CN=QuantumReady Test CA",
        )

    def test_utc_dates(self):

        self.assertEqual(
            self.data["not_valid_before_utc"],
            "2026-01-01T00:00:00+00:00",
        )

        self.assertEqual(
            self.data["not_valid_after_utc"],
            "2027-01-01T00:00:00+00:00",
        )

    def test_rsa_key_with_ecdsa_signature(self):

        key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        data = extract_certificate_metadata(
            make_certificate(key.public_key())
        )

        self.assertIsNone(data["curve"])

        self.assertEqual(
            data["signature_algorithm"],
            "ECDSA_WITH_SHA256",
        )

    def test_database_round_trip(self):

        with TemporaryDirectory() as folder:

            path = Path(folder) / "test.db"

            initialize_database(path)

            scan_id = save_scan(
                hostname="example.test",
                tls_version="TLSv1.3",
                public_key="ECC",
                key_size=384,
                certificate_risk="Vulnerable",
                key_exchange=None,
                key_exchange_risk=None,
                db_path=path,
                **self.data,
            )

            with closing(sqlite3.connect(path)) as conn:

                conn.row_factory = sqlite3.Row

                row = conn.execute("""
                    SELECT
                        curve,
                        signature_algorithm,
                        issuer,
                        not_valid_before_utc,
                        not_valid_after_utc
                    FROM scans
                    WHERE id = ?
                """, (scan_id,)).fetchone()

            self.assertEqual(
                dict(row),
                self.data,
            )