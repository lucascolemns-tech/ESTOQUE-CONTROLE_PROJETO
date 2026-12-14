"""Management panel delivery and API integration contract tests."""

from fastapi.testclient import TestClient


def test_panel_page_and_assets_are_served_in_portuguese(client: TestClient) -> None:
    page = client.get("/painel")
    stylesheet = client.get("/static/painel.css")
    script = client.get("/static/painel.js")

    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html")
    assert 'lang="pt-BR"' in page.text
    assert 'id="product-form"' in page.text
    assert 'id="order-form"' in page.text
    assert 'id="history-title"' in page.text
    assert stylesheet.status_code == 200
    assert "@media (max-width: 600px)" in stylesheet.text
    assert script.status_code == 200
    assert 'request("/api/v1/products?limit=100")' in script.text
    assert "request(`/api/v1/products/${productId}`)" in script.text
    assert 'request("/api/v1/orders?limit=100")' in script.text
    assert 'price: String(formData.get("price")).trim()' in script.text
    assert "insufficient_stock" in script.text


def test_panel_route_is_hidden_from_openapi(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    assert "/painel" not in schema["paths"]
