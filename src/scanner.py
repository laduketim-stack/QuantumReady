import logging
import socket
import sqlite3
import ssl

from cryptography import x509
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric import ec, rsa

if __package__:
    from . import (
        certificate_metadata,
        database,
        key_exchange,
        recommendations,
    )
else:
    import certificate_metadata
    import database
    import key_exchange
    import recommendations


def read_certificate(hostname):

    context = ssl.create_default_context()

    with socket.create_connection(
        (hostname, 443),
        timeout=10,
    ) as sock:

        with context.wrap_socket(
            sock,
            server_hostname=hostname,
        ) as tls:

            certificate = tls.getpeercert(binary_form=True)

            cert = x509.load_der_x509_certificate(
                certificate
            )

            return cert, tls.version(), tls.cipher()


logger = logging.getLogger(__name__)


def scan(hostname, *, db_path=database.DB_PATH, verbose=True):
    """Keep detailed output in the CLI. Dashboard logs contain only event categories."""
    def display(*parts):
        if verbose:
            print(*parts)

    def failure(category, *details):
        if verbose:
            print(*details)
        else:
            logger.warning("Assessment event: %s", category)


    hostname = hostname.strip()

    if not hostname:
        display("Please enter a hostname.")
        return None

    try:
        cert, tls_version, cipher = read_certificate(
            hostname
        )

        public_key = cert.public_key()

        metadata = (
            certificate_metadata.extract_certificate_metadata(
                cert
            )
        )

    except socket.gaierror:
        failure("dns_failed", "Error: Unable to resolve domain name.")
        return None

    except TimeoutError:
        failure("timeout", "Error: Connection timed out.")
        return None

    except ssl.SSLError as error:
        failure("tls_failed", "TLS error:", error)
        return None

    except OSError as error:
        failure("connection_failed", "Connection error:", error)
        return None

    except (ValueError, UnsupportedAlgorithm) as error:
        failure("certificate_failed", "Certificate error:", error)
        return None

    # Classify the certificate public key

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

    # Display connection information

    display("Connected to:", hostname)
    display("TLS version:", tls_version)
    display("Cipher:", cipher)
    display("Public key algorithm:", algorithm)

    if key_size is not None:
        display("Key size:", key_size)

    if metadata["curve"]:
        display("Curve:", metadata["curve"])

    # Display certificate metadata

    display(
        "Signature algorithm:",
        metadata["signature_algorithm"],
    )

    display("Issuer:", metadata["issuer"])

    display(
        "Valid from:",
        metadata["not_valid_before_utc"],
    )

    display(
        "Valid until:",
        metadata["not_valid_after_utc"],
    )

    display(
        "Certificate quantum risk:",
        certificate_risk,
    )

    display(
        "Certificate recommendation:",
        recommendations.recommend_certificate(
            certificate_risk
        ),
    )

    # Existing key exchange assessment

    display("\n--- Separate TLS Key Exchange Probe ---")

    try:
        group = key_exchange.get_key_exchange(
            hostname
        )

        exchange_risk = key_exchange.classify_key_exchange(
            group
        )

        display("Negotiated key exchange:", group)

        display(
            "Key exchange quantum risk:",
            exchange_risk,
        )

        display(
            "Key exchange recommendation:",
            recommendations.recommend_key_exchange(
                exchange_risk
            ),
        )

    except key_exchange.KeyExchangeError as error:

        failure("exchange_unavailable", "Key exchange error:", error)

        group = None
        exchange_risk = None

    # Save the complete assessment

    try:
        database.initialize_database(db_path=db_path)

        scan_id = database.save_scan(
            hostname=hostname,
            tls_version=tls_version,
            public_key=algorithm,
            key_size=key_size,
            certificate_risk=certificate_risk,
            key_exchange=group,
            key_exchange_risk=exchange_risk,
            db_path=db_path,
            **metadata,
        )

    except (sqlite3.Error, OSError) as error:

        failure("storage_failed", "Could not save scan:", error)
        return None

    display("Saved scan ID:", scan_id)

    return scan_id


if __name__ == "__main__":
    scan(input("Enter a website domain: "))