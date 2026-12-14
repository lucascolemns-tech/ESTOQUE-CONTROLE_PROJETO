"""Product HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.schemas.errors import ErrorResponse
from app.schemas.products import ProductCreate, ProductList, ProductRead, ProductUpdate
from app.services import products as product_service

router = APIRouter(prefix="/products", tags=["products"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a product",
    description="Add a product with its initial price and available stock quantity.",
    responses={409: {"model": ErrorResponse, "description": "SKU already exists"}},
)
def create_product(payload: ProductCreate, session: SessionDependency) -> ProductRead:
    """Create one product."""

    return product_service.create_product(session, payload)


@router.get(
    "",
    response_model=ProductList,
    summary="List products",
    description="Return products ordered by ID with offset-based pagination.",
)
def list_products(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum results (1–100)")] = 20,
    offset: Annotated[int, Query(ge=0, description="Number of results to skip")] = 0,
) -> ProductList:
    """Return one page of products."""

    return product_service.list_products_page(session, limit=limit, offset=offset)


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="Get a product",
    description="Return one product by its database ID.",
    responses={404: {"model": ErrorResponse, "description": "Product does not exist"}},
)
def get_product(product_id: int, session: SessionDependency) -> ProductRead:
    """Return one product."""

    return product_service.get_product(session, product_id)


@router.patch(
    "/{product_id}",
    response_model=ProductRead,
    summary="Update a product",
    description="Partially update product details, price, or inventory quantity.",
    responses={
        404: {"model": ErrorResponse, "description": "Product does not exist"},
        409: {"model": ErrorResponse, "description": "SKU already exists"},
    },
)
def update_product(
    product_id: int, payload: ProductUpdate, session: SessionDependency
) -> ProductRead:
    """Apply one product update."""

    return product_service.update_product(session, product_id, payload)
