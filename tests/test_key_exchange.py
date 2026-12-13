import unittest
import subprocess
from unittest.mock import patch
from src.key_exchange import (
    classify_key_exchange,
    get_key_exchange,
    KeyExchangeError
)

class TestKeyExchange(unittest.TestCase):

    def test_traditional(self):
        self.assertEqual(
            classify_key_exchange("X25519"),
            "Quantum-vulnerable"
        )

    def test_hybrid(self):
        self.assertEqual(
            classify_key_exchange("X25519MLKEM768"),
            "Hybrid post-quantum"
        )

    def test_post_quantum(self):
        self.assertEqual(
            classify_key_exchange("MLKEM768"),
            "Post-quantum"
        )

    def test_unknown(self):
        self.assertEqual(
            classify_key_exchange("Unknown"),
            "Unknown"
        )

    def test_case_insensitivity(self):
        self.assertEqual(
            classify_key_exchange("x25519mlkem768"),
            "Hybrid post-quantum"
        )

    def test_unrecognized_algorithm(self):
        self.assertEqual(
            classify_key_exchange("X25519FutureAlgorithm"),
            "Unknown"
        )

    @patch("src.key_exchange.subprocess.run")
    def test_missing_openssl(self, mock_run):
        mock_run.side_effect = FileNotFoundError()

        with self.assertRaises(KeyExchangeError):
            get_key_exchange("example.com")

    @patch("src.key_exchange.subprocess.run")
    def test_timeout(self, mock_run):
        mock_run.side_effect = subprocess.TimeoutExpired(
            cmd="openssl", timeout=15
        )

        with self.assertRaises(KeyExchangeError):
            get_key_exchange("example.com")

    @patch("src.key_exchange.subprocess.run")
    def test_handshake_failure(self, mock_run):
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1, cmd="openssl"
        )

        with self.assertRaises(KeyExchangeError):
            get_key_exchange("example.com")


if __name__ == "__main__":
    unittest.main()
