import unittest
from src.recommendations import recommend_certificate, recommend_key_exchange


class TestCertificateRecommendations(unittest.TestCase):

    def test_vulnerable_certificate(self):
        result = recommend_certificate("Vulnerable")
        self.assertIn("ML-DSA", result)

    def test_post_quantum_certificate(self):
        result = recommend_certificate("Post-quantum")
        self.assertIn("certificate chain", result)

    def test_unknown_certificate(self):
        result = recommend_certificate("Unknown")
        self.assertIn("public key algorithm", result)


class TestKeyExchangeRecommendations(unittest.TestCase):

    def test_vulnerable_key_exchange(self):
        result = recommend_key_exchange("Quantum-vulnerable")
        self.assertIn("X25519MLKEM768", result)

    def test_hybrid_key_exchange(self):
        result = recommend_key_exchange("Hybrid post-quantum")
        self.assertIn("hybrid key exchange", result)

    def test_post_quantum_key_exchange(self):
        result = recommend_key_exchange("Post-quantum")
        self.assertIn("post-quantum key exchange", result)

    def test_unknown_key_exchange(self):
        result = recommend_key_exchange("Unknown")
        self.assertIn("negotiated TLS group", result)


if __name__ == "__main__":
    unittest.main()