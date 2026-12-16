"""Regression tests for empty/whitespace secret/token settings and empty-token auth (D-016)."""

from __future__ import annotations

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from apps.api.settings import Settings
from broker.settings import BrokerSettings
from lab.common.admin import create_admin_auth_dependency
from lab.common.settings import LabSettings
from lab.controller.api import create_controller_app
from lab.controller.settings import ControllerSettings
from verifier.settings import VerifierSettings


@pytest.mark.parametrize("bad_value", ["", "   ", "\t\n"])
def test_api_settings_rejects_empty_or_whitespace_required_urls(bad_value: str) -> None:
    """Required DATABASE_URL and REDIS_URL must reject empty or whitespace strings."""
    with pytest.raises(ValidationError):
        Settings(_env_file=None, DATABASE_URL=bad_value, REDIS_URL="redis://127.0.0.1:6379/0")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://u:p@127.0.0.1:5432/db",
            REDIS_URL=bad_value,
        )


@pytest.mark.parametrize("bad_value", ["   ", "\t"])
def test_api_settings_rejects_whitespace_optional_secrets(bad_value: str) -> None:
    """Optional POSTGRES_PASSWORD and GEMINI_API_KEY must reject whitespace-only values."""
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://u:p@127.0.0.1:5432/db",
            REDIS_URL="redis://127.0.0.1:6379/0",
            POSTGRES_PASSWORD=bad_value,
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://u:p@127.0.0.1:5432/db",
            REDIS_URL="redis://127.0.0.1:6379/0",
            GEMINI_API_KEY=bad_value,
        )


@pytest.mark.parametrize("bad_value", ["", "   ", "\t\n"])
def test_broker_settings_rejects_empty_or_whitespace_secrets(bad_value: str) -> None:
    """BrokerSettings must reject empty or whitespace DATABASE_URL and LAB_ADMIN_TOKEN."""
    with pytest.raises(ValidationError):
        BrokerSettings(_env_file=None, DATABASE_URL=bad_value, LAB_ADMIN_TOKEN="valid-token")
    with pytest.raises(ValidationError):
        BrokerSettings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://u:p@127.0.0.1:5432/db",
            LAB_ADMIN_TOKEN=bad_value,
        )


@pytest.mark.parametrize("bad_value", ["", "   ", "\t\n"])
def test_lab_settings_rejects_empty_or_whitespace_admin_token(bad_value: str) -> None:
    """LabSettings must reject empty or whitespace LAB_ADMIN_TOKEN."""
    with pytest.raises(ValidationError):
        LabSettings(_env_file=None, LAB_ADMIN_TOKEN=bad_value)


@pytest.mark.parametrize("bad_value", ["", "   ", "\t\n"])
@pytest.mark.parametrize("field_name", ["CONTROLLER_TOKEN", "HARNESS_TOKEN", "LAB_ADMIN_TOKEN"])
def test_controller_settings_rejects_empty_or_whitespace_tokens(
    field_name: str, bad_value: str
) -> None:
    """ControllerSettings must reject empty or whitespace tokens."""
    with pytest.raises(ValidationError):
        ControllerSettings(_env_file=None, **{field_name: bad_value})


@pytest.mark.parametrize("bad_value", ["", "   ", "\t\n"])
def test_verifier_settings_rejects_empty_or_whitespace_db_urls(bad_value: str) -> None:
    """VerifierSettings must reject empty or whitespace DATABASE_URL and LAB_DATABASE_URL."""
    with pytest.raises(ValidationError):
        VerifierSettings(DATABASE_URL=bad_value)
    with pytest.raises(ValidationError):
        VerifierSettings(LAB_DATABASE_URL=bad_value)


def test_empty_x_lab_admin_token_rejected_even_if_configured_empty() -> None:
    """Empty X-Lab-Admin-Token header must NEVER authenticate, even if expected token is empty."""
    # Construct LabSettings bypassing validation to test defense-in-depth in the auth dependency
    settings = LabSettings.model_construct(lab_admin_token=SecretStr(""))
    app = FastAPI()
    auth_dep = create_admin_auth_dependency(settings)

    @app.post("/admin/probe")
    def _probe(_: None = Depends(auth_dep)) -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(app)
    assert client.post("/admin/probe").status_code == 401
    assert client.post("/admin/probe", headers={"X-Lab-Admin-Token": ""}).status_code == 401
    assert client.post("/admin/probe", headers={"X-Lab-Admin-Token": "   "}).status_code == 401


def test_whitespace_x_lab_admin_token_rejected_even_if_configured_whitespace() -> None:
    """Whitespace X-Lab-Admin-Token must NEVER authenticate, even if expected is whitespace."""
    settings = LabSettings.model_construct(lab_admin_token=SecretStr("   "))
    app = FastAPI()
    auth_dep = create_admin_auth_dependency(settings)

    @app.post("/admin/probe")
    def _probe(_: None = Depends(auth_dep)) -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(app)
    assert client.post("/admin/probe", headers={"X-Lab-Admin-Token": "   "}).status_code == 401


def test_controller_auth_rejects_empty_and_whitespace_tokens_even_if_configured_empty() -> None:
    """Controller/harness auth must reject empty or whitespace tokens even if expected is empty."""
    ctrl_settings = ControllerSettings.model_construct(
        controller_token=SecretStr(""),
        harness_token=SecretStr("   "),
        lab_admin_token=SecretStr("valid-admin"),
        vault_db_path=":memory:",
    )
    app = create_controller_app(settings=ctrl_settings)
    client = TestClient(app)
    assert client.get("/runs/r1/truth", headers={"X-Harness-Token": ""}).status_code == 403
    assert client.get("/runs/r1/truth", headers={"X-Harness-Token": "   "}).status_code == 403
    assert client.post("/runs/r1/stop", headers={"X-Controller-Token": ""}).status_code == 401
