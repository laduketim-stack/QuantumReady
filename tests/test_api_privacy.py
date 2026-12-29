"""Verify the HTTP cache policy without touching real domains or history."""

import sqlite3
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.api import app


class TestApiPrivacy(unittest.TestCase):
    def setUp(self):
        self.client = self.enterContext(TestClient(app, base_url="http://127.0.0.1"))
        self.enterContext(patch("src.domains.saved_domains", return_value=[]))
        self.enterContext(patch("src.api.get_detailed_scan_history", return_value=[]))
        self.enterContext(patch("src.assessments.approved_domains", return_value=["demo.test"]))
        self.scan = self.enterContext(patch("src.assessments.scanner.scan", return_value=1))

    def assert_private(self, response, status):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.headers.get("cache-control"), "no-store")

    def test_saved_data_and_configuration(self):
        for path in ("/api/domains", "/api/history?hostname=demo.test",
                     "/api/assessment-targets"):
            with self.subTest(path=path):
                self.assert_private(self.client.get(path), 200)

    def test_history_storage_errors_are_generic(self):
        with patch("src.api.get_detailed_scan_history",
                   side_effect=sqlite3.OperationalError("private.db")), self.assertLogs("src.api") as logs:
            response = self.client.get("/api/history?hostname=demo.test")
        self.assert_private(response, 503)
        self.assertNotIn("private.db", response.text)
        self.assertNotIn("private.db", str(logs.output))

    def test_validation_errors(self):
        self.assert_private(self.client.get("/api/history"), 422)

    def test_denied_assessment(self):
        response = self.client.post("/api/assessments", json={"hostname": "demo.test"})
        self.assert_private(response, 403)
        self.scan.assert_not_called()

    def test_assessment_receipt(self):
        response = self.client.post(
            "/api/assessments",
            json={"hostname": "demo.test"},
            headers={"Origin": "http://localhost:5173", "X-QuantumReady": "dashboard"},
        )
        self.assert_private(response, 201)
        self.scan.assert_called_once_with("demo.test", verbose=False)
