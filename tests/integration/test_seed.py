"""Demo catalog seeding tests."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models.product import Product
from app.seed import seed_demo_products


def test_demo_seed_adds_six_products_once(
    session_factory: sessionmaker[Session],
) -> None:
    first_run = seed_demo_products(session_factory)
    second_run = seed_demo_products(session_factory)
    with session_factory() as session:
        count = session.scalar(select(func.count()).select_from(Product))

    assert first_run == 6
    assert second_run == 0
    assert count == 6
