"""Product and order endpoint integration tests."""

from decimal import Decimal

from fastapi.testclient import TestClient


def _create_product(client: TestClient, *, sku: str, stock: int, price: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/products",
        json={
            "sku": sku,
            "name": f"Product {sku}",
            "price": price,
            "stock_quantity": stock,
        },
    )
    assert response.status_code == 201
    return response.json()


def test_product_create_list_get_and_update(client: TestClient) -> None:
    created = _create_product(client, sku="API-ITEM-1", stock=7, price="4.20")
    product_id = created["id"]

    assert client.get(f"/api/v1/products/{product_id}").json()["sku"] == "API-ITEM-1"
    updated = client.patch(
        f"/api/v1/products/{product_id}",
        json={"stock_quantity": 9, "price": "5.00"},
    )
    page = client.get("/api/v1/products?limit=10&offset=0")

    assert updated.status_code == 200
    assert updated.json()["stock_quantity"] == 9
    assert updated.json()["price"] == "5.00"
    assert page.json()["total"] == 1
    assert page.json()["items"][0]["id"] == product_id


def test_order_create_and_history_keep_purchase_price(client: TestClient) -> None:
    created = _create_product(client, sku="ORDER-API-1", stock=3, price="8.75")
    product_id = created["id"]
    response = client.post(
        "/api/v1/orders",
        json={"items": [{"product_id": product_id, "quantity": 2}]},
    )
    client.patch(f"/api/v1/products/{product_id}", json={"price": "9.50"})

    assert response.status_code == 201
    order = response.json()
    assert Decimal(order["total_amount"]) == Decimal("17.50")
    assert client.get(f"/api/v1/products/{product_id}").json()["stock_quantity"] == 1
    history = client.get("/api/v1/orders?limit=10&offset=0").json()
    assert history["total"] == 1
    assert history["items"][0]["items"][0]["unit_price"] == "8.75"
    assert client.get(f"/api/v1/orders/{order['id']}").json()["id"] == order["id"]


def test_insufficient_stock_uses_consistent_conflict_error(client: TestClient) -> None:
    created = _create_product(client, sku="NO-STOCK-1", stock=0, price="1.00")
    response = client.post(
        "/api/v1/orders",
        json={"items": [{"product_id": created["id"], "quantity": 1}]},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "insufficient_stock"
    assert response.json()["error"]["details"]["product_id"] == created["id"]


def test_validation_error_has_consistent_envelope(client: TestClient) -> None:
    response = client.post(
        "/api/v1/products",
        json={"sku": "bad sku", "name": "Invalid", "price": "-1", "stock_quantity": -2},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert isinstance(response.json()["error"]["details"], list)
