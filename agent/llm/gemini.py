from __future__ import annotations

import time
import uuid
from typing import Any, TypeVar

try:
    from google import genai
    from google.genai import errors, types

    _GENAI_AVAILABLE = True
except (ImportError, AttributeError):
    genai: Any = None  # type: ignore[no-redef]
    errors: Any = None  # type: ignore[no-redef]
    types: Any = None  # type: ignore[no-redef]
    _GENAI_AVAILABLE = False
from pydantic import BaseModel, SecretStr, TypeAdapter, ValidationError

from agent.llm.interface import (
    LLMClient,
    LLMError,
    Message,
    StructuredResult,
    TokenBudgetGuard,
    TokenUsage,
    ToolCall,
    ToolCallResult,
    ToolSpec,
)
from apps.api.logging import get_logger

T = TypeVar("T", bound=BaseModel)
logger = get_logger("agent.llm.gemini")

__all__ = [
    "ALLOWED_GEMINI_SCHEMA_KEYWORDS",
    "GeminiClient",
    "build_gemini_response_schema",
    "errors",
    "sanitize_schema_for_gemini",
]

TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}

ALLOWED_GEMINI_SCHEMA_KEYWORDS: frozenset[str] = frozenset(
    {
        "anyOf",
        "description",
        "enum",
        "example",
        "format",
        "items",
        "maxItems",
        "maxLength",
        "maximum",
        "minItems",
        "minLength",
        "minimum",
        "nullable",
        "pattern",
        "properties",
        "propertyOrdering",
        "required",
        "title",
        "type",
    }
)


def sanitize_schema_for_gemini(schema: dict[str, Any]) -> dict[str, Any]:
    """Pure function converting a Pydantic/JSON Schema dict to the Gemini mldev OpenAPI subset.

    - Inlines all ``$defs`` / ``$ref`` references.
    - Strips ``additionalProperties`` / ``additional_properties``, ``default``, ``$schema``, etc.
    - Converts ``anyOf`` with ``{"type": "null"}`` into ``nullable: True``.
    - Converts ``const`` into single-value ``enum``.
    """
    defs: dict[str, Any] = dict(schema.get("$defs") or schema.get("definitions") or {})

    def _sanitize(node: Any, seen_refs: frozenset[str]) -> dict[str, Any]:
        if not isinstance(node, dict):
            return {}

        work = dict(node)
        work.pop("$defs", None)
        work.pop("definitions", None)

        ref = work.pop("$ref", None)
        if isinstance(ref, str):
            ref_key = ref.split("/")[-1]
            if ref_key in defs and ref_key not in seen_refs:
                target = _sanitize(defs[ref_key], seen_refs | {ref_key})
                # Preserve local metadata (description/title/nullable) over resolved target
                merged = dict(target)
                for meta_key in ("description", "title", "nullable"):
                    if meta_key in work:
                        merged[meta_key] = work[meta_key]
                work = merged

        if "const" in work and "enum" not in work:
            const_val = work.pop("const")
            work["enum"] = [const_val] if isinstance(const_val, str) else [str(const_val)]
            if "type" not in work:
                work["type"] = "string"

        for union_key in ("anyOf", "oneOf"):
            if union_key in work and isinstance(work[union_key], list):
                raw_branches = work.pop(union_key)
                has_null = any(
                    isinstance(b, dict) and b.get("type") == "null" for b in raw_branches
                )
                non_null = [
                    _sanitize(b, seen_refs)
                    for b in raw_branches
                    if not (isinstance(b, dict) and b.get("type") == "null")
                ]
                if has_null:
                    work["nullable"] = True
                if len(non_null) == 1:
                    only = dict(non_null[0])
                    for meta_key in ("description", "title", "nullable"):
                        if meta_key in work:
                            only[meta_key] = work[meta_key]
                    work = only
                elif len(non_null) > 1:
                    work["anyOf"] = non_null
                break

        if isinstance(work.get("properties"), dict):
            work["properties"] = {
                k: _sanitize(v, seen_refs) for k, v in work["properties"].items()
            }

        if isinstance(work.get("items"), dict):
            work["items"] = _sanitize(work["items"], seen_refs)

        if isinstance(work.get("prefixItems"), list):
            # OpenAPI 3.0 subset uses homogeneous `items`; drop unsupported `prefixItems`
            work.pop("prefixItems", None)

        return {k: v for k, v in work.items() if k in ALLOWED_GEMINI_SCHEMA_KEYWORDS}

    return _sanitize(schema, frozenset())


def build_gemini_response_schema(response_schema: Any) -> dict[str, Any]:
    """Generate and sanitize the JSON schema for any Pydantic model or type annotation."""
    raw_schema = TypeAdapter(response_schema).json_schema()
    return sanitize_schema_for_gemini(raw_schema)


def _is_schema_rejected_error(exc: Exception) -> bool:
    if errors is not None and isinstance(exc, errors.APIError):
        if getattr(exc, "code", None) == 400 or getattr(exc, "status", None) == "INVALID_ARGUMENT":
            return True
    return False


def _is_transient_error(exc: Exception) -> bool:
    if _is_schema_rejected_error(exc):
        return False
    if errors is not None and isinstance(exc, errors.APIError):
        if exc.code in TRANSIENT_STATUS_CODES:
            return True
        if exc.status in ("RESOURCE_EXHAUSTED", "UNAVAILABLE", "DEADLINE_EXCEEDED"):
            return True
    if errors is not None and isinstance(exc, (TimeoutError, errors.ServerError)):
        return True
    return False


def _is_timeout_error(exc: Exception) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    if errors is not None and isinstance(exc, errors.APIError):
        if exc.code == 408 or exc.status == "DEADLINE_EXCEEDED":
            return True
    return False


class GeminiClient(LLMClient):
    """Google Gemini LLM client implementing LLMClient."""

    def __init__(
        self,
        *,
        api_key: SecretStr,
        model_name: str,
        budget_guard: TokenBudgetGuard | None = None,
        max_retries: int = 3,
        initial_backoff_s: float = 1.0,
        backoff_multiplier: float = 2.0,
    ) -> None:
        if not _GENAI_AVAILABLE or genai is None:
            raise ImportError(
                "The 'google-genai' package is required to use GeminiClient. "
                "Please install it with: pip install google-genai"
            )

        self.model_name = model_name
        self.budget_guard = budget_guard
        self.max_retries = max_retries
        self.initial_backoff_s = initial_backoff_s
        self.backoff_multiplier = backoff_multiplier

        # Instantiate genai Client with SecretStr value
        secret_val = api_key.get_secret_value()
        self._client = genai.Client(api_key=secret_val if secret_val else None)

    def _prepare_contents(
        self, messages: list[Message]
    ) -> tuple[str | None, list[types.Content]]:
        system_instruction_parts: list[str] = []
        contents: list[types.Content] = []

        for msg in messages:
            if msg.role == "system":
                system_instruction_parts.append(msg.content)
            else:
                role = "model" if msg.role == "model" else "user"
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=msg.content)],
                    )
                )

        system_instruction = (
            "\n\n".join(system_instruction_parts) if system_instruction_parts else None
        )
        return system_instruction, contents

    def generate_structured(
        self,
        messages: list[Message],
        response_schema: type[T],
        *,
        max_output_tokens: int = 2048,
        timeout_s: float = 30.0,
    ) -> StructuredResult[T]:
        start = time.perf_counter()
        system_instruction, contents = self._prepare_contents(messages)

        logger.info(
            "Generating structured output",
            model=self.model_name,
            schema=response_schema.__name__,
            message_count=len(messages),
            max_output_tokens=max_output_tokens,
            timeout_s=timeout_s,
        )

        sanitized_schema = build_gemini_response_schema(response_schema)
        config_kwargs: dict[str, Any] = {
            "system_instruction": system_instruction,
            "response_mime_type": "application/json",
            "response_schema": sanitized_schema,
            "max_output_tokens": max_output_tokens,
            "http_options": types.HttpOptions(
                timeout=int(timeout_s * 1000),
            ),
        }

        config = types.GenerateContentConfig(**config_kwargs)

        response: types.GenerateContentResponse | None = None
        last_error: Exception | None = None
        attempts_made = 0
        for attempt in range(self.max_retries + 1):
            attempts_made = attempt + 1
            try:
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config,
                )
                break
            except Exception as e:
                last_error = e
                if attempt < self.max_retries and _is_transient_error(e):
                    backoff = self.initial_backoff_s * (self.backoff_multiplier**attempt)
                    logger.warning(
                        "Transient error during generate_structured; retrying",
                        attempt=attempt + 1,
                        backoff_s=backoff,
                        error=str(e),
                    )
                    time.sleep(backoff)
                    continue
                break

        latency_ms = (time.perf_counter() - start) * 1000.0
        if response is not None:
            res = self._parse_structured_response(
                response, response_schema, latency_ms
            )
            res.attempts = attempts_made
            return res

        err_res: StructuredResult[T] = self._handle_structured_exception(last_error, latency_ms)
        err_res.attempts = attempts_made
        return err_res

    def _parse_structured_response(
        self,
        response: types.GenerateContentResponse,
        response_schema: type[T],
        latency_ms: float,
    ) -> StructuredResult[T]:
        token_usage = self._extract_token_usage(response)
        if self.budget_guard:
            self.budget_guard.check_and_consume(token_usage.total_tokens or 0)

        # Check safety block
        if self._is_safety_blocked(response):
            return StructuredResult[T](
                token_usage=token_usage,
                latency_ms=latency_ms,
                model=self.model_name,
                provider_request_id=response.response_id,
                error=LLMError(
                    error_type="safety_blocked",
                    message="Generation was blocked by safety filters",
                    details={"prompt_feedback": str(response.prompt_feedback)},
                ),
            )

        # Check parsed response from SDK
        raw_text = response.text or ""
        parsed_val: T | None = None

        if hasattr(response, "parsed") and isinstance(response_schema, type) and isinstance(response.parsed, response_schema):
            parsed_val = response.parsed
        else:
            try:
                if hasattr(response_schema, "model_validate_json"):
                    parsed_val = response_schema.model_validate_json(raw_text)
                else:
                    from pydantic import TypeAdapter
                    parsed_val = TypeAdapter(response_schema).validate_json(raw_text)
            except (ValidationError, Exception) as val_err:
                return StructuredResult[T](
                    raw_text=raw_text,
                    token_usage=token_usage,
                    latency_ms=latency_ms,
                    model=self.model_name,
                    provider_request_id=response.response_id,
                    error=LLMError(
                        error_type="schema_validation_failed",
                        message=f"Schema validation failed: {val_err}",
                        details={
                            "errors": val_err.errors() if isinstance(val_err, ValidationError) else str(val_err),
                            "raw_text": raw_text,
                        },
                    ),
                )

        return StructuredResult[T](
            parsed=parsed_val,
            raw_text=raw_text,
            token_usage=token_usage,
            latency_ms=latency_ms,
            model=self.model_name,
            provider_request_id=response.response_id,
        )

    def _handle_structured_exception(
        self, exc: Exception | None, latency_ms: float
    ) -> StructuredResult[T]:
        if exc is None:
            return StructuredResult[T](
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(error_type="provider_error", message="Unknown failure"),
            )

        if _is_schema_rejected_error(exc):
            return StructuredResult[T](
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(
                    error_type="schema_rejected",
                    message=f"Gemini API rejected response_schema (400 INVALID_ARGUMENT): {exc}",
                    details={
                        "exception_type": type(exc).__name__,
                        "code": getattr(exc, "code", None),
                        "status": getattr(exc, "status", None),
                    },
                ),
            )

        if _is_timeout_error(exc):
            return StructuredResult[T](
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(error_type="timeout", message=str(exc)),
            )

        return StructuredResult[T](
            latency_ms=latency_ms,
            model=self.model_name,
            error=LLMError(
                error_type="provider_error",
                message=str(exc),
                details={"exception_type": type(exc).__name__},
            ),
        )

    def generate_with_tools(
        self,
        messages: list[Message],
        tools: list[ToolSpec],
        *,
        max_output_tokens: int = 2048,
        timeout_s: float = 30.0,
    ) -> ToolCallResult:
        start = time.perf_counter()
        system_instruction, contents = self._prepare_contents(messages)

        function_declarations = [
            types.FunctionDeclaration(
                name=t.name,
                description=t.description,
                parameters_json_schema=t.parameters_schema,
            )
            for t in tools
        ]

        logger.info(
            "Generating with tools",
            model=self.model_name,
            tool_count=len(tools),
            message_count=len(messages),
            max_output_tokens=max_output_tokens,
            timeout_s=timeout_s,
        )

        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[types.Tool(function_declarations=function_declarations)],
            max_output_tokens=max_output_tokens,
            http_options=types.HttpOptions(
                timeout=int(timeout_s * 1000),
            ),
        )

        response: types.GenerateContentResponse | None = None
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config,
                )
                break
            except Exception as e:
                last_error = e
                if attempt < self.max_retries and _is_transient_error(e):
                    backoff = self.initial_backoff_s * (self.backoff_multiplier**attempt)
                    logger.warning(
                        "Transient error during generate_with_tools; retrying",
                        attempt=attempt + 1,
                        backoff_s=backoff,
                        error=str(e),
                    )
                    time.sleep(backoff)
                    continue
                break

        latency_ms = (time.perf_counter() - start) * 1000.0
        if response is not None:
            return self._parse_tools_response(response, latency_ms)

        return self._handle_tools_exception(last_error, latency_ms)

    def _parse_tools_response(
        self,
        response: types.GenerateContentResponse,
        latency_ms: float,
    ) -> ToolCallResult:
        token_usage = self._extract_token_usage(response)
        if self.budget_guard:
            self.budget_guard.check_and_consume(token_usage.total_tokens or 0)

        if self._is_safety_blocked(response):
            return ToolCallResult(
                token_usage=token_usage,
                latency_ms=latency_ms,
                model=self.model_name,
                provider_request_id=response.response_id,
                error=LLMError(
                    error_type="safety_blocked",
                    message="Generation was blocked by safety filters",
                    details={"prompt_feedback": str(response.prompt_feedback)},
                ),
            )

        tool_calls: list[ToolCall] = []
        if response.function_calls:
            for i, fc in enumerate(response.function_calls):
                call_id = fc.id if getattr(fc, "id", None) else f"call_{i}_{uuid.uuid4().hex[:8]}"
                tool_calls.append(
                    ToolCall(
                        id=call_id,
                        name=fc.name or "",
                        args=fc.args or {},
                    )
                )

        return ToolCallResult(
            tool_calls=tool_calls,
            raw_text=response.text,
            token_usage=token_usage,
            latency_ms=latency_ms,
            model=self.model_name,
            provider_request_id=response.response_id,
        )

    def _handle_tools_exception(
        self, exc: Exception | None, latency_ms: float
    ) -> ToolCallResult:
        if exc is None:
            return ToolCallResult(
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(error_type="provider_error", message="Unknown failure"),
            )

        if _is_schema_rejected_error(exc):
            return ToolCallResult(
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(
                    error_type="schema_rejected",
                    message=f"Gemini API rejected tool schema (400 INVALID_ARGUMENT): {exc}",
                    details={
                        "exception_type": type(exc).__name__,
                        "code": getattr(exc, "code", None),
                        "status": getattr(exc, "status", None),
                    },
                ),
            )

        if _is_timeout_error(exc):
            return ToolCallResult(
                latency_ms=latency_ms,
                model=self.model_name,
                error=LLMError(error_type="timeout", message=str(exc)),
            )

        return ToolCallResult(
            latency_ms=latency_ms,
            model=self.model_name,
            error=LLMError(
                error_type="provider_error",
                message=str(exc),
                details={"exception_type": type(exc).__name__},
            ),
        )

    def _extract_token_usage(self, response: types.GenerateContentResponse) -> TokenUsage:
        um = response.usage_metadata
        if um is None:
            return TokenUsage(
                input_tokens=None,
                output_tokens=None,
                thinking_tokens=None,
                cached_tokens=None,
                total_tokens=None,
                usage_incomplete=True,
            )
        in_tok = getattr(um, "prompt_token_count", None)
        out_tok = getattr(um, "candidates_token_count", None)
        think_tok = getattr(um, "thoughts_token_count", None)
        cached_tok = getattr(um, "cached_content_token_count", None)
        total_tok = getattr(um, "total_token_count", None)
        incomplete = in_tok is None or out_tok is None
        return TokenUsage(
            input_tokens=in_tok,
            output_tokens=out_tok,
            thinking_tokens=think_tok,
            cached_tokens=cached_tok,
            total_tokens=total_tok,
            usage_incomplete=incomplete,
        )

    def _is_safety_blocked(self, response: types.GenerateContentResponse) -> bool:
        if response.prompt_feedback and getattr(
            response.prompt_feedback, "block_reason", None
        ):
            return True
        if response.candidates:
            first_candidate = response.candidates[0]
            if first_candidate.finish_reason in ("SAFETY", "RECITATION", "BLOCKLIST"):
                return True
        return False
