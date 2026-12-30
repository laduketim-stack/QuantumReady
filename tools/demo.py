"""Run from the QuantumReady root with the project virtual environment active.

Use the existing Vite server. This process serves only a disposable local
assessment lab on the normal API port. Ctrl+C ends the lab.
"""
import argparse
import os
import sqlite3
import shutil
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


HOST = "portal.test"


def make_identity(folder):
    now = datetime.now(UTC)
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOST)])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=19, hours=12))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(HOST)]), False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
        .sign(key, hashes.SHA256())
    )
    pem = serialization.Encoding.PEM
    public = folder / "portal.pem"
    private = folder / "key.pem"
    public.write_bytes(cert.public_bytes(pem))
    private.write_bytes(key.private_bytes(
        pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(public, private)
    return context, public


class Handshake(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(5)
        try:
            with self.server.context.wrap_socket(self.request, server_side=True) as tls:
                # The scanner only needs the handshake. Send a clean TLS shutdown.
                tls.unwrap().close()
        except OSError:
            # Some clients close immediately after reading the certificate.
            pass


def configure_lab(scanner, address, public, openssl):
    # Redirect only the scanner's module bindings. All other sockets, TLS
    # contexts and subprocess calls (including Uvicorn's) stay unchanged.
    def connect(destination, timeout):
        if destination != (HOST, 443):
            raise OSError("Local lab target only")
        return socket.create_connection(address, timeout=timeout)

    def run_local(command, **options):
        args = list(command)
        if args[:2] != [str(openssl), "s_client"] or args.count("-connect") != 1:
            raise OSError("Unexpected local TLS command")
        index = args.index("-connect") + 1
        if args[index] != HOST + ":443":
            raise OSError("Local lab target only")
        args[index] = f"127.0.0.1:{address[1]}"
        args[args.index("-CAfile") + 1] = str(public)
        return subprocess.run(args, **options)

    scanner.socket = SimpleNamespace(create_connection=connect, gaierror=socket.gaierror)
    scanner.ssl = SimpleNamespace(
        SSLError=ssl.SSLError,
        create_default_context=lambda: ssl.create_default_context(cafile=str(public)),
    )
    scanner.key_exchange.OPENSSL = openssl
    scanner.key_exchange.subprocess = SimpleNamespace(
        run=run_local, TimeoutExpired=subprocess.TimeoutExpired,
        CalledProcessError=subprocess.CalledProcessError,
    )


def seed_examples(path, now):
    """Populate only the demo's new, empty database with clearly fictional records."""
    examples = [
        ("expired.example", -1, 1),
        ("unknown.example", None, 1),
        ("later.example", 90, 1),
        ("soon.example", 7, 26),
    ]
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM scans LIMIT 1").fetchone():
            raise ValueError("Demo examples require empty history.")
        for hostname, days, count in examples:
            expiry = (now + timedelta(days=days)).isoformat() if days is not None else None
            for age in reversed(range(count)):
                # Record the expired certificate while it was still valid.
                timestamp = now - timedelta(days=age + (2 if days == -1 else 0), minutes=5)
                hybrid = age < 10 and hostname != "expired.example"
                group = "X25519MLKEM768" if hybrid else "X25519"
                risk = "Hybrid post-quantum" if hybrid else "Quantum-vulnerable"
                if days is None:
                    group = risk = None
                db.execute("""
                    INSERT INTO scans (
                        hostname, scan_time, tls_version, public_key, key_size,
                        certificate_risk, key_exchange, key_exchange_risk, issuer,
                        not_valid_after_utc
                    ) VALUES (?, ?, 'TLSv1.3', 'ECC', 256, 'Vulnerable', ?, ?,
                              'CN=Fictional demo issuer', ?)
                """, (hostname, timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                      group, risk, expiry))
        db.commit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--examples", action="store_true",
                        help="start with four fictional domains in the temporary database")
    args = parser.parse_args()
    root = Path.cwd()
    if not (root / "src/assessments.py").is_file():
        raise SystemExit("Run from the QuantumReady repository root.")
    openssl = root / ".tools/openssl-pq/bin/openssl"
    if not os.access(openssl, os.X_OK):
        openssl = Path("/usr/bin/openssl")
    if not os.access(openssl, os.X_OK):
        raise SystemExit(f"Local OpenSSL missing or not executable at {openssl}")

    with TemporaryDirectory(prefix="quantumready-demo-") as tmp:
        folder = Path(tmp).resolve()
        # Use a fresh package so even default database arguments point here.
        package = folder / "src"
        package.mkdir()
        for source in (root / "src").glob("*.py"):
            shutil.copyfile(source, package / source.name)
        (package / "__init__.py").touch()
        sys.path.insert(0, str(folder))
        os.environ["QUANTUMREADY_DOMAINS"] = HOST
        from src import api, database, scanner

        if Path(database.DB_PATH).resolve() != folder / "data/quantumready.db":
            raise SystemExit("Temporary database isolation check failed.")
        database.initialize_database()
        if args.examples:
            seed_examples(Path(database.DB_PATH), datetime.now(UTC))
            print("FICTIONAL DATA | All .example rows are synthetic and exportable.", flush=True)
        context, public = make_identity(folder)
        with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handshake) as server:
            server.context = context
            configure_lab(scanner, server.server_address, public, openssl)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                print("LOCAL DEMO | portal.test | Temporary scan history | Ctrl+C to stop", flush=True)
                uvicorn.run(api.app, host="127.0.0.1", port=8000, reload=False)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
