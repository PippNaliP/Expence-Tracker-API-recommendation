from fastapi import APIRouter

from app.api.v1 import auth, categories, transactions, statistics
from app.api.v1.recommendations import router as recommendations_router

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router)
router.include_router(categories.router)
router.include_router(transactions.router)
router.include_router(statistics.router)

router.include_router(recommendations_router, prefix="/recommendations", tags=["Recommendations"] )
