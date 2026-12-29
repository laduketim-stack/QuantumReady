"""No external TLS requests. Test the dashboard's authorization boundary."""

import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import assessments
from src.api import app


class TestAssessments(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"QUANTUMREADY_DOMAINS": "app.example"}))
        self.scan = self.enterContext(patch.object(assessments.scanner, "scan", return_value=7))
        self.client = self.enterContext(TestClient(app, base_url="http://127.0.0.1:8000"))
        self.headers = {"Origin": "http://localhost:5173", "X-QuantumReady": "dashboard"}

    def post(self, name="app.example", **extra):
        return self.client.post("/api/assessments", headers=self.headers,
                                json={"hostname": name, **extra})

    def test_disabled_by_default(self):
        os.environ.pop("QUANTUMREADY_DOMAINS")
        self.assertEqual(self.client.get("/api/assessment-targets").json(), [])
        self.assertEqual(self.post().status_code, 403)
        self.scan.assert_not_called()

    def test_config_filters_invalid_entries(self):
        os.environ["QUANTUMREADY_DOMAINS"] = (
            "APP.example, app.example, *.example, 127.0.0.1, ::1, test.localhost, "
            "localhost, https://app.example, app.example:443, bad..example"
        )
        self.assertEqual(self.client.get("/api/assessment-targets").json(), ["app.example"])

    def test_exact_domain_only(self):
        for name in ("else.example", "sub.app.example", "app.example.other",
                     "app.example:443", "https://app.example", "127.0.0.1"):
            with self.subTest(name=name):
                self.assertEqual(self.post(name).status_code, 403)
        self.scan.assert_not_called()

    def test_local_dashboard_required(self):
        self.headers["Origin"] = "https://untrusted.example"
        self.assertEqual(self.post().status_code, 403)
        self.headers = {"Origin": "http://localhost:5173"}
        self.assertEqual(self.post().status_code, 403)
        self.scan.assert_not_called()

    def test_no_extra_parameters(self):
        self.assertEqual(self.post(port=8080).status_code, 422)
        self.scan.assert_not_called()

    def test_new_scan_receipt(self):
        response = self.post("APP.example")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"hostname": "app.example", "scan_id": 7})
        self.scan.assert_called_once_with("app.example", verbose=False)

    def test_busy(self):
        with assessments._running:
            self.assertEqual(self.post().status_code, 409)
        self.scan.assert_not_called()

    def test_failure_releases_lock(self):
        self.scan.side_effect = [None, 8]
        self.assertEqual(self.post().status_code, 502)
        self.assertEqual(self.post().json()["scan_id"], 8)
