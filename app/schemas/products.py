"""Product request and response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductCreate(BaseModel):
    """Dados necessários para cadastrar um produto."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "sku": "KB-001",
                    "name": "Teclado mecânico",
                    "description": "Teclado compacto com conexão USB-C.",
                    "price": "249.90",
                    "stock_quantity": 18,
                }
            ]
        },
    )

    sku: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
        description="Código único do produto.",
        examples=["KB-001"],
    )
    name: str = Field(min_length=1, max_length=200, examples=["Teclado mecânico"])
    description: str | None = Field(
        default=None,
        max_length=4000,
        examples=["Teclado compacto com conexão USB-C."],
    )
    price: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Preço em reais, representado como string para evitar arredondamento.",
        examples=["249.90"],
    )
    stock_quantity: int = Field(
        ge=0,
        le=9_223_372_036_854_775_807,
        description="Unidades disponíveis no estoque.",
        examples=[18],
    )


class ProductUpdate(BaseModel):
    """Fields that may be changed on a product."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"price": "259.90", "stock_quantity": 15}]},
    )

    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Preço em reais, representado como string.",
        examples=["259.90"],
    )
    stock_quantity: int | None = Field(
        default=None,
        ge=0,
        le=9_223_372_036_854_775_807,
        examples=[15],
    )

    @model_validator(mode="after")
    def validate_patch(self) -> ProductUpdate:
        """Require one change and reserve null for clearing the description."""

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        non_nullable = {"sku", "name", "price", "stock_quantity"}
        explicitly_null = [
            field
            for field in non_nullable
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if explicitly_null:
            raise ValueError(f"These fields cannot be null: {', '.join(sorted(explicitly_null))}.")
        return self


class ProductRead(BaseModel):
    """Representação de um produto retornada pela API."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "sku": "KB-001",
                    "name": "Teclado mecânico",
                    "description": "Teclado compacto com conexão USB-C.",
                    "price": "249.90",
                    "stock_quantity": 18,
                    "created_at": "2026-12-14T12:00:00Z",
                    "updated_at": "2026-12-14T12:00:00Z",
                }
            ]
        },
    )

    id: int
    sku: str
    name: str
    description: str | None
    price: Decimal = Field(
        description="Preço em reais, retornado como string para evitar arredondamento.",
        examples=["249.90"],
    )
    stock_quantity: int
    created_at: datetime
    updated_at: datetime


class ProductList(BaseModel):
    """Lista paginada de produtos."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {
                            "id": 1,
                            "sku": "KB-001",
                            "name": "Teclado mecânico",
                            "description": "Teclado compacto com conexão USB-C.",
                            "price": "249.90",
                            "stock_quantity": 18,
                            "created_at": "2026-12-14T12:00:00Z",
                            "updated_at": "2026-12-14T12:00:00Z",
                        }
                    ],
                    "total": 1,
                    "limit": 20,
                    "offset": 0,
                }
            ]
        }
    )

    items: list[ProductRead]
    total: int
    limit: int
    offset: int
