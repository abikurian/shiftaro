import asyncio
import json
import os
import unittest
from unittest.mock import patch

from app.core.firebase import validate_firebase_environment
from tests.helpers import asgi_request


class TestAppAndSafety(unittest.TestCase):
    def _request(self, *args, **kwargs) -> tuple[int, dict | list]:
        return asyncio.run(asgi_request(*args, **kwargs))

    def test_health_endpoints(self) -> None:
        s_root, root = self._request("GET", "/")
        self.assertEqual(s_root, 200)
        self.assertEqual(root, {"message": "Welcome to Shiftaro"})

        s_health, health = self._request("GET", "/health")
        self.assertEqual(s_health, 200)
        self.assertEqual(health, {"status": "healthy"})

        s_db, db_status = self._request("GET", "/health/database")
        self.assertEqual(s_db, 200)
        self.assertEqual(db_status, {"database": "connected"})

    def test_legacy_auth_endpoints_removed(self) -> None:
        legacy_routes = (
            ("POST", "/auth/register"),
            ("POST", "/auth/login"),
            ("POST", "/auth/refresh"),
            ("POST", "/auth/logout"),
            ("GET", "/auth/me"),
        )
        for method, path in legacy_routes:
            status_code, _ = self._request(method, path)
            self.assertEqual(status_code, 404, f"{method} {path} should be removed")

    def test_malformed_json_redacts_input(self) -> None:
        secret = "SensitivePassword123!"
        status_code, data = self._request(
            "POST",
            "/auth/firebase/onboard",
            raw_body=f'{{"role":"worker","password":"{secret}"'.encode(),
            headers={"Authorization": "Bearer mock-token"},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(secret, json.dumps(data))

    def test_demo_mode_safety_validation(self) -> None:
        # Real Firebase mode (no emulator host) passes
        with patch.dict(os.environ, {"FIREBASE_AUTH_EMULATOR_HOST": ""}, clear=False):
            validate_firebase_environment()

        # Valid demo mode passes
        with patch.dict(
            os.environ,
            {
                "FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099",
                "FIREBASE_PROJECT_ID": "demo-shiftaro",
                "POSTGRES_DB": "shiftaro_demo",
            },
            clear=False,
        ):
            validate_firebase_environment()

        # Non-loopback host rejected
        with patch.dict(
            os.environ,
            {
                "FIREBASE_AUTH_EMULATOR_HOST": "0.0.0.0:9099",
                "FIREBASE_PROJECT_ID": "demo-shiftaro",
                "POSTGRES_DB": "shiftaro_demo",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                validate_firebase_environment()

        # Non-demo Firebase project rejected
        with patch.dict(
            os.environ,
            {
                "FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099",
                "FIREBASE_PROJECT_ID": "shiftaro-prod",
                "POSTGRES_DB": "shiftaro_demo",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                validate_firebase_environment()

        # Non-demo PostgreSQL database rejected
        with patch.dict(
            os.environ,
            {
                "FIREBASE_AUTH_EMULATOR_HOST": "127.0.0.1:9099",
                "FIREBASE_PROJECT_ID": "demo-shiftaro",
                "POSTGRES_DB": "shiftaro",
            },
            clear=False,
        ):
            with self.assertRaises(RuntimeError):
                validate_firebase_environment()


if __name__ == "__main__":
    unittest.main()
