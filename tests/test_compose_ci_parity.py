"""Regression tests for PostgreSQL major version parity between Compose and CI (D-011)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMPOSE_FILES = [
    ROOT / "infra" / "docker-compose.yml",
    ROOT / "infra" / "docker-compose.lab.yml",
]

CI_WORKFLOW_FILES = [
    ROOT / ".github" / "workflows" / "ci.yml",
    ROOT / ".github" / "workflows" / "flakiness.yml",
    ROOT / ".github" / "workflows" / "lab_nightly.yml",
    ROOT / ".github" / "workflows" / "nightly-or-manual.yml",
]

POSTGRES_IMAGE_RE = re.compile(r"image:\s*['\"]?postgres:(\d+)(?:\.[^\s'\"]*)?['\"]?")


def _extract_postgres_majors(paths: list[Path]) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for path in paths:
        text = path.read_text(encoding="utf-8")
        majors = set(POSTGRES_IMAGE_RE.findall(text))
        if majors:
            found[str(path.relative_to(ROOT))] = majors
    return found


def test_ci_and_compose_postgres_major_version_match() -> None:
    """Every CI workflow Postgres service must match the Compose Postgres major version."""
    compose_majors = _extract_postgres_majors(COMPOSE_FILES)
    ci_majors = _extract_postgres_majors(CI_WORKFLOW_FILES)

    assert compose_majors, "Expected at least one Compose file with a postgres image"
    assert ci_majors, "Expected at least one CI workflow with a postgres image"

    all_compose = set().union(*compose_majors.values())
    assert len(all_compose) == 1, f"Inconsistent Compose postgres major versions: {compose_majors}"
    expected_major = next(iter(all_compose))

    mismatches = {
        path: sorted(majors)
        for path, majors in ci_majors.items()
        if majors != {expected_major}
    }
    assert not mismatches, (
        f"CI Postgres major version(s) {mismatches} do not match Compose major {expected_major}"
    )
