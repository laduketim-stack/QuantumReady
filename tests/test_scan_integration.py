"""Offline TLS, scanner, SQLite migration and FastAPI integration tests."""

import io
import socket
import sqlite3
import ssl
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stdout
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from src import api, scanner
from src.history import get_detailed_scan_history


HOST = "portal.example"
GROUP = "X25519MLKEM768"


def tls_contexts(folder, start, end):
    """Trust one temporary certificate while keeping hostname checks enabled."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOST)])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start)
        .not_valid_after(end)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(HOST)]), False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
        .sign(key, hashes.SHA256())
    )
    pem = serialization.Encoding.PEM
    cert_path = folder / "certificate.pem"
    key_path = folder / "private.pem"
    cert_path.write_bytes(cert.public_bytes(pem))
    key_path.write_bytes(key.private_bytes(
        pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ))
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(cert_path, key_path)
    client = ssl.create_default_context(cafile=str(cert_path))
    return server, client


def serve_one(context, sock):
    """Complete one local TLS handshake and report the negotiated version."""
    try:
        with context.wrap_socket(sock, server_side=True) as tls:
            return tls.version()
    except ssl.SSLError:
        # A client that rejects the hostname can send a TLS alert.
        return None


class TestScanIntegration(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.db = folder / "history.db"
        self.now = datetime.now(UTC).replace(microsecond=0)
        self.start = self.now - timedelta(days=1)
        self.end = self.now + timedelta(days=19, hours=4)
        self.server, self.client = tls_contexts(folder, self.start, self.end)

    def run_scan(self, hostname=HOST, *, probe_error=None):
        # A socket pair carries real TLS traffic without DNS or a listening port.
        local, peer = socket.socketpair()
        local.settimeout(5)
        peer.settimeout(5)
        log = io.StringIO()
        with local, peer, ThreadPoolExecutor(max_workers=1) as pool:
            handshake = pool.submit(serve_one, self.server, peer)
            with (
                patch.object(socket, "create_connection", return_value=local) as connect,
                patch.object(ssl, "create_default_context", return_value=self.client),
                patch.object(
                    scanner.key_exchange, "get_key_exchange",
                    return_value=GROUP, side_effect=probe_error,
                ) as probe,
                redirect_stdout(log),
            ):
                scan_id = scanner.scan(hostname, db_path=self.db)
            self.version = handshake.result(timeout=6)

        self.output = log.getvalue()
        connect.assert_called_once_with((hostname, 443), timeout=10)
        if hostname == HOST:
            self.assertIsNotNone(self.version, self.output)
            self.assertIsNotNone(scan_id, self.output)
            probe.assert_called_once_with(HOST)
        else:
            probe.assert_not_called()
        return scan_id

    def history(self, when):
        # Keep the real query and HTTP response validation. Redirect only
        # the database path and freeze the API clock for deterministic checks.
        lookup = partial(get_detailed_scan_history, db_path=self.db)
        with (
            patch.object(api, "get_detailed_scan_history", new=lookup),
            patch.object(api, "datetime") as clock,
            TestClient(api.app) as client,
        ):
            clock.now.return_value = when
            response = client.get("/api/history", params={"hostname": HOST})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_scan_migrates_history_and_expiration_updates(self):
        # Reproduce the original nine-column schema before running the scanner.
        with closing(sqlite3.connect(self.db)) as connection:
            connection.execute("""
                CREATE TABLE scans (
                    id INTEGER PRIMARY KEY, hostname TEXT NOT NULL,
                    scan_time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    tls_version TEXT, public_key TEXT, key_size INTEGER,
                    certificate_risk TEXT, key_exchange TEXT, key_exchange_risk TEXT
                )
            """)
            connection.execute("""
                INSERT INTO scans (hostname, scan_time, public_key, key_size)
                VALUES (?, '2000-01-01 00:00:00', 'RSA', 2048)
            """, (HOST,))
            connection.commit()

        scan_id = self.run_scan()
        data = self.history(self.now)
        self.assertEqual(data["hostname"], HOST)
        self.assertEqual(data["count"], 2)
        new, old = data["scans"]
        self.assertEqual(old["id"], 1)
        self.assertEqual(old["public_key"], "RSA")
        self.assertIsNone(old["issuer"])
        self.assertIsNone(old["days_remaining"])
        self.assertEqual(old["expiration_status"], "Unknown")
        self.assertTrue(new["scan_time"])
        self.assertEqual(new, {
            "id": scan_id,
            "scan_time": new["scan_time"],
            "tls_version": self.version,
            "public_key": "ECC",
            "key_size": 256,
            "certificate_risk": "Vulnerable",
            "curve": "secp256r1",
            "signature_algorithm": "ECDSA_WITH_SHA256",
            "issuer": f"CN={HOST}",
            "not_valid_before_utc": self.start.isoformat(),
            "not_valid_after_utc": self.end.isoformat(),
            "key_exchange": GROUP,
            "key_exchange_risk": "Hybrid post-quantum",
            "days_remaining": 19,
            "expiration_status": "Expiring soon",
        })

        for when, status in (
            (self.end - timedelta(hours=1), "Under 24 hours"),
            (self.end, "Expired"),
        ):
            with self.subTest(status=status):
                later = self.history(when)
                self.assertEqual(later["count"], 2)
                self.assertEqual(later["scans"][0], {
                    **new, "days_remaining": 0, "expiration_status": status,
                })

    def test_failed_probe_keeps_certificate_in_history(self):
        failure = scanner.key_exchange.KeyExchangeError("Simulated probe failure")
        scan_id = self.run_scan(probe_error=failure)
        data = self.history(self.now)
        self.assertEqual(data["count"], 1)
        record = data["scans"][0]
        self.assertEqual(record["id"], scan_id)
        self.assertEqual(record["issuer"], f"CN={HOST}")
        self.assertEqual(record["days_remaining"], 19)
        self.assertIsNone(record["key_exchange"])
        self.assertIsNone(record["key_exchange_risk"])

    def test_wrong_hostname_rejected_before_save(self):
        self.assertIsNone(self.run_scan("other.example"))
        self.assertIn("TLS error:", self.output)
        self.assertFalse(self.db.exists())


if __name__ == "__main__":
    unittest.main()
