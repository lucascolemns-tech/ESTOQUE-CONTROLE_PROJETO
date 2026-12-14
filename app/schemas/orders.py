"""Order request and response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OrderLineCreate(BaseModel):
    """Product and quantity requested for one order line."""

    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=2_147_483_647)


class OrderCreate(BaseModel):
    """One or more distinct products to purchase."""

    items: list[OrderLineCreate] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_distinct_products(self) -> OrderCreate:
        """Keep one line per product so inventory is decremented once per item."""

        product_ids = [item.product_id for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Each product may appear only once in an order.")
        return self


class OrderItemRead(BaseModel):
    """An order line including its historical price."""

    model_config = ConfigDict(from_attributes=True)

    product_id: int
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderRead(BaseModel):
    """Order representation with a total derived from its line items."""

    id: int
    created_at: datetime
    items: list[OrderItemRead]
    total_amount: Decimal


class OrderList(BaseModel):
    """Paginated order history."""

    items: list[OrderRead]
    total: int
    limit: int
    offset: int
