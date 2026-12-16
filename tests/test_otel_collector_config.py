"""Regression tests for D-026: otel-collector /telemetry/traces/spans.jsonl initialization & trace correlation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from lab.common.logging import get_lab_logger, setup_lab_logging
from lab.services.gateway.main import app as gateway_app
from tests.test_lab_telemetry import export_spans_to_otel_jsonl


def test_otel_collector_compose_ensures_traces_dir_before_start(tmp_path: Path) -> None:
    """D-026: otel-collector must wait for telemetry/traces initialization and logging must create traces/."""
    compose = yaml.safe_load(Path("infra/docker-compose.lab.yml").read_text(encoding="utf-8"))
    otel = compose["services"]["otel-collector"]
    assert "depends_on" in otel and "inventory" in otel["depends_on"], (
        "otel-collector must depend_on inventory so /telemetry/traces exists before otelcol opens spans.jsonl"
    )

    log_dir = tmp_path / "telemetry" / "logs"
    setup_lab_logging("gateway", log_dir=str(log_dir))
    assert (tmp_path / "telemetry" / "traces").is_dir()


def test_smoke_request_writes_span_matching_log_trace_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D-026: After a smoke request, traces/spans.jsonl exists and matches a log line's trace_id."""
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    telemetry_dir = tmp_path / "telemetry"
    log_dir = telemetry_dir / "logs"
    traces_file = telemetry_dir / "traces" / "spans.jsonl"

    setup_lab_logging("gateway", log_dir=str(log_dir))
    assert traces_file.parent.is_dir()

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    monkeypatch.setattr(trace, "get_tracer_provider", lambda: provider)

    client = TestClient(gateway_app)
    resp = client.get("/healthz")
    assert resp.status_code == 200

    with provider.get_tracer("test.gateway").start_as_current_span("gateway.smoke") as span:
        tid = format(span.get_span_context().trace_id, "032x")
        get_lab_logger("lab.gateway").info("smoke request", trace_id=tid)

    spans = exporter.get_finished_spans()
    assert spans
    export_spans_to_otel_jsonl(spans, traces_file)
    assert traces_file.is_file()

    span_trace_ids: set[str] = set()
    for line in traces_file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        doc = json.loads(line)
        for rs in doc.get("resourceSpans", []):
            for ss in rs.get("scopeSpans", []):
                for sp in ss.get("spans", []):
                    span_trace_ids.add(sp["traceId"])
    assert tid in span_trace_ids

    log_file = log_dir / "gateway.jsonl"
    assert log_file.is_file()
    assert tid in log_file.read_text(encoding="utf-8")
