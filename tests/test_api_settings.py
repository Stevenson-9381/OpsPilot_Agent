"""Unit tests for apps/api/settings.py fail-fast validation and SecretStr masking (D-006 / F0-R05)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from apps.api.settings import Settings, get_settings


def test_api_settings_fail_fast_when_required_vars_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings(_env_file=None) must raise ValidationError when DATABASE_URL or REDIS_URL is absent."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)

    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL="postgresql+psycopg://u:p@127.0.0.1:5432/db")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, REDIS_URL="redis://127.0.0.1:6379/0")


def test_api_settings_masks_secret_str_fields() -> None:
    """SecretStr fields must mask values in str()/repr() and expose via get_secret_value()."""
    s = Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://opspilot:super_secret_pw@127.0.0.1:5432/opspilot",
        REDIS_URL="redis://:redis_secret_pw@127.0.0.1:6379/0",
        POSTGRES_PASSWORD="pg_secret_value",
        GEMINI_API_KEY="AIzaSyFakeSentinelKeyForMaskingTest",
    )

    for rendered in (
        str(s.database_url),
        repr(s.database_url),
        str(s.redis_url),
        repr(s.redis_url),
        str(s.postgres_password),
        str(s.gemini_api_key),
    ):
        assert "super_secret_pw" not in rendered
        assert "redis_secret_pw" not in rendered
        assert "pg_secret_value" not in rendered
        assert "AIzaSyFakeSentinelKeyForMaskingTest" not in rendered

    assert "super_secret_pw" in s.database_url.get_secret_value()
    assert s.gemini_api_key.get_secret_value() == "AIzaSyFakeSentinelKeyForMaskingTest"


def test_get_settings_caches_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    """get_settings() returns a cached Settings instance when required env vars are set."""
    get_settings.cache_clear()
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:5432/db")
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6379/0")
    try:
        first = get_settings()
        second = get_settings()
        assert first is second
    finally:
        get_settings.cache_clear()
