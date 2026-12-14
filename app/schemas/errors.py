"""Consistent API error response schemas."""

from typing import Any

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Machine-readable and human-readable error information."""

    code: str
    message: str
    details: dict[str, Any] | list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Envelope returned for all handled API errors."""

    error: ErrorDetail
