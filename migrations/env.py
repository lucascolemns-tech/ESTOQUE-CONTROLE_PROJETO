"""Alembic migration environment."""

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool

from app import models  # noqa: F401 - import models so metadata is complete
from app.core.config import Settings
from app.db.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

configured_url = (
    config.attributes.get("database_url")
    or os.environ.get("DATABASE_URL")
    or Settings().database_url
)
config.set_main_option("sqlalchemy.url", str(configured_url).replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating a DBAPI connection."""

    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using a short-lived synchronous connection."""

    url = config.get_main_option("sqlalchemy.url")
    if url is None:
        raise RuntimeError("Alembic requires a database URL to run migrations.")
    connectable = create_engine(
        url,
        poolclass=NullPool,
        pool_pre_ping=True,
    )
    with connectable.connect() as connection:
        _run_with_connection(connection)
    connectable.dispose()


def _run_with_connection(connection: Connection) -> None:
    """Configure Alembic against the provided connection."""

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
