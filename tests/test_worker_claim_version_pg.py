"""Regression test for D-028: WorkerService.claim_next_run() returns fresh version."""

from __future__ import annotations

import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from agent.graph.steps import ConcludeStep
from agent.llm.fake import FakeLLMClient
from agent.llm.interface import StructuredResult, TokenUsage
from agent.worker import WorkerService
from apps.api.domain.context import TenantContext
from apps.api.models.tables import IncidentModel, RunEventModel, RunModel, TenantModel
from apps.api.repositories.incident_repository import IncidentRepository
from apps.api.repositories.run_repository import RunRepository
from evals.graders.models import Diagnosis

DB_URL = os.environ.get(
    "DATABASE_URL",
    os.environ.get("TEST_DB_URL", "postgresql+psycopg://opspilot:opspilot_dev_password@127.0.0.1:5432/opspilot"),
)
if DB_URL.startswith("postgresql://"):
    DB_URL = "postgresql+psycopg://" + DB_URL[len("postgresql://") :]


def _pg_available() -> bool:
    try:
        eng = create_engine(DB_URL, connect_args={"connect_timeout": 2})
        with eng.connect():
            pass
        eng.dispose()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _pg_available(), reason="Postgres not reachable at DATABASE_URL")


@pytest.fixture(scope="module")
def sf():
    eng = create_engine(DB_URL, pool_size=10, max_overflow=5)
    with eng.begin() as conn:
        conn.execute(text("TRUNCATE app.tenants CASCADE"))
    factory = sessionmaker(bind=eng, expire_on_commit=False)
    yield factory
    eng.dispose()


def _seed_queued_run(sf: sessionmaker) -> tuple[uuid.UUID, uuid.UUID]:
    tenant_id = uuid.uuid4()
    with sf() as sess:
        sess.add(TenantModel(id=tenant_id, slug=f"d028-{tenant_id.hex[:8]}", name="D028 Tenant"))
        sess.flush()
        ctx = TenantContext(tenant_id=tenant_id, role="reviewer")
        inc = IncidentRepository(sess).create(
            ctx,
            IncidentModel(
                tenant_id=tenant_id,
                alert_id=f"alt-{uuid.uuid4().hex[:8]}",
                service="orders",
                severity="CRITICAL",
                alert_payload={"service": "orders", "summary": "d028 test"},
                opened_at=datetime.now(timezone.utc),
            ),
        )
        run = RunRepository(sess).create(
            ctx,
            RunModel(
                tenant_id=tenant_id,
                incident_id=inc.id,
                idempotency_key=f"d028-{uuid.uuid4().hex}",
            ),
        )
        sess.commit()
        return tenant_id, run.id


def _make_fake_llm() -> FakeLLMClient:
    step = ConcludeStep(
        diagnosis_draft=Diagnosis(
            root_cause_service="orders",
            root_cause_category="unknown",
            mechanism="unknown",
            evidence_ids=[],
            confidence=0.2,
        ),
        reason="d028 regression conclude",
    )
    return FakeLLMClient(
        responses=[
            StructuredResult[Any](
                parsed=step,
                raw_text=step.model_dump_json(),
                token_usage=TokenUsage(input_tokens=50, output_tokens=20, total_tokens=70),
            )
        ]
    )


def test_worker_run_once_transitions_claimed_queued_run(sf: sessionmaker) -> None:
    """D-028: WorkerService.run_once() must not fail with ConcurrentModificationError after claim."""
    tenant_id, run_id = _seed_queued_run(sf)
    w = WorkerService(session_factory=sf, llm_client=_make_fake_llm(), worker_id="d028-w1", concurrency=1)
    claimed = w.run_once()
    assert claimed is True

    with sf() as sess:
        run_row = sess.get(RunModel, run_id)
        assert run_row is not None
        assert run_row.status != "queued"
        assert run_row.tenant_id == tenant_id


def test_two_concurrent_workers_one_queued_run_no_double_investigation(sf: sessionmaker) -> None:
    """D-028: Exactly one of two concurrent workers claims and runs a single queued run."""
    _, run_id = _seed_queued_run(sf)
    barrier = threading.Barrier(2)

    def _run_worker(idx: int) -> bool:
        w = WorkerService(
            session_factory=sf,
            llm_client=_make_fake_llm(),
            worker_id=f"d028-conc-{idx}",
            concurrency=1,
        )
        barrier.wait(timeout=10)
        return w.run_once()

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_run_worker, 1)
        f2 = pool.submit(_run_worker, 2)
        results = [f1.result(timeout=30), f2.result(timeout=30)]

    assert results.count(True) == 1
    assert results.count(False) == 1

    with sf() as sess:
        claimed_events = sess.scalars(
            select(RunEventModel).where(
                RunEventModel.run_id == run_id,
                RunEventModel.type == "worker_claimed",
            )
        ).all()
        assert len(claimed_events) == 1
