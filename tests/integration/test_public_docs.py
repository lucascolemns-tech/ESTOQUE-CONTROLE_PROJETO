"""Public landing page and OpenAPI presentation tests."""

from fastapi.testclient import TestClient


def test_landing_page_and_static_brand_assets(client: TestClient) -> None:
    landing = client.get("/")
    stylesheet = client.get("/static/site.css")
    favicon = client.get("/static/favicon.svg")

    assert landing.status_code == 200
    assert 'lang="pt-BR"' in landing.text
    assert "Estoque em ordem." in landing.text
    assert 'href="/painel"' in landing.text
    assert 'href="/docs"' in landing.text
    assert 'href="/redoc"' not in landing.text
    assert client.get("/redoc").status_code == 404
    assert stylesheet.status_code == 200
    assert "feature-grid" in stylesheet.text
    assert favicon.status_code == 200
    assert "image/svg+xml" in favicon.headers["content-type"]


def test_openapi_is_portuguese_and_keeps_existing_api_paths(client: TestClient) -> None:
    response = client.get("/openapi.json")
    schema = response.json()

    assert response.status_code == 200
    assert schema["info"]["title"] == "Estoque e Pedidos"
    assert "Comece em 3 passos" in schema["info"]["description"]
    assert schema["info"]["summary"].startswith("Gerencie produtos")
    assert schema["info"]["contact"]["name"]
    assert schema["info"]["license"]["name"] == "MIT"
    assert schema["info"]["version"] == "0.1.0"
    assert {tag["name"] for tag in schema["tags"]} == {
        "🛍️ Produtos",
        "📦 Pedidos",
        "💚 Saúde",
    }
    assert set(schema["paths"]) == {
        "/api/v1/products",
        "/api/v1/products/{product_id}",
        "/api/v1/orders",
        "/api/v1/orders/{order_id}",
        "/health",
    }
    assert "/" not in schema["paths"]
    assert "/painel" not in schema["paths"]


def test_openapi_has_request_examples_and_error_envelopes(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    product_create = schema["paths"]["/api/v1/products"]["post"]
    order_create = schema["paths"]["/api/v1/orders"]["post"]

    product_examples = product_create["requestBody"]["content"]["application/json"]["examples"]
    order_examples = order_create["requestBody"]["content"]["application/json"]["examples"]
    assert "teclado" in product_examples
    assert "sem_estoque" in product_examples
    assert product_examples["teclado"]["value"]["price"] == "249.90"
    assert "pedido_valido" in order_examples
    assert "estoque_insuficiente" in order_examples
    assert order_create["responses"]["404"]["content"]["application/json"]["examples"]
    assert order_create["responses"]["409"]["content"]["application/json"]["examples"]
    assert order_create["responses"]["422"]["content"]["application/json"]["examples"]

    components = schema["components"]["schemas"]
    assert components["ProductCreate"]["examples"]
    assert components["ProductRead"]["examples"]
    assert components["ProductList"]["examples"]
    assert components["OrderCreate"]["examples"]
    assert components["OrderRead"]["examples"]
    assert components["OrderList"]["examples"]
    assert components["ErrorResponse"]["examples"]


def test_swagger_ui_uses_requested_settings_and_custom_theme(client: TestClient) -> None:
    response = client.get("/docs")

    assert response.status_code == 200
    assert "/static/swagger-ui.css" in response.text
    assert "/static/favicon.svg" in response.text
    assert '"docExpansion": "none"' in response.text
    assert '"defaultModelsExpandDepth": -1' in response.text
    assert '"displayRequestDuration": true' in response.text
    assert '"tryItOutEnabled": true' in response.text
    assert '"filter": true' in response.text
