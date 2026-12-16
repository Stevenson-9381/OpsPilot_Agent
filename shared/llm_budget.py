"""Shared token budget guard primitives decoupled from agent/ LLM adapters."""

from __future__ import annotations


class BudgetExceededError(Exception):
    """Raised when accumulated LLM token consumption exceeds the configured cap."""

    def __init__(self, current_usage: int, limit: int, requested: int = 0) -> None:
        self.current_usage = current_usage
        self.limit = limit
        self.requested = requested
        super().__init__(
            f"Token budget exceeded: current={current_usage}, limit={limit}, requested={requested}"
        )


class TokenBudgetGuard:
    """Thread-local counter enforcing a per-run token budget ceiling."""

    def __init__(self, max_tokens: int | None = None) -> None:
        self.max_tokens = max_tokens
        self._consumed_tokens: int = 0

    @property
    def consumed_tokens(self) -> int:
        return self._consumed_tokens

    def check_and_consume(self, tokens: int) -> None:
        if self.max_tokens is not None and self.max_tokens > 0:
            if self._consumed_tokens + tokens > self.max_tokens:
                raise BudgetExceededError(
                    current_usage=self._consumed_tokens,
                    limit=self.max_tokens,
                    requested=tokens,
                )
        self._consumed_tokens += tokens
