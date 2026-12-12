
import ssl
import socket
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa, ec

hostname = input("Enter a website domain: ").strip()
port = 443

context = ssl.create_default_context()

try:
    with socket.create_connection((hostname, port), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as secure_sock:
            print("Connected to:", hostname)
            print("TLS version:", secure_sock.version())
            print("Cipher:", secure_sock.cipher())

            certificate = secure_sock.getpeercert(binary_form=True)
            cert = x509.load_der_x509_certificate(certificate)
            public_key = cert.public_key()

            if isinstance(public_key, rsa.RSAPublicKey):
                print("Public key algorithm: RSA")
                print("Key size:", public_key.key_size)
                print("Quantum risk: Vulnerable")

            elif isinstance(public_key, ec.EllipticCurvePublicKey):
                print("Public key algorithm: ECC")
                print("Key size:", public_key.key_size)
                print("Curve:", public_key.curve.name)
                print("Quantum risk: Vulnerable")

            else:
                print("Public key algorithm: Other or unsupported")
                print("Quantum risk: Unknown")

except socket.gaierror:
    print("Error: Unable to resolve domain name.")

except TimeoutError:
    print("Error: Connection timed out.")

except ssl.SSLError as e:
    print("TLS error:", e)

except OSError as e:
    print("Connection error:", e)
