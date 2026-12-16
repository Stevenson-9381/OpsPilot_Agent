"""Regression tests for D-027: scripts/seed_dev.py uses Argon2id and refuses non-demo profiles."""

from __future__ import annotations

import os

import psycopg
import pytest
from fastapi.testclient import TestClient

from apps.api.main import app
from scripts.seed_dev import SEED_DATA, seed_database

DB_URL = os.environ.get(
    "DATABASE_URL",
    os.environ.get("TEST_DB_URL", "postgresql+psycopg://opspilot:opspilot_dev_password@127.0.0.1:5432/opspilot"),
)
PG_URL = DB_URL.replace("postgresql+psycopg://", "postgresql://", 1)


def _pg_available() -> bool:
    try:
        with psycopg.connect(PG_URL, connect_timeout=2):
            return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _pg_available(), reason="Postgres not reachable at DATABASE_URL")


def test_seed_dev_users_can_login_and_wrong_password_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """D-027: Seeded demo users must authenticate via POST /auth/login using Argon2id."""
    monkeypatch.setenv("DATABASE_URL", DB_URL)
    monkeypatch.setenv("OPSPILOT_ENV", "demo")
    seed_database(PG_URL)

    with psycopg.connect(PG_URL) as conn:
        hashes = conn.execute("SELECT email, password_hash FROM app.users").fetchall()
        assert len(hashes) >= 6
        for email, pw_hash in hashes:
            assert pw_hash.startswith("$argon2id$"), f"Expected Argon2id hash for {email}, got {pw_hash[:16]!r}"
            assert not pw_hash.startswith("dev_pbkdf2_")

    client = TestClient(app)
    for tenant_entry in SEED_DATA:
        for user in tenant_entry["users"]:
            ok_resp = client.post(
                "/auth/login",
                json={"email": user["email"], "password": user["password"]},
            )
            assert ok_resp.status_code == 200, f"Login failed for {user['email']}: {ok_resp.text}"

    bad_resp = client.post(
        "/auth/login",
        json={"email": "reviewer@acme.example.com", "password": "wrong-password-123"},
    )
    assert bad_resp.status_code == 401


def test_seed_dev_refuses_outside_demo_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    """D-027: Demo credentials must never be seeded when OPSPILOT_ENV is non-demo (e.g. production)."""
    monkeypatch.setenv("OPSPILOT_ENV", "production")
    with pytest.raises(RuntimeError, match="demo"):
        seed_database(PG_URL)
