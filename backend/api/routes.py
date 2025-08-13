# backend/api/routes.py
from fastapi import APIRouter
from backend.api.chat import router as chat_router
# ADD: import products router
from backend.api.products import router as products_router
from backend.api.orders import router as orders_router

router = APIRouter()

# Register chat routes at /api/chat
router.include_router(chat_router, prefix="/chat", tags=["Chat"])
# Products are now handled through the agents system
# Register orders routes at /api/checkout
router.include_router(orders_router, tags=["Orders"])
