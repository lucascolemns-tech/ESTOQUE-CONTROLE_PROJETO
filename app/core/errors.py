"""Domain errors that the API translates into a stable error envelope."""

from typing import Any


class DomainError(Exception):
    """An expected business error safe to return to an API caller."""

    status_code = 400
    code = "business_rule_violation"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class ProductNotFoundError(DomainError):
    status_code = 404
    code = "product_not_found"

    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product {product_id} was not found.", details={"product_id": product_id})


class OrderNotFoundError(DomainError):
    status_code = 404
    code = "order_not_found"

    def __init__(self, order_id: int) -> None:
        super().__init__(f"Order {order_id} was not found.", details={"order_id": order_id})


class InsufficientStockError(DomainError):
    status_code = 409
    code = "insufficient_stock"

    def __init__(self, product_id: int, requested_quantity: int) -> None:
        super().__init__(
            f"There is not enough stock for product {product_id}.",
            details={"product_id": product_id, "requested_quantity": requested_quantity},
        )


class DuplicateSKUError(DomainError):
    status_code = 409
    code = "duplicate_sku"

    def __init__(self, sku: str) -> None:
        super().__init__(f"A product with SKU '{sku}' already exists.", details={"sku": sku})
