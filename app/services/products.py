"""Product business operations."""

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import DuplicateSKUError, ProductNotFoundError
from app.models.product import Product
from app.repositories import products as product_repository
from app.schemas.products import ProductCreate, ProductList, ProductRead, ProductUpdate


def _is_duplicate_sku(error: IntegrityError) -> bool:
    """Recognize only the named SKU uniqueness constraint."""

    original = error.orig
    diagnostic = getattr(original, "diag", None)
    return getattr(diagnostic, "constraint_name", None) == "uq_products_sku"


def create_product(session: Session, payload: ProductCreate) -> ProductRead:
    """Create a product while translating a SKU race into a conflict response."""

    product = Product(**payload.model_dump())
    try:
        with session.begin():
            product_repository.add_product(session, product)
            result = ProductRead.model_validate(product)
        return result
    except IntegrityError as error:
        if _is_duplicate_sku(error):
            raise DuplicateSKUError(payload.sku) from error
        raise


def list_products_page(session: Session, *, limit: int, offset: int) -> ProductList:
    """Return a page of products."""

    products, total = product_repository.list_products(session, limit=limit, offset=offset)
    return ProductList(
        items=[ProductRead.model_validate(product) for product in products],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_product(session: Session, product_id: int) -> ProductRead:
    """Return one product or raise a domain not-found error."""

    product = product_repository.get_product(session, product_id)
    if product is None:
        raise ProductNotFoundError(product_id)
    return ProductRead.model_validate(product)


def update_product(
    session: Session, product_id: int, payload: ProductUpdate
) -> ProductRead:
    """Apply a partial product update in one transaction."""

    fields: dict[str, Any] = payload.model_dump(exclude_unset=True)
    try:
        with session.begin():
            product = product_repository.get_product(session, product_id)
            if product is None:
                raise ProductNotFoundError(product_id)
            product_repository.update_product_fields(session, product, fields)
            result = ProductRead.model_validate(product)
        return result
    except IntegrityError as error:
        if _is_duplicate_sku(error):
            raise DuplicateSKUError(str(fields["sku"])) from error
        raise
