"""Tests for order service rules and transactional stock handling."""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import InsufficientStockError
from app.models.product import Product
from app.schemas.orders import OrderCreate, OrderLineCreate
from app.schemas.products import ProductCreate, ProductUpdate
from app.services import orders as order_service
from app.services import products as product_service


def _create_product(session: Session, *, sku: str, stock: int, price: str) -> int:
    product = product_service.create_product(
        session,
        ProductCreate(
            sku=sku,
            name=f"Product {sku}",
            price=Decimal(price),
            stock_quantity=stock,
        ),
    )
    return product.id


def test_create_order_decrements_stock_and_keeps_price_snapshot(db_session: Session) -> None:
    product_id = _create_product(db_session, sku="SNAPSHOT-1", stock=4, price="12.50")

    created = order_service.create_order(
        db_session,
        OrderCreate(items=[OrderLineCreate(product_id=product_id, quantity=2)]),
    )
    product_service.update_product(
        db_session,
        product_id,
        ProductUpdate(price=Decimal("15.00")),
    )
    history = order_service.list_order_history(db_session, limit=10, offset=0)

    assert created.total_amount == Decimal("25.00")
    assert history.items[0].items[0].unit_price == Decimal("12.50")
    assert history.items[0].total_amount == Decimal("25.00")
    assert product_service.get_product(db_session, product_id).stock_quantity == 2


def test_insufficient_line_rolls_back_earlier_stock_decrement(db_session: Session) -> None:
    first_id = _create_product(db_session, sku="ROLLBACK-A", stock=5, price="2.00")
    second_id = _create_product(db_session, sku="ROLLBACK-B", stock=1, price="3.00")

    with pytest.raises(InsufficientStockError):
        order_service.create_order(
            db_session,
            OrderCreate(
                items=[
                    OrderLineCreate(product_id=first_id, quantity=3),
                    OrderLineCreate(product_id=second_id, quantity=2),
                ]
            ),
        )

    assert db_session.scalar(
        select(Product.stock_quantity).where(Product.id == first_id)
    ) == 5
    assert db_session.scalar(
        select(Product.stock_quantity).where(Product.id == second_id)
    ) == 1
