"""FastAPI application factory and shared exception handlers."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from app.api.v1.router import router as v1_router
from app.core.config import Settings
from app.core.errors import DomainError
from app.schemas.errors import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)
STATIC_DIRECTORY = Path(__file__).resolve().parent / "static"
SWAGGER_UI_PARAMETERS = {
    "docExpansion": "none",
    "defaultModelsExpandDepth": -1,
    "displayRequestDuration": True,
    "tryItOutEnabled": True,
    "filter": True,
    "syntaxHighlight": {"theme": "monokai"},
}


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | list[dict[str, Any]] | None = None,
) -> JSONResponse:
    """Build the consistent public error envelope."""

    response = ErrorResponse(error=ErrorDetail(code=code, message=message, details=details))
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
        if configured.seed_demo_data:
            from app.seed import seed_demo_products

            added = seed_demo_products(session_factory)
            logger.info("Dados de demonstração prontos; %s produtos novos adicionados.", added)
        yield
        if engine is not None:
            engine.dispose()

    app = FastAPI(
        title=configured.app_name,
        summary="Gerencie produtos, estoque e pedidos sem vender unidades que não existem.",
        version="0.1.0",
        description=(
            "Uma API simples para acompanhar produtos e pedidos com segurança.\n\n"
            "## Comece em 3 passos\n\n"
            "1. Crie um produto em `POST /api/v1/products`.\n"
            "2. Faça uma compra em `POST /api/v1/orders`.\n"
            "3. Consulte o histórico em `GET /api/v1/orders`.\n\n"
            "## Estoque protegido\n\n"
            "O PostgreSQL impede a venda acima do estoque com uma atualização condicional "
            "atômica, dentro da mesma transação que registra o pedido.\n\n"
        ),
        contact={"name": "Responsável pelo projeto"},
        license_info={"name": "MIT", "identifier": "MIT"},
        openapi_tags=[
            {
                "name": "🛍️ Produtos",
                "description": "Cadastre produtos e acompanhe as unidades disponíveis.",
            },
            {
                "name": "📦 Pedidos",
                "description": "Registre compras e consulte pedidos anteriores.",
            },
            {
                "name": "💚 Saúde",
                "description": "Confira se a API está respondendo.",
            },
        ],
        docs_url=None,
        redoc_url=None,
        lifespan=lifespan,
        swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
    )
    app.state.session_factory = session_factory
    app.state.engine = engine
    app.mount(
        "/static",
        StaticFiles(directory=STATIC_DIRECTORY),
        name="static",
    )
    app.include_router(v1_router, prefix="/api/v1")

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def landing_page() -> HTMLResponse:
        """Exibir a página visual de apresentação do projeto."""

        return HTMLResponse((STATIC_DIRECTORY / "index.html").read_text(encoding="utf-8"))

    @app.get("/painel", response_class=HTMLResponse, include_in_schema=False)
    def management_panel() -> HTMLResponse:
        """Exibir a interface de gerenciamento de produtos e pedidos."""

        return HTMLResponse((STATIC_DIRECTORY / "painel.html").read_text(encoding="utf-8"))

    @app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
    def custom_docs() -> HTMLResponse:
        """Servir o Swagger UI com tema e favicon próprios."""

        swagger_html = get_swagger_ui_html(
            openapi_url=app.openapi_url or "/openapi.json",
            title=f"{app.title} — Documentação da API",
            swagger_favicon_url="/static/favicon.svg",
            swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
        )
        html = bytes(swagger_html.body).decode("utf-8")
        theme_link = '<link rel="stylesheet" href="/static/swagger-ui.css" />'
        html = html.replace("</head>", f"{theme_link}</head>", 1)
        return HTMLResponse(html)

    @app.get(
        "/health",
        tags=["💚 Saúde"],
        summary="Status da API",
        description="Informa se a aplicação está pronta para receber chamadas.",
        responses={200: {"content": {"application/json": {"example": {"status": "ok"}}}}},
    )
    def health() -> dict[str, str]:
        """Informar se a API está respondendo."""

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
            error.detail if isinstance(error.detail, str) else "The request could not be handled."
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
