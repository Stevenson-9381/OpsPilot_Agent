"""Behavioural and property tests for compute_action_key (D-013)."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from uuid import UUID

from shared.plans import compute_action_key, plan_hash


def test_action_key_pinned_encoding_vector() -> None:
    """Pin exact UTF-8 '<lowercase_plan_id>:<lowercase_plan_hash>' SHA-256 vector."""
    pid = UUID("00000000-0000-0000-0000-000000000001")
    phash = "A" * 64
    expected = "c0d3cc783bf629086571b969dda46c4c738154bf1a8e096628cac9bf8ee4ea8b"
    assert compute_action_key(pid, phash) == expected


def test_action_key_deterministic_and_sensitive_to_id_and_hash() -> None:
    """Same plan yields same key; changing plan_id or plan_hash yields a different key."""
    pid1 = "11111111-1111-1111-1111-111111111111"
    pid2 = "22222222-2222-2222-2222-222222222222"
    hash1 = "1" * 64
    hash2 = "2" * 64

    key_base = compute_action_key(pid1, hash1)
    assert compute_action_key(pid1, hash1) == key_base
    assert compute_action_key(pid2, hash1) != key_base
    assert compute_action_key(pid1, hash2) != key_base


def test_action_key_differs_for_two_plans_sharing_target() -> None:
    """Two distinct plans targeting the same target_id must produce distinct action_keys."""
    expires = datetime(2026, 12, 31, 0, 0, tzinfo=timezone.utc)
    common = dict(
        tenant_id="tenant-a",
        action="restart_service",
        service="orders",
        target_id="orders-primary",
        expected_version="v1.0.0",
        rollback_to_version=None,
        rationale_evidence_ids=["ev-1"],
        expires_at=expires,
    )
    hash_a = plan_hash(run_id="run-1", **common)
    hash_b = plan_hash(run_id="run-2", **common)

    key_a = compute_action_key("11111111-1111-1111-1111-111111111111", hash_a)
    key_b = compute_action_key("22222222-2222-2222-2222-222222222222", hash_b)
    assert key_a != key_b


def test_action_key_property_200_random_plans_no_collisions_and_stable() -> None:
    """Over 200 random plans, action_keys have zero collisions and remain stable on repeat."""
    rng = random.Random(20261216)
    seen_keys: set[str] = set()
    samples: list[tuple[str, str, str]] = []

    for i in range(200):
        pid = str(UUID(int=rng.getrandbits(128)))
        phash = plan_hash(
            run_id=f"run-{i}-{rng.randint(1, 100000)}",
            tenant_id=f"tenant-{rng.randint(1, 5)}",
            action="restart_service" if i % 2 == 0 else "rollback_service",
            service="orders",
            target_id="shared-target",
            expected_version=f"v1.{i}.0",
            rollback_to_version=f"v1.{i - 1}.0" if i % 2 else None,
            rationale_evidence_ids=[f"ev-{i}"],
            expires_at=datetime(2026, 12, 31, 0, i % 60, tzinfo=timezone.utc),
        )
        key = compute_action_key(pid, phash)
        assert len(key) == 64
        assert key not in seen_keys
        seen_keys.add(key)
        samples.append((pid, phash, key))

    # Stability across repeated evaluation
    for pid, phash, expected_key in samples:
        assert compute_action_key(pid, phash) == expected_key
