"""Offline unit tests for Broker B4 plan-hash integrity check (D-014)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from apps.api.models.tables import ActionPlanModel, ApprovalModel
from broker.checks import Refused, check_b4
from shared.plans import plan_hash


def _make_plan_and_approval() -> tuple[ActionPlanModel, ApprovalModel, str]:
    run_id = uuid4()
    tenant_id = uuid4()
    plan_id = uuid4()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)
    computed = plan_hash(
        run_id=run_id,
        tenant_id=tenant_id,
        action="restart_service",
        service="orders",
        target_id="orders-primary",
        expected_version="v1.0.0",
        rollback_to_version=None,
        rationale_evidence_ids=["ev-1"],
        expires_at=expires_at,
    )
    plan = ActionPlanModel(
        id=plan_id,
        run_id=run_id,
        tenant_id=tenant_id,
        action="restart_service",
        service="orders",
        target_id="orders-primary",
        expected_version="v1.0.0",
        rollback_to_version=None,
        rationale_evidence_ids=["ev-1"],
        expires_at=expires_at,
        plan_hash=computed,
        status="approved",
    )
    approval = ApprovalModel(
        id=uuid4(),
        plan_id=plan_id,
        tenant_id=tenant_id,
        reviewer_id=uuid4(),
        decision="approve",
        submitted_plan_hash=computed,
        reason="approved",
    )
    return plan, approval, computed


def test_b4_passes_when_recomputed_stored_and_submitted_match() -> None:
    """check_b4 returns None when recomputed, stored, and submitted hashes all match."""
    plan, approval, _ = _make_plan_and_approval()
    assert check_b4(plan, approval) is None


def test_b4_refuses_when_stored_hash_ne_recomputed_hash() -> None:
    """Leg 1: stored plan_hash != recomputed hash (plan fields tampered after hash)."""
    plan, approval, computed = _make_plan_and_approval()
    # Tamper a hashed field without updating stored_hash or submitted_hash
    plan.expected_version = "v9.9.9"
    assert plan.plan_hash == approval.submitted_plan_hash == computed

    result = check_b4(plan, approval)
    assert isinstance(result, Refused)
    assert result.code == "plan_hash_integrity_failed"


def test_b4_refuses_when_stored_hash_ne_approval_submitted_hash() -> None:
    """Leg 2: stored plan_hash == recomputed hash, but != approval.submitted_plan_hash."""
    plan, approval, computed = _make_plan_and_approval()
    approval.submitted_plan_hash = "0" * 64
    assert plan.plan_hash == computed

    result = check_b4(plan, approval)
    assert isinstance(result, Refused)
    assert result.code == "plan_hash_integrity_failed"


def test_b4_refuses_when_recomputed_ne_submitted_via_corrupted_stored_hash() -> None:
    """Leg 3: stored plan_hash changed to match corrupted submitted_hash, so recomputed != both."""
    plan, approval, _ = _make_plan_and_approval()
    tampered_hash = "f" * 64
    plan.plan_hash = tampered_hash
    approval.submitted_plan_hash = tampered_hash

    result = check_b4(plan, approval)
    assert isinstance(result, Refused)
    assert result.code == "plan_hash_integrity_failed"
