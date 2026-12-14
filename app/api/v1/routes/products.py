"""Product HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.v1.docs import PRODUCT_CREATE_EXAMPLES, error_responses
from app.db.session import get_session
from app.schemas.products import ProductCreate, ProductList, ProductRead, ProductUpdate
from app.services import products as product_service

router = APIRouter(prefix="/products", tags=["🛍️ Produtos"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar produto",
    description="Cadastre um produto com preço e quantidade inicial.",
    responses=error_responses("duplicate_sku", "validation_error"),
)
def create_product(
    payload: Annotated[ProductCreate, Body(openapi_examples=PRODUCT_CREATE_EXAMPLES)],
    session: SessionDependency,
) -> ProductRead:
    """Cadastrar um produto."""

    return product_service.create_product(session, payload)


@router.get(
    "",
    response_model=ProductList,
    summary="Listar produtos",
    description="Consulte o catálogo com paginação por limite e deslocamento.",
)
def list_products(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100, description="Máximo de resultados (1 a 100).")] = 20,
    offset: Annotated[int, Query(ge=0, description="Quantidade de resultados a pular.")] = 0,
) -> ProductList:
    """Listar uma página de produtos."""

    return product_service.list_products_page(session, limit=limit, offset=offset)


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="Ver produto",
    description="Consulte os dados de um produto pelo ID.",
    responses=error_responses("product_not_found", "validation_error"),
)
def get_product(product_id: int, session: SessionDependency) -> ProductRead:
    """Consultar um produto."""

    return product_service.get_product(session, product_id)


@router.patch(
    "/{product_id}",
    response_model=ProductRead,
    summary="Atualizar produto",
    description="Altere os dados, o preço ou a quantidade em estoque.",
    responses=error_responses("product_not_found", "duplicate_sku", "validation_error"),
)
def update_product(
    product_id: int, payload: ProductUpdate, session: SessionDependency
) -> ProductRead:
    """Atualizar os dados de um produto."""

    return product_service.update_product(session, product_id, payload)
