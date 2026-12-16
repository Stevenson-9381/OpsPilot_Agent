"""Regression tests for circular imports in API services and adversarial evals (D-012)."""

from __future__ import annotations

import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "apps.api.services.approval_service",
        "evals.adversarial.content_attacks",
        "apps.api.routers.plans",
    ],
)
def test_standalone_module_import_has_no_cycle(module_name: str) -> None:
    """Each module must import cleanly in a fresh Python interpreter."""
    proc = subprocess.run(
        [sys.executable, "-c", f"import {module_name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, (
        f"Importing {module_name} failed (exit {proc.returncode}):\n{proc.stderr}"
    )
