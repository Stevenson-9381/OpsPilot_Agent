"""Regression test ensuring broker and verifier Dockerfiles copy observability/ (D-023)."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("dockerfile", ["infra/Dockerfile.broker", "infra/Dockerfile.verifier"])
def test_dockerfile_copies_observability_package(dockerfile: str) -> None:
    """Broker and Verifier import observability.tracer at startup and must COPY observability/."""
    text = (REPO_ROOT / dockerfile).read_text(encoding="utf-8")
    assert "COPY observability/ observability/" in text, (
        f"{dockerfile} is missing 'COPY observability/ observability/'"
    )
    assert "opentelemetry-api==" in text, (
        f"{dockerfile} is missing 'opentelemetry-api==' dependency"
    )
