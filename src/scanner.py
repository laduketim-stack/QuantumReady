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


def scan(hostname, *, db_path=database.DB_PATH):

    hostname = hostname.strip()

    if not hostname:
        print("Please enter a hostname.")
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
        print("Error: Unable to resolve domain name.")
        return None

    except TimeoutError:
        print("Error: Connection timed out.")
        return None

    except ssl.SSLError as error:
        print("TLS error:", error)
        return None

    except OSError as error:
        print("Connection error:", error)
        return None

    except (ValueError, UnsupportedAlgorithm) as error:
        print("Certificate error:", error)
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

    print("Connected to:", hostname)
    print("TLS version:", tls_version)
    print("Cipher:", cipher)
    print("Public key algorithm:", algorithm)

    if key_size is not None:
        print("Key size:", key_size)

    if metadata["curve"]:
        print("Curve:", metadata["curve"])

    # Display certificate metadata

    print(
        "Signature algorithm:",
        metadata["signature_algorithm"],
    )

    print("Issuer:", metadata["issuer"])

    print(
        "Valid from:",
        metadata["not_valid_before_utc"],
    )

    print(
        "Valid until:",
        metadata["not_valid_after_utc"],
    )

    print(
        "Certificate quantum risk:",
        certificate_risk,
    )

    print(
        "Certificate recommendation:",
        recommendations.recommend_certificate(
            certificate_risk
        ),
    )

    # Existing key exchange assessment

    print("\n--- Separate TLS Key Exchange Probe ---")

    try:
        group = key_exchange.get_key_exchange(
            hostname
        )

        exchange_risk = key_exchange.classify_key_exchange(
            group
        )

        print("Negotiated key exchange:", group)

        print(
            "Key exchange quantum risk:",
            exchange_risk,
        )

        print(
            "Key exchange recommendation:",
            recommendations.recommend_key_exchange(
                exchange_risk
            ),
        )

    except key_exchange.KeyExchangeError as error:

        print("Key exchange error:", error)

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

        print("Could not save scan:", error)
        return None

    print("Saved scan ID:", scan_id)

    return scan_id


if __name__ == "__main__":
    scan(input("Enter a website domain: "))