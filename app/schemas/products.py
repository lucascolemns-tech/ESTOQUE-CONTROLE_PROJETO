"""Product request and response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductCreate(BaseModel):
    """Fields required to add a product to inventory."""

    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    stock_quantity: int = Field(ge=0, le=9_223_372_036_854_775_807)


class ProductUpdate(BaseModel):
    """Fields that may be changed on a product."""

    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    )
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0, le=9_223_372_036_854_775_807)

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
    """Product representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    description: str | None
    price: Decimal
    stock_quantity: int
    created_at: datetime
    updated_at: datetime


class ProductList(BaseModel):
    """Paginated product collection."""

    items: list[ProductRead]
    total: int
    limit: int
    offset: int
