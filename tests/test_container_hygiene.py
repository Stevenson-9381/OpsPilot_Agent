"""Regression tests for container hygiene blocking gate and allowlist enforcement (D-003)."""

from __future__ import annotations

from pathlib import Path

from scripts import check_container_hygiene

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_ci_and_makefile_do_not_swallow_container_hygiene_failures() -> None:
    """check_container_hygiene.py must be blocking (no '|| true') in Makefile and CI."""
    makefile_text = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
    ci_text = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    for label, text in [("Makefile", makefile_text), (".github/workflows/ci.yml", ci_text)]:
        for line in text.splitlines():
            if "check_container_hygiene.py" in line:
                assert "|| true" not in line, f"{label} still swallows hygiene failure: {line}"


def test_repo_compose_has_zero_unallowlisted_violations_and_no_hardcoded_secrets() -> None:
    """All Compose services must have 0 unallowlisted violations and 0 hardcoded secrets."""
    report = check_container_hygiene.audit_compose_files()
    assert report["total_violations"] == 0, (
        f"Unallowlisted hygiene violations found: {report['total_violations']}"
    )
    for row in report["rows"]:
        assert row["no_hardcoded_secrets"], f"Hardcoded secret in {row['file']}:{row['service']}"


def test_new_finding_fails_blocking_check(tmp_path: Path, monkeypatch) -> None:
    """Introducing a new unallowlisted violation must cause main() to return non-zero."""
    infra = tmp_path / "infra"
    infra.mkdir()
    (infra / "docker-compose.test.yml").write_text(
        "services:\n"
        "  evil:\n"
        "    image: alpine:latest\n"
        "    privileged: true\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_container_hygiene, "REPO_ROOT", tmp_path)
    assert check_container_hygiene.main() == 1
