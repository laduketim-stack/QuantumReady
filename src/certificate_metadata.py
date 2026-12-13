from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import SignatureAlgorithmOID


# Associate signature algorithm identifiers with readable names.

SIGNATURE_NAMES = {
    oid: name
    for name, oid in vars(SignatureAlgorithmOID).items()
    if isinstance(oid, x509.ObjectIdentifier)
}


def extract_certificate_metadata(
    cert: x509.Certificate,
) -> dict[str, str | None]:

    key = cert.public_key()

    oid = cert.signature_algorithm_oid

    return {
        "curve": (
            key.curve.name
            if isinstance(key, ec.EllipticCurvePublicKey)
            else None
        ),

        "signature_algorithm": SIGNATURE_NAMES.get(
            oid,
            oid.dotted_string,
        ),

        "issuer": cert.issuer.rfc4514_string(),

        "not_valid_before_utc": (
            cert.not_valid_before_utc.isoformat()
        ),

        "not_valid_after_utc": (
            cert.not_valid_after_utc.isoformat()
        ),
    }