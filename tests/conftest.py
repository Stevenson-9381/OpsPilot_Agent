"""Pytest hooks for OpsPilot test suite."""

from __future__ import annotations

import os
from typing import Any

import pytest

_SKIPPED_ITEMS: list[tuple[str, str]] = []


def _require_live_enabled() -> bool:
    return os.environ.get("OPSPILOT_REQUIRE_LIVE", "").strip().lower() in {"1", "true", "yes"}


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if not _require_live_enabled():
        return
    if report.skipped:
        reason = ""
        if isinstance(report.longrepr, tuple) and len(report.longrepr) >= 3:
            reason = str(report.longrepr[2])
        else:
            reason = str(report.longrepr)
        _SKIPPED_ITEMS.append((report.nodeid, reason))


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    if not _require_live_enabled() or not _SKIPPED_ITEMS:
        return
    tr: Any = session.config.pluginmanager.get_plugin("terminalreporter")
    msg_lines = [
        "",
        f"OPSPILOT_REQUIRE_LIVE=1 FAILURE: {len(_SKIPPED_ITEMS)} test(s) were skipped:",
    ]
    for nodeid, reason in _SKIPPED_ITEMS:
        msg_lines.append(f"  - {nodeid} ({reason})")
    output = "\n".join(msg_lines)
    if tr is not None:
        tr.write_line(output, red=True, bold=True)
    else:
        print(output)
    session.exitstatus = pytest.ExitCode.TESTS_FAILED
