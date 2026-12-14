"""Concurrent order integration test against PostgreSQL."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.order import Order
from app.models.product import Product
from app.schemas.products import ProductCreate
from app.services.products import create_product


def test_only_one_concurrent_customer_buys_the_last_unit(
    app: FastAPI, session_factory: sessionmaker[Session]
) -> None:
    with session_factory() as session:
        product = create_product(
            session,
            ProductCreate(
                sku="LAST-UNIT-1",
                name="Last unit",
                price=Decimal("10.00"),
                stock_quantity=1,
            ),
        )
        product_id = product.id

    number_of_customers = 16
    start_together = Barrier(number_of_customers)

    def purchase() -> int:
        with TestClient(app) as concurrent_client:
            start_together.wait(timeout=20)
            response = concurrent_client.post(
                "/api/v1/orders",
                json={"items": [{"product_id": product_id, "quantity": 1}]},
            )
            return response.status_code

    with ThreadPoolExecutor(max_workers=number_of_customers) as executor:
        statuses = list(executor.map(lambda _: purchase(), range(number_of_customers)))

    assert statuses.count(201) == 1
    assert statuses.count(409) == number_of_customers - 1
    with session_factory() as session:
        stock = session.scalar(select(Product.stock_quantity).where(Product.id == product_id))
        order_count = session.scalar(select(func.count()).select_from(Order))

    assert stock == 0
    assert stock is not None and stock >= 0
    assert order_count == 1
