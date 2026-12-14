"""Product persistence queries."""

from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.product import Product


def add_product(session: Session, product: Product) -> Product:
    """Add a product and flush so database constraints are checked immediately."""

    session.add(product)
    session.flush()
    return product


def get_product(session: Session, product_id: int) -> Product | None:
    """Find one product by its primary key."""

    return session.get(Product, product_id)


def list_products(session: Session, *, limit: int, offset: int) -> tuple[list[Product], int]:
    """Return one ordered product page and the full result count."""

    total = session.scalar(select(func.count()).select_from(Product)) or 0
    statement = select(Product).order_by(Product.id).offset(offset).limit(limit)
    return list(session.scalars(statement).all()), total


def decrease_stock_if_available(
    session: Session, *, product_id: int, quantity: int
) -> Decimal | None:
    """Atomically subtract stock only when the row has enough units."""

    statement = (
        update(Product)
        .where(Product.id == product_id, Product.stock_quantity >= quantity)
        .values(stock_quantity=Product.stock_quantity - quantity)
        .returning(Product.price)
        .execution_options(synchronize_session=False)
    )
    return session.execute(statement).scalar_one_or_none()


def update_product_fields(session: Session, product: Product, fields: dict[str, object]) -> Product:
    """Apply validated product changes and flush them to PostgreSQL."""

    for field, value in fields.items():
        setattr(product, field, value)
    session.flush()
    return product
