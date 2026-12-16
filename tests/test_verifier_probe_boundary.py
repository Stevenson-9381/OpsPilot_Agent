"""Boundary tests for verifier/evaluator.py probe agreement & required streak N (D-015)."""

from __future__ import annotations

import pytest

from verifier.criteria import WindowConfig, load_default_health_limits
from verifier.evaluator import (
    IntervalAssessment,
    ProbeCheck,
    TargetStateCheck,
    evaluate_window,
)


def _healthy_interval(gateway_error_rate: float = 0.005) -> IntervalAssessment:
    return IntervalAssessment(
        healthy=True,
        reasons=[],
        request_count=100,
        comparable_load=True,
        improved=True,
        metrics_healthy=True,
        gateway_error_rate=gateway_error_rate,
    )


def _unhealthy_interval(gateway_error_rate: float = 0.15) -> IntervalAssessment:
    return IntervalAssessment(
        healthy=False,
        reasons=["no_improvement"],
        request_count=100,
        comparable_load=True,
        improved=False,
        metrics_healthy=False,
        gateway_error_rate=gateway_error_rate,
    )


def test_probe_failed_streak_boundary_n_minus_1_vs_n_vs_n_plus_1() -> None:
    """When probe.ok is False, verdict changes from not_recovered (N-1) to inconclusive (N, N+1)."""
    limits = load_default_health_limits(windows=WindowConfig(required_consecutive=2))
    state_ok = TargetStateCheck(ok=True)
    probe_fail = ProbeCheck(ok=False, error_rate=0.02)

    # N - 1 = 1 healthy interval (with preceding unhealthy so not all unhealthy) -> probe_failed
    res_below = evaluate_window(
        [_unhealthy_interval(), _healthy_interval()], state_ok, probe_fail, limits
    )
    assert res_below.verdict == "not_recovered"
    assert res_below.reason == "probe_failed"

    # Exactly N = 2 consecutive healthy intervals -> probe_metrics_disagree (inconclusive)
    res_at = evaluate_window(
        [_healthy_interval(), _healthy_interval()], state_ok, probe_fail, limits
    )
    assert res_at.verdict == "inconclusive"
    assert res_at.reason == "probe_metrics_disagree"
    assert res_at.details["consecutive_healthy_metrics"] == 2

    # N + 1 = 3 consecutive healthy intervals -> probe_metrics_disagree (inconclusive)
    res_above = evaluate_window(
        [_healthy_interval(), _healthy_interval(), _healthy_interval()],
        state_ok,
        probe_fail,
        limits,
    )
    assert res_above.verdict == "inconclusive"
    assert res_above.reason == "probe_metrics_disagree"
    assert res_above.details["consecutive_healthy_metrics"] == 3


def test_probe_ok_required_consecutive_boundary_n_minus_1_vs_n() -> None:
    """When probe.ok is True, verdict changes from inconclusive (N-1) to recovered (N, N+1)."""
    limits = load_default_health_limits(windows=WindowConfig(required_consecutive=3))
    state_ok = TargetStateCheck(ok=True)
    probe_ok = ProbeCheck(ok=True, passed_count=5, total_count=5, error_rate=0.0)

    # N - 1 = 2 healthy intervals -> inconclusive
    res_below = evaluate_window(
        [_healthy_interval(), _healthy_interval()], state_ok, probe_ok, limits
    )
    assert res_below.verdict == "inconclusive"
    assert res_below.reason == "insufficient_samples"

    # Exactly N = 3 -> recovered
    res_at = evaluate_window(
        [_healthy_interval(), _healthy_interval(), _healthy_interval()],
        state_ok,
        probe_ok,
        limits,
    )
    assert res_at.verdict == "recovered"
    assert res_at.reason == "verified_recovery"

    # N + 1 = 4 -> recovered
    res_above = evaluate_window(
        [_healthy_interval(), _healthy_interval(), _healthy_interval(), _healthy_interval()],
        state_ok,
        probe_ok,
        limits,
    )
    assert res_above.verdict == "recovered"
    assert res_above.reason == "verified_recovery"


@pytest.mark.parametrize(
    ("probe_err", "metrics_err", "expected_verdict", "expected_reason"),
    [
        # Tolerance default is 0.05: at threshold (diff == 0.05) -> recovered
        (0.05, 0.00, "recovered", "verified_recovery"),
        # One step below threshold (diff == 0.049) -> recovered
        (0.049, 0.00, "recovered", "verified_recovery"),
        # One step above threshold (diff == 0.051 > 0.05) -> probe_metrics_disagree
        (0.051, 0.00, "inconclusive", "probe_metrics_disagree"),
    ],
)
def test_probe_error_tolerance_boundary(
    probe_err: float,
    metrics_err: float,
    expected_verdict: str,
    expected_reason: str,
) -> None:
    """Verdict flips at abs(probe_err - latest_metrics_err) > probe_error_tolerance."""
    limits = load_default_health_limits(
        windows=WindowConfig(required_consecutive=2, probe_error_tolerance=0.05)
    )
    state_ok = TargetStateCheck(ok=True)
    probe_ok = ProbeCheck(ok=True, error_rate=probe_err)
    intervals = [_healthy_interval(metrics_err), _healthy_interval(metrics_err)]

    res = evaluate_window(intervals, state_ok, probe_ok, limits)
    assert res.verdict == expected_verdict
    assert res.reason == expected_reason
