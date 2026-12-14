"""Version 1 route registry."""

from fastapi import APIRouter

from app.api.v1.routes import orders, products

router = APIRouter()
router.include_router(products.router)
router.include_router(orders.router)
