from __future__ import annotations

from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from tests.pg_isolation import create_isolated_db, drop_isolated_db, resolve_test_db_url

PG_URL = resolve_test_db_url()
PSYCOPG_URL = PG_URL.replace("postgresql+psycopg://", "postgresql://")


def _pg_available() -> bool:
    try:
        with psycopg.connect(PSYCOPG_URL, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _pg_available(), reason="Live PostgreSQL not reachable")
def test_migrations_on_clean_database() -> None:
    sa_url, psy_url = create_isolated_db(PSYCOPG_URL, prefix="mig_clean")
    try:
        alembic_cfg = Config("alembic.ini")
        alembic_cfg.set_main_option("sqlalchemy.url", sa_url)

        command.upgrade(alembic_cfg, "head")
        engine = create_engine(sa_url)
        with engine.connect() as conn:
            inspector = inspect(conn)
            assert "runs" in inspector.get_table_names(schema="app")

        command.downgrade(alembic_cfg, "0001_baseline")
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
            assert version == "0001_baseline"

        command.upgrade(alembic_cfg, "head")
    finally:
        drop_isolated_db(PSYCOPG_URL, psy_url)


def test_no_unconditional_skip_in_migrations() -> None:
    """Regression test for D-002: no unconditional @pytest.mark.skip in test_migrations.py."""
    import ast

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            for dec in node.decorator_list:
                assert not ast.unparse(dec).startswith("pytest.mark.skip("), (
                    f"Unconditional skip on {node.name}"
                )
