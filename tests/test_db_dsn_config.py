"""Regression test for D-004: DB-backed tests must read DATABASE_URL and never hardcode 54333."""

from __future__ import annotations

import pathlib

import pytest


def test_no_hardcoded_54333_in_tests() -> None:
    hits: list[str] = []
    for p in sorted(pathlib.Path("tests").rglob("*.py")):
        if p.name == "test_db_dsn_config.py":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if "54333" in text:
            hits.append(p.as_posix())
    assert not hits, f"Hardcoded port 54333 found in test files: {hits}"


def test_test_db_modules_respect_database_url_without_test_db_url(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib
    import os

    from tests import pg_isolation

    custom_url = "postgresql+psycopg://u:p@db.example.internal:5432/custom_db"
    monkeypatch.delenv("TEST_DB_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", custom_url)

    assert pg_isolation.resolve_test_db_url() == custom_url
    for mod_name in (
        "tests.test_broker_checks_and_loop",
        "tests.test_broker_dispatch",
        "tests.test_broker_reconcile",
        "tests.test_end_to_end_execution",
    ):
        mod = importlib.reload(importlib.import_module(mod_name))
        assert mod.PG_URL == custom_url, f"{mod_name} ignored DATABASE_URL"
    # Reload back with original env
    monkeypatch.undo()
    for mod_name in (
        "tests.test_broker_checks_and_loop",
        "tests.test_broker_dispatch",
        "tests.test_broker_reconcile",
        "tests.test_end_to_end_execution",
    ):
        if mod_name in os.sys.modules:
            importlib.reload(os.sys.modules[mod_name])
