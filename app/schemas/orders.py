"""Order request and response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class OrderLineCreate(BaseModel):
    """Produto e quantidade de um item do pedido."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"product_id": 1, "quantity": 1}]})

    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=2_147_483_647)


class OrderCreate(BaseModel):
    """Um ou mais produtos diferentes para comprar."""

    model_config = ConfigDict(
        json_schema_extra={"examples": [{"items": [{"product_id": 1, "quantity": 1}]}]}
    )

    items: list[OrderLineCreate] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_distinct_products(self) -> OrderCreate:
        """Keep one line per product so inventory is decremented once per item."""

        product_ids = [item.product_id for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Each product may appear only once in an order.")
        return self


class OrderItemRead(BaseModel):
    """Item do pedido com o preço registrado no momento da compra."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "product_id": 1,
                    "quantity": 1,
                    "unit_price": "249.90",
                    "line_total": "249.90",
                }
            ]
        },
    )

    product_id: int
    quantity: int
    unit_price: Decimal = Field(
        description="Preço unitário em reais, retornado como string.", examples=["249.90"]
    )
    line_total: Decimal = Field(
        description="Subtotal do item em reais, retornado como string.", examples=["249.90"]
    )


class OrderRead(BaseModel):
    """Pedido com total calculado a partir dos itens."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": 101,
                    "created_at": "2026-12-14T12:05:00Z",
                    "items": [
                        {
                            "product_id": 1,
                            "quantity": 1,
                            "unit_price": "249.90",
                            "line_total": "249.90",
                        }
                    ],
                    "total_amount": "249.90",
                }
            ]
        }
    )

    id: int
    created_at: datetime
    items: list[OrderItemRead]
    total_amount: Decimal = Field(
        description="Total em reais, retornado como string.", examples=["249.90"]
    )


class OrderList(BaseModel):
    """Histórico paginado de pedidos."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {
                            "id": 101,
                            "created_at": "2026-12-14T12:05:00Z",
                            "items": [
                                {
                                    "product_id": 1,
                                    "quantity": 1,
                                    "unit_price": "249.90",
                                    "line_total": "249.90",
                                }
                            ],
                            "total_amount": "249.90",
                        }
                    ],
                    "total": 1,
                    "limit": 20,
                    "offset": 0,
                }
            ]
        }
    )

    items: list[OrderRead]
    total: int
    limit: int
    offset: int
