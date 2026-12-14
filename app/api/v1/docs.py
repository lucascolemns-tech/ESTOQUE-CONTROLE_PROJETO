"""Reusable Portuguese OpenAPI examples and error response documentation."""

from typing import Any

from app.schemas.errors import ErrorResponse

PRODUCT_CREATE_EXAMPLES: dict[str, Any] = {
    "teclado": {
        "summary": "Teclado mecânico",
        "description": "Cadastro de um produto com estoque disponível.",
        "value": {
            "sku": "KB-001",
            "name": "Teclado mecânico",
            "description": "Teclado compacto com conexão USB-C.",
            "price": "249.90",
            "stock_quantity": 18,
        },
    },
    "sem_estoque": {
        "summary": "Produto sem unidades",
        "description": "É permitido cadastrar um produto que ainda não tem estoque.",
        "value": {
            "sku": "MN-003",
            "name": "Monitor 27 polegadas",
            "description": "Monitor Full HD para trabalho e estudo.",
            "price": "899.00",
            "stock_quantity": 0,
        },
    },
}

ORDER_CREATE_EXAMPLES: dict[str, Any] = {
    "pedido_valido": {
        "summary": "Compra aprovada",
        "description": "Pedido de uma unidade do produto de exemplo KB-001.",
        "value": {"items": [{"product_id": 1, "quantity": 1}]},
    },
    "estoque_insuficiente": {
        "summary": "Estoque insuficiente",
        "description": "Se o produto não tiver 99 unidades, a API responde com HTTP 409.",
        "value": {"items": [{"product_id": 1, "quantity": 99}]},
    },
}

ERROR_CASES: dict[str, tuple[int, str, str, dict[str, Any]]] = {
    "product_not_found": (
        404,
        "Produto não encontrado",
        "product_not_found",
        {
            "error": {
                "code": "product_not_found",
                "message": "Product 999 was not found.",
                "details": {"product_id": 999},
            }
        },
    ),
    "order_not_found": (
        404,
        "Pedido não encontrado",
        "order_not_found",
        {
            "error": {
                "code": "order_not_found",
                "message": "Order 999 was not found.",
                "details": {"order_id": 999},
            }
        },
    ),
    "duplicate_sku": (
        409,
        "SKU já cadastrado",
        "duplicate_sku",
        {
            "error": {
                "code": "duplicate_sku",
                "message": "A product with SKU 'KB-001' already exists.",
                "details": {"sku": "KB-001"},
            }
        },
    ),
    "insufficient_stock": (
        409,
        "Estoque insuficiente",
        "insufficient_stock",
        {
            "error": {
                "code": "insufficient_stock",
                "message": "There is not enough stock for product 1.",
                "details": {"product_id": 1, "requested_quantity": 99},
            }
        },
    ),
    "validation_error": (
        422,
        "Dados inválidos",
        "validation_error",
        {
            "error": {
                "code": "validation_error",
                "message": "The request contains invalid fields.",
                "details": [
                    {
                        "location": ["body", "price"],
                        "message": "Input should be greater than or equal to 0",
                        "type": "greater_than_equal",
                    }
                ],
            }
        },
    ),
}


def error_responses(*case_names: str) -> dict[int | str, dict[str, Any]]:
    """Create documented error responses using the API's existing error envelope."""

    responses: dict[int | str, dict[str, Any]] = {}
    for case_name in case_names:
        status_code, summary, example_name, value = ERROR_CASES[case_name]
        responses[status_code] = {
            "model": ErrorResponse,
            "description": summary,
            "content": {
                "application/json": {
                    "examples": {example_name: {"summary": summary, "value": value}}
                }
            },
        }
    return responses
