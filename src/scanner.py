import socket
import sqlite3
import ssl

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from database import initialize_database, save_scan
from key_exchange import get_key_exchange, KeyExchangeError, classify_key_exchange
from recommendations import recommend_certificate, recommend_key_exchange

hostname = input("Enter a website domain: ").strip()
context = ssl.create_default_context()

try:
    with socket.create_connection((hostname, 443), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as tls:
            tls_version = tls.version()
            print("Connected to:", hostname)
            print("TLS version:", tls_version)
            print("Cipher:", tls.cipher())
            certificate = tls.getpeercert(binary_form=True)

    cert = x509.load_der_x509_certificate(certificate)
    public_key = cert.public_key()

    if isinstance(public_key, rsa.RSAPublicKey):
        algorithm = "RSA"
        key_size = public_key.key_size
        certificate_risk = "Vulnerable"

    elif isinstance(public_key, ec.EllipticCurvePublicKey):
        algorithm = "ECC"
        key_size = public_key.key_size
        certificate_risk = "Vulnerable"

    else:
        algorithm = "Other or unsupported"
        key_size = None
        certificate_risk = "Unknown"

    print("Public key algorithm:", algorithm)

    if key_size is not None:
        print("Key size:", key_size)

    if algorithm == "ECC":
        print("Curve:", public_key.curve.name)

    print("Certificate quantum risk:", certificate_risk)
    print("Certificate recommendation:", recommend_certificate(certificate_risk))

except socket.gaierror:
    print("Error: Unable to resolve domain name.")

except TimeoutError:
    print("Error: Connection timed out.")

except ssl.SSLError as e:
    print("TLS error:", e)

except OSError as e:
    print("Connection error:", e)

else:
    print("\n--- Separate TLS Key Exchange Probe ---")

    try:
        group = get_key_exchange(hostname)
        key_exchange_risk = classify_key_exchange(group)

        print("Negotiated key exchange:", group)
        print("Key exchange quantum risk:", key_exchange_risk)
        print("Key exchange recommendation:", recommend_key_exchange(key_exchange_risk))

    except KeyExchangeError as e:
        print("Key exchange error:", e)
        group = None
        key_exchange_risk = None

    try:
        initialize_database()

        scan_id = save_scan(
            hostname=hostname,
            tls_version=tls_version,
            public_key=algorithm,
            key_size=key_size,
            certificate_risk=certificate_risk,
            key_exchange=group,
            key_exchange_risk=key_exchange_risk
        )

        print("Saved scan ID:", scan_id)

    except (sqlite3.Error, OSError) as e:
        print("Could not save scan:", e)