"""Order business operations and inventory transaction boundary."""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import InsufficientStockError, OrderNotFoundError, ProductNotFoundError
from app.models.order import Order
from app.models.order_item import OrderItem
from app.repositories import orders as order_repository
from app.repositories import products as product_repository
from app.schemas.orders import (
    OrderCreate,
    OrderItemRead,
    OrderList,
    OrderRead,
)


def _serialize_order(order: Order) -> OrderRead:
    """Build a response using each line's price snapshot."""

    items = [
        OrderItemRead(
            product_id=item.product_id,
            quantity=item.quantity,
            unit_price=item.unit_price,
            line_total=item.unit_price * item.quantity,
        )
        for item in order.items
    ]
    total = sum((item.line_total for item in items), start=Decimal("0.00"))
    return OrderRead(id=order.id, created_at=order.created_at, items=items, total_amount=total)


def create_order(session: Session, payload: OrderCreate) -> OrderRead:
    """Decrement stock and register an order inside one database transaction."""

    quantities = {item.product_id: item.quantity for item in payload.items}
    prices: dict[int, Decimal] = {}
    with session.begin():
        # A stable lock order reduces deadlock risk for overlapping multi-product orders.
        for product_id in sorted(quantities):
            quantity = quantities[product_id]
            price = product_repository.decrease_stock_if_available(
                session, product_id=product_id, quantity=quantity
            )
            if price is None:
                if product_repository.get_product(session, product_id) is None:
                    raise ProductNotFoundError(product_id)
                raise InsufficientStockError(product_id, quantity)
            prices[product_id] = price

        lines = [
            OrderItem(product_id=product_id, quantity=quantity, unit_price=prices[product_id])
            for product_id, quantity in quantities.items()
        ]
        order = order_repository.add_order(session, lines)
        result = _serialize_order(order)
    return result


def list_order_history(session: Session, *, limit: int, offset: int) -> OrderList:
    """Return recent order history with line-price snapshots."""

    orders, total = order_repository.list_orders(session, limit=limit, offset=offset)
    return OrderList(
        items=[_serialize_order(order) for order in orders],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_order(session: Session, order_id: int) -> OrderRead:
    """Return one order with its line items."""

    order = order_repository.get_order(session, order_id)
    if order is None:
        raise OrderNotFoundError(order_id)
    return _serialize_order(order)
