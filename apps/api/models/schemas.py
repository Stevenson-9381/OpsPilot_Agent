"""Shared lower-level Pydantic response schemas for API services and routers."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class PlanDecisionResponse(BaseModel):
    """Response model for POST /plans/{id}/decisions."""

    plan_id: UUID
    run_id: UUID
    approval_id: UUID
    decision: Literal["approve", "reject"]
    plan_status: str
    run_status: str
    run_version: int
    action_execution_id: UUID | None = None
    action_key: str | None = None
    decided_at: datetime
    idempotent_replay: bool = False
