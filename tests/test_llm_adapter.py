import os
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from pydantic import BaseModel, Field, SecretStr

from agent.llm.fake import FakeLLMClient
from agent.llm.gemini import _GENAI_AVAILABLE, GeminiClient, errors
from agent.llm.interface import (
    BudgetExceededError,
    Message,
    TokenBudgetGuard,
    ToolCall,
    ToolSpec,
)


class IncidentDiagnosis(BaseModel):
    service: str
    root_cause: str
    confidence: float = Field(ge=0.0, le=1.0)


class MockUsageMetadata:
    prompt_token_count = 100
    candidates_token_count = 50
    total_token_count = 150


class MockGenerateContentResponse:
    def __init__(
        self,
        *,
        text: str = "",
        parsed: Any = None,
        function_calls: list[Any] | None = None,
        finish_reason: str = "STOP",
        response_id: str = "req-12345",
    ) -> None:
        self.text = text
        self.parsed = parsed
        self.function_calls = function_calls or []
        self.response_id = response_id
        self.usage_metadata = MockUsageMetadata()
        self.prompt_feedback = None
        self.candidates = [MagicMock(finish_reason=finish_reason)]


# 1. FakeLLMClient tests


def test_fake_llm_structured_success() -> None:
    expected = IncidentDiagnosis(
        service="payment-service", root_cause="deadlock on orders table", confidence=0.95
    )
    client = FakeLLMClient(responses=[expected])

    result = client.generate_structured(
        messages=[Message(role="user", content="Analyze incident")],
        response_schema=IncidentDiagnosis,
    )

    assert result.is_success
    assert result.parsed == expected
    assert result.error is None
    assert result.token_usage.total_tokens == 80
    assert len(client.call_history) == 1


def test_fake_llm_structured_validation_failure() -> None:
    # Invalid dict missing required fields
    client = FakeLLMClient(responses=[{"service": "auth-service"}])

    result = client.generate_structured(
        messages=[Message(role="user", content="Diagnose")],
        response_schema=IncidentDiagnosis,
    )

    assert not result.is_success
    assert result.parsed is None
    assert result.error is not None
    assert result.error.error_type == "schema_validation_failed"


def test_fake_llm_tools_generation() -> None:
    tool_call = ToolCall(id="tc-1", name="query_logs", args={"service": "payment"})
    client = FakeLLMClient(responses=[[tool_call]])

    tools = [
        ToolSpec(
            name="query_logs",
            description="Query logs for service",
            parameters_schema={
                "type": "object",
                "properties": {"service": {"type": "string"}},
                "required": ["service"],
            },
        )
    ]
    result = client.generate_with_tools(
        messages=[Message(role="user", content="Check payment logs")],
        tools=tools,
    )

    assert result.is_success
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0].name == "query_logs"
    assert result.tool_calls[0].args == {"service": "payment"}


def test_fake_llm_budget_guard_exceeded() -> None:
    guard = TokenBudgetGuard(max_tokens=100)
    client = FakeLLMClient(budget_guard=guard)

    client.push_response(
        IncidentDiagnosis(service="s1", root_cause="c1", confidence=0.8)
    )
    # First call uses 80 tokens
    client.generate_structured(
        messages=[Message(role="user", content="m1")],
        response_schema=IncidentDiagnosis,
    )
    assert guard.consumed_tokens == 80

    client.push_response(
        IncidentDiagnosis(service="s2", root_cause="c2", confidence=0.9)
    )
    # Second call uses another 80 tokens -> 160 > 100 limit
    with pytest.raises(BudgetExceededError) as exc_info:
        client.generate_structured(
            messages=[Message(role="user", content="m2")],
            response_schema=IncidentDiagnosis,
        )
    assert exc_info.value.limit == 100
    assert exc_info.value.current_usage == 80


# 2. GeminiClient tests (unit with mocked API)


@pytest.fixture(autouse=True)
def require_genai(request: pytest.FixtureRequest) -> None:
    if "gemini" in request.node.name.lower() and not _GENAI_AVAILABLE:
        pytest.skip("google-genai is not installed in the environment")


def test_gemini_client_structured_success() -> None:
    expected = IncidentDiagnosis(service="db", root_cause="OOM", confidence=0.99)
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
    )

    mock_resp = MockGenerateContentResponse(
        text=expected.model_dump_json(),
        parsed=expected,
    )

    with patch.object(client._client.models, "generate_content", return_value=mock_resp):
        result = client.generate_structured(
            messages=[
                Message(role="system", content="You are OpsPilot"),
                Message(role="user", content="Diagnose DB crash"),
            ],
            response_schema=IncidentDiagnosis,
        )

    assert result.is_success
    assert result.parsed == expected
    assert result.token_usage.total_tokens == 150
    assert result.error is None


def test_gemini_client_structured_validation_failure() -> None:
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
    )

    mock_resp = MockGenerateContentResponse(
        text='{"invalid": "schema"}',
        parsed=None,
    )

    with patch.object(client._client.models, "generate_content", return_value=mock_resp):
        result = client.generate_structured(
            messages=[Message(role="user", content="Diagnose")],
            response_schema=IncidentDiagnosis,
        )

    assert not result.is_success
    assert result.parsed is None
    assert result.error is not None
    assert result.error.error_type == "schema_validation_failed"
    assert "Schema validation failed" in result.error.message


def test_gemini_client_timeout_handling() -> None:
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
        max_retries=1,
        initial_backoff_s=0.01,
    )

    with patch.object(
        client._client.models,
        "generate_content",
        side_effect=TimeoutError("Request timed out after 30s"),
    ):
        result = client.generate_structured(
            messages=[Message(role="user", content="Diagnose")],
            response_schema=IncidentDiagnosis,
            timeout_s=0.1,
        )

    assert not result.is_success
    assert result.error is not None
    assert result.error.error_type == "timeout"
    assert "timed out" in result.error.message


def test_gemini_client_budget_guard() -> None:
    guard = TokenBudgetGuard(max_tokens=200)
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
        budget_guard=guard,
    )

    diag = IncidentDiagnosis(service="api", root_cause="500s", confidence=0.7)
    mock_resp = MockGenerateContentResponse(text=diag.model_dump_json(), parsed=diag)

    with patch.object(client._client.models, "generate_content", return_value=mock_resp):
        # 1st call consumes 150 tokens (MockUsageMetadata has total=150)
        res1 = client.generate_structured(
            messages=[Message(role="user", content="msg1")],
            response_schema=IncidentDiagnosis,
        )
        assert res1.is_success
        assert guard.consumed_tokens == 150

        # 2nd call attempts to consume another 150 tokens -> 300 > 200 limit
        with pytest.raises(BudgetExceededError) as exc_info:
            client.generate_structured(
                messages=[Message(role="user", content="msg2")],
                response_schema=IncidentDiagnosis,
            )
        assert exc_info.value.limit == 200
        assert exc_info.value.current_usage == 150


def test_gemini_client_retry_count_and_backoff() -> None:
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
        max_retries=3,
        initial_backoff_s=0.01,
        backoff_multiplier=1.5,
    )

    transient_err = errors.ServerError(
        code=503,
        response_json={"error": {"code": 503, "message": "Service Unavailable"}},
    )

    diag = IncidentDiagnosis(service="redis", root_cause="eviction", confidence=0.88)
    success_resp = MockGenerateContentResponse(text=diag.model_dump_json(), parsed=diag)

    # Fail twice with 503, then succeed on 3rd attempt
    mock_generate = MagicMock(side_effect=[transient_err, transient_err, success_resp])

    with patch.object(client._client.models, "generate_content", mock_generate):
        result = client.generate_structured(
            messages=[Message(role="user", content="Diagnose redis")],
            response_schema=IncidentDiagnosis,
        )

    assert result.is_success
    assert result.parsed == diag
    assert mock_generate.call_count == 3


def test_gemini_client_retry_exhausted_provider_error() -> None:
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
        max_retries=3,
        initial_backoff_s=0.01,
    )

    rate_limit_err = errors.ClientError(
        code=429,
        response_json={"error": {"code": 429, "message": "Resource Exhausted"}},
    )

    mock_generate = MagicMock(side_effect=rate_limit_err)

    with patch.object(client._client.models, "generate_content", mock_generate):
        result = client.generate_structured(
            messages=[Message(role="user", content="Diagnose")],
            response_schema=IncidentDiagnosis,
        )

    assert not result.is_success
    assert result.error is not None
    assert result.error.error_type == "provider_error"
    # Max retries = 3 means 1 initial attempt + 3 retries = 4 attempts total
    assert mock_generate.call_count == 4


def test_gemini_client_safety_blocked() -> None:
    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
    )

    mock_resp = MockGenerateContentResponse(
        text="",
        finish_reason="SAFETY",
    )

    with patch.object(client._client.models, "generate_content", return_value=mock_resp):
        result = client.generate_structured(
            messages=[Message(role="user", content="Dangerous command")],
            response_schema=IncidentDiagnosis,
        )

    assert not result.is_success
    assert result.error is not None
    assert result.error.error_type == "safety_blocked"


def test_gemini_client_log_redaction(capsys: pytest.CaptureFixture[str]) -> None:
    from apps.api.logging import setup_logging

    setup_logging("INFO")

    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
    )

    diag = IncidentDiagnosis(service="s", root_cause="c", confidence=0.5)
    mock_resp = MockGenerateContentResponse(text=diag.model_dump_json(), parsed=diag)

    with patch.object(client._client.models, "generate_content", return_value=mock_resp):
        client.generate_structured(
            messages=[
                Message(
                    role="user",
                    content="Check DB password=super_secret_password_12345",
                )
            ],
            response_schema=IncidentDiagnosis,
        )

    captured = capsys.readouterr().out
    assert "super_secret_password_12345" not in captured


# 3. Optional Live smoke test


@pytest.mark.live
def test_gemini_live_smoke() -> None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "replace-with-your-api-key":
        pytest.skip("GEMINI_API_KEY is not set or is a placeholder")

    model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    client = GeminiClient(
        api_key=SecretStr(api_key),
        model_name=model_name,
    )

    result = client.generate_structured(
        messages=[
            Message(role="system", content="You are an automated diagnostic agent."),
            Message(
                role="user",
                content="A payment service had a deadlock on orders. Return a diagnosis.",
            ),
        ],
        response_schema=IncidentDiagnosis,
        timeout_s=30.0,
    )

    assert result.is_success
    assert result.parsed is not None
    assert result.parsed.service
    assert result.parsed.root_cause
    assert 0.0 <= result.parsed.confidence <= 1.0


# 4. D-001 Schema Sanitizer, AST Coverage & 400 Non-Retry Tests


def _discover_codebase_response_schemas() -> tuple[dict[str, Any], list[str]]:
    """AST-scan product packages for every generate_structured(..., response_schema=...) call."""
    import ast
    import importlib
    import pathlib

    from agent.graph.nodes.propose import ProposalDecision
    from agent.graph.steps import AgentStep, ConcludeStep, ConcludeStepV2, FlatAgentStepV2
    from baseline.b2_llm_no_tools import B2LLMResponse
    from evals.graders.models import Diagnosis

    known_symbols: dict[str, Any] = {
        "AgentStep": AgentStep,
        "ConcludeStep": ConcludeStep,
        "FlatAgentStepV2": FlatAgentStepV2,
        "ConcludeStepV2": ConcludeStepV2,
        "ProposalDecision": ProposalDecision,
        "B2LLMResponse": B2LLMResponse,
        "Diagnosis": Diagnosis,
    }
    discovered: dict[str, Any] = {"Diagnosis": Diagnosis}
    unresolved: list[str] = []

    for pkg in ("agent", "baseline", "evals", "apps", "shared"):
        root = pathlib.Path(pkg)
        if not root.exists():
            continue
        for py_file in sorted(root.rglob("*.py")):
            src = py_file.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(src)
            # Track local conditional assignments like: response_schema = X if cond else Y
            local_assigns: dict[str, list[str]] = {}
            for node in ast.walk(tree):
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    val = node.value
                    for tgt in targets:
                        if isinstance(tgt, ast.Name) and tgt.id == "response_schema" and val is not None:
                            if isinstance(val, ast.IfExp):
                                names = [
                                    n.id
                                    for n in (val.body, val.orelse)
                                    if isinstance(n, ast.Name)
                                ]
                                local_assigns.setdefault("response_schema", []).extend(names)
                            elif isinstance(val, ast.Name):
                                local_assigns.setdefault("response_schema", []).append(
                                    val.id
                                )
                elif isinstance(node, ast.Call):
                    func_name = ""
                    if isinstance(node.func, ast.Attribute):
                        func_name = node.func.attr
                    elif isinstance(node.func, ast.Name):
                        func_name = node.func.id
                    if func_name != "generate_structured":
                        continue
                    for kw in node.keywords:
                        if kw.arg != "response_schema":
                            continue
                        # Ignore wrapper pass-throughs like `self._inner.generate_structured(..., response_schema)`
                        if isinstance(kw.value, ast.Name):
                            sym = kw.value.id
                            if sym == "response_schema":
                                # Skip pure pass-through wrappers (e.g. evals/runner.py)
                                if not local_assigns.get("response_schema"):
                                    continue
                                for cand in local_assigns["response_schema"]:
                                    if cand in known_symbols:
                                        discovered[cand] = known_symbols[cand]
                                    else:
                                        unresolved.append(f"{py_file.as_posix()}:{kw.lineno}:{cand}")
                            elif sym in known_symbols:
                                discovered[sym] = known_symbols[sym]
                            else:
                                # Try importing directly from the file's module
                                mod_name = ".".join(py_file.with_suffix("").parts)
                                try:
                                    mod = importlib.import_module(mod_name)
                                    discovered[sym] = getattr(mod, sym)
                                except Exception:
                                    unresolved.append(f"{py_file.as_posix()}:{kw.lineno}:{sym}")
                        else:
                            unresolved.append(
                                f"{py_file.as_posix()}:{kw.lineno}:{ast.unparse(kw.value)}"
                            )
    return discovered, unresolved


def _collect_schema_keys(obj: Any, found: set[str] | None = None) -> set[str]:
    if found is None:
        found = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            found.add(k)
            if k == "properties" and isinstance(v, dict):
                for prop_val in v.values():
                    _collect_schema_keys(prop_val, found)
            else:
                _collect_schema_keys(v, found)
    elif isinstance(obj, list):
        for item in obj:
            _collect_schema_keys(item, found)
    return found


def test_all_discovered_response_schemas_sanitize_to_mldev_allowlist() -> None:
    from google.genai import _transformers

    from agent.llm.gemini import ALLOWED_GEMINI_SCHEMA_KEYWORDS, build_gemini_response_schema

    discovered, unresolved = _discover_codebase_response_schemas()
    assert not unresolved, f"Uncovered response_schema usages found in codebase: {unresolved}"
    assert len(discovered) >= 7

    class _DummyMLDevClient:
        vertexai = False

    forbidden = {"additionalProperties", "additional_properties", "$defs", "$ref", "default", "oneOf", "const", "$schema"}
    for name, schema_type in discovered.items():
        sanitized = build_gemini_response_schema(schema_type)
        keys = _collect_schema_keys(sanitized)
        disallowed = keys - ALLOWED_GEMINI_SCHEMA_KEYWORDS
        assert not disallowed, f"{name} contains non-allowlisted keys: {disallowed}"
        assert not (keys & forbidden), f"{name} contains forbidden keys: {keys & forbidden}"
        # Verify google-genai SDK t_schema accepts it without error in mldev mode
        sdk_schema = _transformers.t_schema(_DummyMLDevClient(), sanitized)
        assert sdk_schema is not None


def test_gemini_client_400_invalid_argument_not_retried_and_typed_schema_rejected() -> None:
    from google.genai import errors as genai_errors

    client = GeminiClient(
        api_key=SecretStr("fake-key"),
        model_name="gemini-2.0-flash",
        max_retries=3,
        initial_backoff_s=0.01,
    )
    api_err = genai_errors.APIError(
        code=400,
        response_json={"error": {"code": 400, "message": "Invalid schema", "status": "INVALID_ARGUMENT"}},
    )
    with patch.object(client._client.models, "generate_content", side_effect=api_err) as mock_gen:
        result = client.generate_structured(
            messages=[Message(role="user", content="test")],
            response_schema=IncidentDiagnosis,
        )

    assert mock_gen.call_count == 1
    assert result.attempts == 1
    assert not result.is_success
    assert result.error is not None
    assert result.error.error_type == "schema_rejected"
    assert "400" in result.error.message or "INVALID_ARGUMENT" in result.error.message


def test_sanitized_schema_round_trip_and_strict_extra_forbid() -> None:
    import json

    from pydantic import ValidationError

    from agent.graph.nodes.propose import ProposalDecision
    from agent.graph.steps import FlatAgentStepV2
    from agent.llm.gemini import build_gemini_response_schema
    from baseline.b2_llm_no_tools import B2LLMResponse
    from evals.graders.models import Diagnosis

    # 1. Good payloads validate cleanly through GeminiClient._parse_structured_response
    samples: list[tuple[type[BaseModel], dict[str, Any]]] = [
        (
            FlatAgentStepV2,
            {
                "step": "call_tool",
                "tool": "get_metrics",
                "args": {"service": "orders"},
                "tests_hypothesis_id": "hyp_01",
                "expected_if_true": "pool_in_use > 8",
                "expected_if_false": "pool_in_use <= 2",
                "reason": "Check DB pool saturation on orders",
            },
        ),
        (
            ProposalDecision,
            {
                "decision": "propose",
                "action": "rollback_service",
                "service": "orders",
                "expected_version": "v1.3.0",
                "rationale_evidence_ids": ["ev_01"],
                "note": "Rollback orders",
            },
        ),
        (
            B2LLMResponse,
            {
                "diagnosis": {
                    "root_cause_service": "orders",
                    "root_cause_category": "bad_deploy",
                    "mechanism": "connection_pool_exhaustion",
                    "evidence_ids": ["ev_01"],
                    "confidence": 0.85,
                },
                "action": {"action": "rollback_service", "service": "orders"},
                "confidence": 0.85,
                "uncertainty_note": "Orders error rate spiked after v1.3.0",
            },
        ),
        (
            Diagnosis,
            {
                "root_cause_service": "orders",
                "root_cause_category": "bad_deploy",
                "mechanism": "connection_pool_exhaustion",
                "evidence_ids": ["ev_01"],
                "confidence": 0.9,
            },
        ),
    ]

    client = GeminiClient(api_key=SecretStr("fake-key"), model_name="gemini-2.0-flash")
    for cls, payload in samples:
        sanitized = build_gemini_response_schema(cls)
        assert sanitized.get("type", "").lower() == "object"
        mock_resp = MockGenerateContentResponse(text=json.dumps(payload), parsed=None)
        with patch.object(client._client.models, "generate_content", return_value=mock_resp):
            res = client.generate_structured(
                messages=[Message(role="user", content="test")],
                response_schema=cls,
            )
        assert res.is_success, f"{cls.__name__} failed round-trip: {res.error}"
        # Strict Pydantic extra="forbid" must still reject unexpected keys on response
        bad_payload = {**payload, "unexpected_extra_field": "evil"}
        with pytest.raises(ValidationError):
            cls.model_validate_json(json.dumps(bad_payload))


@pytest.mark.live
def test_gemini_schema_compatibility_live_smoke() -> None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "replace-with-your-api-key":
        pytest.skip("GEMINI_API_KEY is not set or is a placeholder")

    discovered, unresolved = _discover_codebase_response_schemas()
    assert not unresolved
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    client = GeminiClient(api_key=SecretStr(api_key), model_name=model_name, max_retries=0)

    for name, schema_type in discovered.items():
        res = client.generate_structured(
            messages=[
                Message(
                    role="user",
                    content=f"Return one minimal valid JSON object matching schema {name}.",
                )
            ],
            response_schema=schema_type,
            max_output_tokens=64,
            timeout_s=30.0,
        )
        assert res.error is None or res.error.error_type != "schema_rejected", (
            f"Schema {name} rejected by Gemini API: {res.error}"
        )
