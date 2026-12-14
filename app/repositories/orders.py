"""Order persistence queries."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.order import Order
from app.models.order_item import OrderItem


def add_order(session: Session, items: list[OrderItem]) -> Order:
    """Add an order and its lines, then flush within the caller's transaction."""

    order = Order(items=items)
    session.add(order)
    session.flush()
    return order


def get_order(session: Session, order_id: int) -> Order | None:
    """Load an order and all its lines."""

    statement = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items))
    )
    return session.scalars(statement).one_or_none()


def list_orders(session: Session, *, limit: int, offset: int) -> tuple[list[Order], int]:
    """Return recent orders and their lines along with the full count."""

    total = session.scalar(select(func.count()).select_from(Order)) or 0
    statement = (
        select(Order)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(session.scalars(statement).all()), total
