"""Order HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.schemas.errors import ErrorResponse
from app.schemas.orders import OrderCreate, OrderList, OrderRead
from app.services import orders as order_service

router = APIRouter(prefix="/orders", tags=["orders"])
SessionDependency = Annotated[Session, Depends(get_session)]


@router.post(
    "",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an order",
    description=(
        "Place an order for one or more products. Stock reduction and order registration "
        "are committed together; insufficient stock returns 409."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "A product does not exist"},
        409: {"model": ErrorResponse, "description": "Insufficient stock"},
    },
)
def create_order(payload: OrderCreate, session: SessionDependency) -> OrderRead:
    """Place an order and reserve its stock atomically."""

    return order_service.create_order(session, payload)


@router.get(
    "",
    response_model=OrderList,
    summary="Get order history",
    description="Return recent orders and their line-item price snapshots.",
)
def list_orders(
    session: SessionDependency,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum results (1–100)")] = 20,
    offset: Annotated[int, Query(ge=0, description="Number of results to skip")] = 0,
) -> OrderList:
    """Return recent order history."""

    return order_service.list_order_history(session, limit=limit, offset=offset)


@router.get(
    "/{order_id}",
    response_model=OrderRead,
    summary="Get an order",
    description="Return one order with its historical line prices.",
    responses={404: {"model": ErrorResponse, "description": "Order does not exist"}},
)
def get_order(order_id: int, session: SessionDependency) -> OrderRead:
    """Return one order."""

    return order_service.get_order(session, order_id)
