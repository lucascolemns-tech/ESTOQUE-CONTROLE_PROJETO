"""Order HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.v1.docs import ORDER_CREATE_EXAMPLES, error_responses
from app.db.session import get_session
from app.schemas.orders import OrderCreate, OrderList, OrderRead
from app.services import orders as order_service

router = APIRouter(prefix="/orders", tags=["📦 Pedidos"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar pedido",
    description="Compre um ou mais produtos. Estoque baixo retorna `409 Conflict`.",
    responses=error_responses("product_not_found", "insufficient_stock", "validation_error"),
)
def create_order(
    payload: Annotated[OrderCreate, Body(openapi_examples=ORDER_CREATE_EXAMPLES)],
    session: SessionDependency,
) -> OrderRead:
    """Registrar um pedido e baixar o estoque."""

    return order_service.create_order(session, payload)


@router.get(
    "",
    response_model=OrderList,
    summary="Ver histórico",
    description="Consulte os pedidos recentes e os preços registrados na compra.",
)
def list_orders(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100, description="Máximo de resultados (1 a 100).")] = 20,
    offset: Annotated[int, Query(ge=0, description="Quantidade de resultados a pular.")] = 0,
) -> OrderList:
    """Consultar o histórico recente."""

    return order_service.list_order_history(session, limit=limit, offset=offset)


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    summary="Ver pedido",
    description="Consulte os itens e o total de um pedido pelo ID.",
    responses=error_responses("order_not_found", "validation_error"),
)
def get_order(order_id: int, session: SessionDependency) -> OrderRead:
    """Consultar um pedido."""

    return order_service.get_order(session, order_id)
