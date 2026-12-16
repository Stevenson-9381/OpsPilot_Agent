"""Tests for /auth/login and /runs HTTP 429 rate limits and stale_deploy_metadata snapshot reads (D-006)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from apps.api.auth.dependencies import Principal, get_current_principal, get_db_session
from apps.api.auth.rate_limiter import login_rate_limiter
from apps.api.main import app
from apps.api.routers.runs import runs_rate_limiter
from scripts.export_evidence import DeployRecord, export_evidence
from tools.read.backends.snapshot import SnapshotBackend


def _mock_empty_db_session() -> MagicMock:
    session = MagicMock()
    session.scalar.return_value = None
    execute_res = MagicMock()
    execute_res.scalar_one_or_none.return_value = None
    execute_res.scalars.return_value.first.return_value = None
    execute_res.scalars.return_value.all.return_value = []
    session.execute.return_value = execute_res
    return session


def test_login_endpoint_returns_429_after_max_attempts() -> None:
    """POST /auth/login must return HTTP 429 once login_rate_limiter threshold is exceeded."""
    email = f"ratelimit-{uuid4().hex}@example.com"
    session = _mock_empty_db_session()

    def _override_db():
        yield session

    app.dependency_overrides[get_db_session] = _override_db
    orig_max = login_rate_limiter.max_attempts
    orig_redis = login_rate_limiter._redis_client
    login_rate_limiter._redis_client = None
    login_rate_limiter.max_attempts = 3
    try:
        client = TestClient(app)
        for _ in range(3):
            resp = client.post("/auth/login", json={"email": email, "password": "wrong-password"})
            assert resp.status_code == 401

        limited = client.post("/auth/login", json={"email": email, "password": "wrong-password"})
        assert limited.status_code == 429
    finally:
        login_rate_limiter.max_attempts = orig_max
        login_rate_limiter._redis_client = orig_redis
        login_rate_limiter._memory_store.clear()
        app.dependency_overrides.clear()


def test_runs_endpoint_returns_429_after_tenant_rate_limit() -> None:
    """POST /runs/{id}/cancel must return HTTP 429 once runs_rate_limiter threshold is exceeded."""
    tenant_id = uuid4()
    principal = Principal(
        user_id=uuid4(),
        tenant_id=tenant_id,
        role="admin",
        is_service=False,
    )
    session = _mock_empty_db_session()

    def _override_db():
        yield session

    app.dependency_overrides[get_current_principal] = lambda: principal
    app.dependency_overrides[get_db_session] = _override_db
    orig_max = runs_rate_limiter.max_attempts
    orig_redis = runs_rate_limiter._redis_client
    runs_rate_limiter._redis_client = None
    runs_rate_limiter.max_attempts = 3
    try:
        client = TestClient(app)
        headers = {"X-Requested-With": "OpsPilotApp"}
        for _ in range(3):
            resp = client.post(f"/runs/{uuid4()}/cancel", headers=headers)
            assert resp.status_code == 404

        limited = client.post(f"/runs/{uuid4()}/cancel", headers=headers)
        assert limited.status_code == 429
    finally:
        runs_rate_limiter.max_attempts = orig_max
        runs_rate_limiter._redis_client = orig_redis
        runs_rate_limiter._memory_store.clear()
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_stale_deploy_metadata_omits_newest_deploy_in_snapshot_backend(tmp_path: Path) -> None:
    """SnapshotReadBackend reading a stale_deploy_metadata export sees older deploy but not newest."""
    now = datetime(2026, 11, 23, 12, 0, 0, tzinfo=timezone.utc)
    mock_deploys = [
        DeployRecord(
            deploy_id="dep-newer-02",
            service="orders",
            old_version="v1.1.0",
            new_version="v1.3.0",
            deployed_at=now - timedelta(minutes=5),
            author="synthetic-release@internal",
            summary="Newest deployment",
            changed_files=[],
            config_changes={},
            diff_text="diff-new",
        ),
        DeployRecord(
            deploy_id="dep-older-01",
            service="orders",
            old_version="v1.0.0",
            new_version="v1.1.0",
            deployed_at=now - timedelta(minutes=20),
            author="synthetic-release@internal",
            summary="Older baseline deployment",
            changed_files=[],
            config_changes={},
            diff_text="diff-old",
        ),
    ]
    export_dir = tmp_path / "export_stale"
    export_evidence(
        run_id="run-stale-tool-check",
        start=now - timedelta(hours=1),
        end=now,
        output_dir=export_dir,
        telemetry_dir=tmp_path / "telemetry",
        degradations=["stale_deploy_metadata"],
        mock_prom_data={},
        mock_deploys=mock_deploys,
    )

    backend = SnapshotBackend(export_dir)
    deploys = await backend.list_deploys(
        service="orders",
        start_time=now - timedelta(hours=1),
        end_time=now,
        limit=10,
    )
    assert [d.deploy_id for d in deploys] == ["dep-older-01"]
    assert await backend.get_deploy_diff("dep-newer-02") is None
