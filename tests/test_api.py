import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.api import app


class TestHistoryAPI(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    @patch("src.api.get_scan_history")
    def test_missing_hostname(self, lookup):
        response = self.client.get("/api/history")

        self.assertEqual(response.status_code, 422)
        lookup.assert_not_called()

    @patch("src.api.get_scan_history")
    def test_invalid_hostname(self, lookup):
        for host in ["hello world", "example..com", "-example.com"]:
            with self.subTest(host=host):
                response = self.client.get(
                    "/api/history",
                    params={"hostname": host}
                )

                self.assertEqual(response.status_code, 422)

        lookup.assert_not_called()

    @patch("src.api.get_scan_history", return_value=[])
    def test_empty_history(self, lookup):
        response = self.client.get(
            "/api/history",
            params={"hostname": "example.org"}
        )

        self.assertEqual(response.status_code, 200)
        lookup.assert_called_once_with("example.org")

        self.assertEqual(response.json(), {
            "hostname": "example.org",
            "count": 0,
            "scans": []
        })