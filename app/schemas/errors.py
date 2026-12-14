"""Consistent API error response schemas."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class ErrorDetail(BaseModel):
    """Informação legível e identificável sobre um erro."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "code": "insufficient_stock",
                    "message": "There is not enough stock for product 1.",
                    "details": {"product_id": 1, "requested_quantity": 99},
                }
            ]
        }
    )

    code: str
    message: str
    details: dict[str, Any] | list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Envelope padrão usado nas respostas de erro da API."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "error": {
                        "code": "insufficient_stock",
                        "message": "There is not enough stock for product 1.",
                        "details": {"product_id": 1, "requested_quantity": 99},
                    }
                }
            ]
        }
    )

    error: ErrorDetail
