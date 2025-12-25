"""Recommendations API endpoints."""
from datetime import datetime
from typing import Annotated, Optional

import random
from dateutil.relativedelta import relativedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.dependencies import CurrentUser
from app.models.recommendation import Recommendation
from app.schemas.recommendation import RecommendationOut, RecommendationListResponse
from app.services.recommendations import (
    recalculate_recommendations_for_user,
)

router = APIRouter()  # prefix и tags задаются в app/api/v1/router.py


def get_current_month_bounds():
    """Возвращает начало и конец текущего месяца."""
    now = datetime.now()
    period_start = now.replace(day=1)
    period_end = (period_start + relativedelta(months=1)).replace(day=1) - relativedelta(days=1)
    return period_start.date(), period_end.date()


@router.get("", response_model=RecommendationListResponse)
async def list_recommendations(
    current_user: CurrentUser,                                      # сначала зависимости без дефолта
    db: Annotated[AsyncSession, Depends(get_db)],
    unread_only: bool = True,
    rec_type: Optional[str] = None,
):
    """
    Получить рекомендации для текущего пользователя.

    - **unread_only**: показывать только непрочитанные (по умолчанию True)
    - **rec_type**: фильтр по типу (overspend, saving, habit_report, edu_card)
    """
    user_id = current_user.id
    period_start, period_end = get_current_month_bounds()

    # Проверяем, есть ли рекомендации за текущий месяц
    query_existing = (
        select(Recommendation)
        .where(
            and_(
                Recommendation.user_id == user_id,
                Recommendation.period_start >= period_start,
                Recommendation.period_end <= period_end,
            )
        )
        .order_by(Recommendation.created_at.desc())
    )
    result = await db.execute(query_existing)
    existing = result.scalars().all()

    # Если рекомендаций за месяц нет — пересчитываем
    if not existing:
        await recalculate_recommendations_for_user(user_id, db)

    # Основной запрос с фильтрами
    query = select(Recommendation).where(Recommendation.user_id == user_id)

    if unread_only:
        query = query.where(Recommendation.is_read.is_(False))

    if rec_type:
        query = query.where(Recommendation.type == rec_type)

    query = query.order_by(Recommendation.created_at.desc())
    result = await db.execute(query)
    recommendations = result.scalars().all()

    # Подсчитываем непрочитанные
    unread_query = select(Recommendation).where(
        and_(
            Recommendation.user_id == user_id,
            Recommendation.is_read.is_(False),
        )
    )
    unread_result = await db.execute(unread_query)
    unread_count = len(unread_result.scalars().all())

    # Формируем вывод с category_name
    recs_out: list[RecommendationOut] = []
    for rec in recommendations:
        rec_dict = {
            "id": rec.id,
            "type": rec.type,
            "title": rec.title,
            "message": rec.message,
            "period_start": rec.period_start,
            "period_end": rec.period_end,
            "created_at": rec.created_at,
            "is_read": rec.is_read,
            "user_id": rec.user_id,
            "category_id": rec.category_id,
            "category_name": rec.category.name if rec.category else None,
        }
        recs_out.append(RecommendationOut(**rec_dict))

    return RecommendationListResponse(
        total=len(recs_out),
        unread_count=unread_count,
        recommendations=recs_out,
    )


@router.patch("/{rec_id}/read", response_model=RecommendationOut)
async def mark_recommendation_read(
    rec_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Пометить рекомендацию как прочитанную для текущего пользователя."""
    user_id = current_user.id

    query = select(Recommendation).where(
        and_(
            Recommendation.id == rec_id,
            Recommendation.user_id == user_id,
        )
    )
    result = await db.execute(query)
    recommendation = result.scalars().first()

    if not recommendation:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    recommendation.is_read = True
    db.add(recommendation)
    await db.commit()
    await db.refresh(recommendation)

    rec_dict = {
        "id": recommendation.id,
        "type": recommendation.type,
        "title": recommendation.title,
        "message": recommendation.message,
        "period_start": recommendation.period_start,
        "period_end": recommendation.period_end,
        "created_at": recommendation.created_at,
        "is_read": recommendation.is_read,
        "user_id": recommendation.user_id,
        "category_id": recommendation.category_id,
        "category_name": recommendation.category.name if recommendation.category else None,
    }
    return RecommendationOut(**rec_dict)


@router.get("/daily-tip", response_model=RecommendationOut)
async def get_daily_tip(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """
    Получить одну «ежедневную» рекомендацию с приоритизацией:
    1) непрочитанные overspend/saving
    2) edu_card (случайная)
    3) habit_report
    """
    user_id = current_user.id
    period_start, period_end = get_current_month_bounds()

    # 1. Непрочитанные overspend/saving за период
    query = (
        select(Recommendation)
        .where(
            and_(
                Recommendation.user_id == user_id,
                Recommendation.is_read.is_(False),
                Recommendation.type.in_(["overspend", "saving"]),
                Recommendation.period_start >= period_start,
                Recommendation.period_end <= period_end,
            )
        )
        .order_by(Recommendation.created_at.desc())
    )
    result = await db.execute(query)
    tip = result.scalars().first()

    # 2. Любая edu_card
    if not tip:
        query = (
            select(Recommendation)
            .where(
                and_(
                    Recommendation.user_id == user_id,
                    Recommendation.type == "edu_card",
                )
            )
            .order_by(Recommendation.created_at.desc())
        )
        result = await db.execute(query)
        tips = result.scalars().all()
        if tips:
            tip = random.choice(tips)

    # 3. habit_report
    if not tip:
        query = (
            select(Recommendation)
            .where(
                and_(
                    Recommendation.user_id == user_id,
                    Recommendation.type == "habit_report",
                )
            )
            .order_by(Recommendation.created_at.desc())
        )
        result = await db.execute(query)
        tip = result.scalars().first()

    if not tip:
        raise HTTPException(status_code=404, detail="No recommendations available yet")

    rec_dict = {
        "id": tip.id,
        "type": tip.type,
        "title": tip.title,
        "message": tip.message,
        "period_start": tip.period_start,
        "period_end": tip.period_end,
        "created_at": tip.created_at,
        "is_read": tip.is_read,
        "user_id": tip.user_id,
        "category_id": tip.category_id,
        "category_name": tip.category.name if tip.category else None,
    }
    return RecommendationOut(**rec_dict)


@router.post("/recalculate")
async def recalculate_recommendations(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Ручной пересчёт рекомендаций для текущего пользователя (для дебага)."""
    user_id = current_user.id
    await recalculate_recommendations_for_user(user_id, db)
    return {"status": "ok", "message": "Recommendations recalculated"}
