"""Shared Pydantic validators for secret and URL settings."""

from __future__ import annotations

from pydantic import SecretStr


def require_non_blank_secret(value: SecretStr) -> SecretStr:
    """Reject empty or whitespace-only SecretStr values."""
    if not value.get_secret_value().strip():
        raise ValueError("Secret or connection string must not be empty or whitespace-only")
    return value


def require_non_blank_optional_secret(value: SecretStr | None) -> SecretStr | None:
    """Reject empty or whitespace-only SecretStr when provided (None remains allowed)."""
    if value is None:
        return None
    return require_non_blank_secret(value)


def reject_whitespace_secret(value: SecretStr) -> SecretStr:
    """Reject whitespace-only SecretStr values while allowing empty-string defaults."""
    raw = value.get_secret_value()
    if raw and not raw.strip():
        raise ValueError("Secret must not be whitespace-only")
    return value
