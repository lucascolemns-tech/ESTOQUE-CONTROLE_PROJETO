"""Environment-backed application settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings shared by the API, Alembic, and tests."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Estoque e Pedidos"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://inventory:inventory_dev@localhost:5432/inventory"
    seed_demo_data: bool = False
