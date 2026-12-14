"""Integration test proving an order insert failure rolls stock back."""

from decimal import Decimal

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.order import Order
from app.models.product import Product
from app.schemas.products import ProductCreate
from app.services.products import create_product


def test_order_insert_failure_rolls_back_stock(
    app: FastAPI,
    engine: Engine,
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        product = create_product(
            session,
            ProductCreate(
                sku="ROLLBACK-TRIGGER-1",
                name="Rollback trigger product",
                price=Decimal("2.00"),
                stock_quantity=1,
            ),
        )
        product_id = product.id

    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE FUNCTION fail_order_insert_for_test() RETURNS trigger
            LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'forced order registration failure';
            END;
            $$
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TRIGGER fail_order_insert_for_test
            BEFORE INSERT ON orders
            FOR EACH ROW EXECUTE FUNCTION fail_order_insert_for_test()
            """
        )

    try:
        with TestClient(app, raise_server_exceptions=False) as failing_client:
            response = failing_client.post(
                "/api/v1/orders",
                json={"items": [{"product_id": product_id, "quantity": 1}]},
            )
    finally:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "DROP TRIGGER IF EXISTS fail_order_insert_for_test ON orders"
            )
            connection.exec_driver_sql("DROP FUNCTION IF EXISTS fail_order_insert_for_test()")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    with session_factory() as session:
        stock = session.scalar(select(Product.stock_quantity).where(Product.id == product_id))
        order_count = session.scalar(select(func.count()).select_from(Order))

    assert stock == 1
    assert order_count == 0
