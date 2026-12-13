
import subprocess
from pathlib import Path

OPENSSL = (
    Path(__file__).resolve().parents[1]
    / ".tools/openssl-pq/bin/openssl"
)


class KeyExchangeError(Exception):
    pass


def get_key_exchange(hostname, group=None):
    command = [
        str(OPENSSL),
        "s_client",
        "-connect", f"{hostname}:443",
        "-servername", hostname,
        "-tls1_3",
        "-CAfile", "/etc/ssl/certs/ca-certificates.crt",
        "-verify_hostname", hostname,
        "-verify_return_error",
        "-brief"
    ]

    if group:
        command.extend(["-groups", group])

    try:
        result = subprocess.run(
            command,
            input="",
            capture_output=True,
            text=True,
            timeout=15,
            check=True
        )

    except FileNotFoundError:
        raise KeyExchangeError("Local OpenSSL not found.") from None

    except subprocess.TimeoutExpired:
        raise KeyExchangeError("TLS handshake timed out.") from None

    except subprocess.CalledProcessError:
        raise KeyExchangeError("TLS handshake failed.") from None

    except OSError as e:
        raise KeyExchangeError(f"Unable to run OpenSSL: {e}") from None

    output = result.stdout + "\n" + result.stderr

    for line in output.splitlines():
        if "Negotiated TLS1.3 group:" in line:
            return line.split(":", 1)[1].strip()

        if "Peer Temp Key:" in line or "Server Temp Key:" in line:
            return line.split(":", 1)[1].split(",")[0].strip()

    return "Unknown"


def classify_key_exchange(group):
    group = group.strip().upper()

    hybrid = {
        "X25519MLKEM768",
        "SECP256R1MLKEM768",
        "SECP384R1MLKEM1024"
    }

    post_quantum = {
        "MLKEM512", "MLKEM768", "MLKEM1024"
    }

    traditional = {
        "X25519", "X448",
        "SECP256R1", "SECP384R1", "SECP521R1",
        "FFDHE2048", "FFDHE3072", "FFDHE4096",
        "FFDHE6144", "FFDHE8192",
        "BRAINPOOLP256R1TLS13",
        "BRAINPOOLP384R1TLS13",
        "BRAINPOOLP512R1TLS13"
    }

    if group in hybrid:
        return "Hybrid post-quantum"
    elif group in post_quantum:
        return "Post-quantum"
    elif group in traditional:
        return "Quantum-vulnerable"
    else:
        return "Unknown"
