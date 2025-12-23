from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.statistics import StatisticsSummary
from app.services import statistics as statistics_service
from app.api.dependencies import CurrentUser


router = APIRouter(prefix="/statistics", tags=["Statistics"])


@router.get("/summary", response_model=StatisticsSummary)
async def get_statistics_summary(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get financial statistics summary for the current user."""
    summary = await statistics_service.get_statistics_summary(db, current_user.id)
    return summary

