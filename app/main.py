"""FastAPI application factory and shared exception handlers."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import router as v1_router
from app.core.config import Settings
from app.core.errors import DomainError
from app.schemas.errors import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | list[dict[str, Any]] | None = None,
) -> JSONResponse:
    """Build the consistent public error envelope."""

    response = ErrorResponse(
        error=ErrorDetail(code=code, message=message, details=details)
    )
    return JSONResponse(status_code=status_code, content=jsonable_encoder(response))


def create_app(
    settings: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    """Create the API and its database session factory."""

    configured = settings or Settings()
    engine: Engine | None = None
    if session_factory is None:
        engine = create_engine(
            configured.database_url,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
        )
        session_factory = sessionmaker(
            bind=engine,
            class_=Session,
            autoflush=False,
            expire_on_commit=False,
        )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if engine is not None:
            engine.dispose()

    app = FastAPI(
        title=configured.app_name,
        version="0.1.0",
        description=(
            "Inventory and order management API. PostgreSQL protects stock from overselling "
            "with an atomic conditional update inside the order transaction."
        ),
        openapi_tags=[
            {"name": "products", "description": "Product catalog and inventory."},
            {"name": "orders", "description": "Order creation and order history."},
        ],
        lifespan=lifespan,
    )
    app.state.session_factory = session_factory
    app.state.engine = engine
    app.include_router(v1_router, prefix="/api/v1")

    @app.get("/health", tags=["health"], summary="Health check")
    def health() -> dict[str, str]:
        """Report that the API process is accepting requests."""

        return {"status": "ok"}

    @app.exception_handler(DomainError)
    async def handle_domain_error(_: Request, error: DomainError) -> JSONResponse:
        return _error_response(
            status_code=error.status_code,
            code=error.code,
            message=error.message,
            details=error.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
        issues = [
            {"location": issue["loc"], "message": issue["msg"], "type": issue["type"]}
            for issue in error.errors()
        ]
        return _error_response(
            status_code=422,
            code="validation_error",
            message="The request contains invalid fields.",
            details=issues,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, error: StarletteHTTPException) -> JSONResponse:
        message = (
            error.detail
            if isinstance(error.detail, str)
            else "The request could not be handled."
        )
        return _error_response(
            status_code=error.status_code,
            code="http_error",
            message=message,
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(_: Request, error: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database operation failed", exc_info=error)
        return _error_response(
            status_code=500,
            code="internal_error",
            message="The request could not be completed.",
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
        logger.exception("Unhandled request error", exc_info=error)
        return _error_response(
            status_code=500,
            code="internal_error",
            message="The request could not be completed.",
        )

    return app


app = create_app()
