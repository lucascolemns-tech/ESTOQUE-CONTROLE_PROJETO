"""Idempotent demonstration data for local portfolio runs."""

from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import DuplicateSKUError
from app.models.product import Product
from app.schemas.products import ProductCreate
from app.services.products import create_product

DEMO_PRODUCTS: Sequence[ProductCreate] = (
    ProductCreate(
        sku="KB-001",
        name="Teclado mecânico",
        description="Teclado compacto com conexão USB-C.",
        price=Decimal("249.90"),
        stock_quantity=18,
    ),
    ProductCreate(
        sku="MS-002",
        name="Mouse sem fio",
        description="Mouse ergonômico com conexão Bluetooth.",
        price=Decimal("89.90"),
        stock_quantity=24,
    ),
    ProductCreate(
        sku="MN-003",
        name="Monitor 27 polegadas",
        description="Monitor Full HD para trabalho e estudo.",
        price=Decimal("899.00"),
        stock_quantity=6,
    ),
    ProductCreate(
        sku="HS-004",
        name="Headset USB",
        description="Headset confortável com microfone integrado.",
        price=Decimal("159.50"),
        stock_quantity=12,
    ),
    ProductCreate(
        sku="WC-005",
        name="Webcam HD",
        description="Webcam 1080p para chamadas de vídeo.",
        price=Decimal("219.00"),
        stock_quantity=9,
    ),
    ProductCreate(
        sku="ST-006",
        name="Suporte articulado",
        description="Suporte de mesa ajustável para monitor.",
        price=Decimal("139.90"),
        stock_quantity=11,
    ),
)


def seed_demo_products(session_factory: sessionmaker[Session]) -> int:
    """Insert missing sample SKUs and return the number of products added."""

    with session_factory() as session:
        existing_skus = set(session.scalars(select(Product.sku)).all())

    added = 0
    with session_factory() as session:
        for payload in DEMO_PRODUCTS:
            if payload.sku in existing_skus:
                continue
            try:
                create_product(session, payload)
            except DuplicateSKUError:
                # Another app process may have inserted this SKU during startup.
                continue
            existing_skus.add(payload.sku)
            added += 1
    return added


def main() -> None:
    """Allow demo data to be loaded manually with ``python -m app.seed``."""

    settings = Settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    factory = sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )
    try:
        added = seed_demo_products(factory)
        print(f"Demonstração pronta: {added} produto(s) adicionado(s).")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
