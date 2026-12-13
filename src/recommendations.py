"""Turn QuantumReady risk labels into advice for one TLS connection."""


def recommend_certificate(risk: str) -> str:
    """Suggest a next step based on the certificate's public key."""
    if risk == "Vulnerable":
        return (
            "Plan a move to post-quantum signatures. Check whether your "
            "certificate authority and clients support ML-DSA."
        )

    if risk == "Post-quantum":
        return "Verify client compatibility and review the rest of the certificate chain."

    return "Review the certificate's public key algorithm before choosing a migration path."


def recommend_key_exchange(risk: str) -> str:
    """Suggest a next step based on the group negotiated in this handshake."""
    if risk == "Quantum-vulnerable":
        return (
            "This connection used classical key exchange. Test a hybrid TLS 1.3 "
            "group such as X25519MLKEM768 with compatible clients and servers."
        )

    if risk == "Hybrid post-quantum":
        return (
            "This connection used hybrid key exchange. Check which other "
            "clients still negotiate classical groups."
        )

    if risk == "Post-quantum":
        return "This connection used post-quantum key exchange. Verify client compatibility."

    return "Check the negotiated TLS group before assessing key exchange risk."
