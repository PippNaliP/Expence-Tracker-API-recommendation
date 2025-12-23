from fastapi import APIRouter

from app.api.v1 import auth, categories, transactions, statistics


router = APIRouter(prefix="/api/v1")

# Include all v1 routers
router.include_router(auth.router)
router.include_router(categories.router)
router.include_router(transactions.router)
router.include_router(statistics.router)

