"""Shared fixtures for tests backed by a real PostgreSQL database."""

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEST_DATABASE_URL = (
    "postgresql+psycopg://inventory:inventory_test@localhost:5433/inventory_test"
)


@pytest.fixture(scope="session")
def test_database_url() -> str:
    """Return the dedicated PostgreSQL test database URL."""

    return os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)


@pytest.fixture(scope="session")
def engine(test_database_url: str) -> Generator[Engine]:
    """Run Alembic once, then share the PostgreSQL engine for this test session."""

    database_engine = create_engine(test_database_url, pool_pre_ping=True, pool_size=10)
    alembic_config = Config(str(PROJECT_ROOT / "alembic.ini"))
    alembic_config.attributes["database_url"] = test_database_url
    command.upgrade(alembic_config, "head")
    try:
        yield database_engine
    finally:
        database_engine.dispose()


@pytest.fixture(scope="session")
def session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create independent sessions for service calls and concurrent requests."""

    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(autouse=True)
def clean_database(engine: Engine) -> Generator[None]:
    """Give each test empty tables in the dedicated test database."""

    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE order_items, orders, products RESTART IDENTITY CASCADE")
        )
    yield


@pytest.fixture
def db_session(session_factory: sessionmaker[Session]) -> Generator[Session]:
    """Provide a real PostgreSQL session for service-layer tests."""

    with session_factory() as session:
        yield session


@pytest.fixture
def app(test_database_url: str, session_factory: sessionmaker[Session]) -> FastAPI:
    """Create an application instance wired to the test database."""

    settings = Settings(database_url=test_database_url, seed_demo_data=False)
    return create_app(settings=settings, session_factory=session_factory)


@pytest.fixture
def client(app: FastAPI) -> Generator[TestClient]:
    """Provide the HTTP test client."""

    with TestClient(app) as test_client:
        yield test_client
