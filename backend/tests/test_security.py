"""Security and validation tests that do not require Postgres or Google."""

import os
import sys
import time
import unittest
from pathlib import Path

from pydantic import ValidationError

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.routers import auth, config  # noqa: E402


class ProductionConfigTests(unittest.TestCase):
    def test_rejects_weak_secret(self):
        with self.assertRaises(ValidationError):
            Settings(app_env="production", app_secret_key="change-me-in-production")

    def test_rejects_default_database_password(self):
        with self.assertRaises(ValidationError):
            Settings(
                app_env="production",
                app_secret_key="x" * 40,
                database_url="postgresql://clb_user:clb_password@db:5432/clb_db",
                frontend_url="https://example.com",
            )

    def test_accepts_strong_production_config(self):
        configured = Settings(
            app_env="production",
            app_secret_key="s" * 40,
            database_url="postgresql://user:strongpass@db:5432/clb_db",
            frontend_url="https://example.com",
        )
        self.assertEqual(configured.app_env, "production")


class OAuthStateTests(unittest.TestCase):
    def setUp(self):
        auth._oauth_states.clear()

    def test_state_is_single_use(self):
        auth._oauth_states["abc"] = time.time() + 60
        self.assertTrue(auth._consume_oauth_state("abc"))
        self.assertFalse(auth._consume_oauth_state("abc"))

    def test_expired_state_is_rejected(self):
        auth._oauth_states["old"] = time.time() - 1
        self.assertFalse(auth._consume_oauth_state("old"))
        self.assertNotIn("old", auth._oauth_states)


class ConfigValidationTests(unittest.TestCase):
    def test_rejects_bad_values(self):
        bad_payloads = [
            {"work_hours_start": "25:00"},
            {"after_hours_threshold_mins": -1},
            {"data_retention_days": 0},
            {"timezone": "Not/AZone"},
            {"work_days": ["Funday"]},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValidationError):
                    config.ConfigUpdate(**payload)

    def test_accepts_valid_values(self):
        body = config.ConfigUpdate(
            work_hours_start="09:30",
            work_hours_end="17:45",
            work_days=["Mon", "Fri"],
            timezone="Europe/Amsterdam",
            focus_block_duration_mins=90,
        )
        self.assertEqual(body.work_days, ["Mon", "Fri"])


class AppHeadersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("APP_ENV", "test")
        from fastapi.testclient import TestClient
        from app.main import app

        cls.client = TestClient(app)

    def test_security_headers_present(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(response.headers.get("x-frame-options"), "DENY")
        self.assertNotIn("x-powered-by", response.headers)

    def test_cors_rejects_unlisted_origin(self):
        response = self.client.options(
            "/api/v1/scores/current",
            headers={
                "Origin": "https://evil.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertIsNone(response.headers.get("access-control-allow-origin"))


if __name__ == "__main__":
    unittest.main()
