"""Recommendations service with business logic - PART 1/2."""
from datetime import date, datetime, timedelta
from typing import Dict, List, Tuple, Any  # >>> ИЗМЕНЕНО: добавлен Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload  # >>> ИЗМЕНЕНО: добавлен selectinload
from decimal import Decimal
import random

from app.models.recommendation import Recommendation
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.recommendation import RecommendationCreate

# ==================== CONSTANTS ====================

OVERSPEND_THRESHOLD = 0.20  # +20%
SAVING_THRESHOLD = 0.15     # -15%
SMALL_TRANSACTION_LIMIT = 200  # ₽
OVERSPEND_SAVING_LIMIT = 2  # макс 2 совета в месяц

# Категории для правила 50/30/20
NEEDS_CATEGORIES = {
    "Продукты", "Жилье", "Коммунальные услуги", "Транспорт",
    "Образование", "Медицина", "Страховка"
}
WANTS_CATEGORIES = {
    "Кафе", "Развлечения", "Шопинг", "Спорт", "Подписки",
    "Доставка еды", "Такси"
}
SUBSCRIPTIONS_KEYWORDS = {"Подписка", "Subscription", "Netflix", "Spotify", "Яндекс", "Ozon", "ICloud"}
SMALL_PURCHASE_CATEGORIES = {"Кафе", "Перекусы", "Мелкие покупки"}

# ==================== DATA RETRIEVAL ====================


async def get_user_category_month_stats(
    user_id: int,
    session: AsyncSession,
) -> Dict[Tuple[int, int, int], Decimal]:
    """
    Get transaction sums grouped by (year, month, category_id) for last 4 months.
    Returns: {(year, month, category_id): sum_amount}
    """
    four_months_ago = datetime.now().date() - timedelta(days=120)

    query = (
        select(
            func.extract("year", Transaction.date).label("year"),
            func.extract("month", Transaction.date).label("month"),
            Transaction.category_id,
            func.sum(Transaction.amount).label("total"),
        )
        .where(
            and_(
                Transaction.user_id == user_id,
                Transaction.date >= four_months_ago,
                Category.type == "EXPENSE",
            )
        )
        .join(Category)
        .group_by(
            func.extract("year", Transaction.date),
            func.extract("month", Transaction.date),
            Transaction.category_id,
        )
    )

    result = await session.execute(query)
    stats: Dict[Tuple[int, int, int], Decimal] = {}
    for row in result:
        year, month, cat_id, total = row
        stats[(int(year), int(month), cat_id)] = total or Decimal(0)

    return stats


async def get_user_month_stats(
    user_id: int,
    period_start: date,
    period_end: date,
    session: AsyncSession,
) -> Dict[str, Any]:
    """
    Get detailed stats for a specific month.
    Returns dict with total_expenses, by_category, and transactions.
    """
    query = (
        select(Transaction)
        .options(selectinload(Transaction.category))  # >>> ИЗМЕНЕНО: заранее подгружаем category
        .join(Category, Category.id == Transaction.category_id)
        .where(
            and_(
                Transaction.user_id == user_id,
                Transaction.date >= period_start,
                Transaction.date <= period_end,
                Category.type == "EXPENSE",
            )
        )
        .order_by(Transaction.date.desc())
    )

    result = await session.execute(query)
    transactions = result.scalars().all()

    by_category: Dict[int, Dict[str, Any]] = {}
    total = Decimal(0)

    for tx in transactions:
        cat_name = tx.category.name if tx.category else "Unknown"

        if tx.category_id not in by_category:
            by_category[tx.category_id] = {
                "name": cat_name,
                "sum": Decimal(0),
                "count": 0,
                "category_id": tx.category_id,
            }

        by_category[tx.category_id]["sum"] += tx.amount
        by_category[tx.category_id]["count"] += 1
        total += tx.amount

    return {
        "total_expenses": total,
        "by_category": by_category,
        "transactions": transactions,
    }


async def get_user_category_names(session: AsyncSession) -> Dict[int, str]:
    """Get all categories with their names."""
    query = select(Category.id, Category.name)
    result = await session.execute(query)
    return dict(result.all())

# ==================== RECOMMENDATION GENERATORS ====================


def generate_overspend_recommendations(
    stats_4m: Dict,
    period_start: date,
    period_end: date,
    category_names: Dict[int, str],
) -> List[RecommendationCreate]:
    """Generate overspend recommendations."""
    recommendations: List[RecommendationCreate] = []

    now = datetime.now()
    current_year, current_month = now.year, now.month

    category_data: Dict[int, List[Tuple[int, int, Decimal]]] = {}
    for (year, month, cat_id), amount in stats_4m.items():
        if cat_id not in category_data:
            category_data[cat_id] = []
        category_data[cat_id].append((year, month, amount))

    deviations: List[Dict[str, Any]] = []
    for cat_id, monthly_amounts in category_data.items():
        if len(monthly_amounts) < 3:
            continue

        monthly_amounts.sort()
        current_data = [a for y, m, a in monthly_amounts if y == current_year and m == current_month]
        if not current_data:
            continue

        current_amount = current_data[0]
        prev_3_amounts = [a for y, m, a in monthly_amounts[:-1]][-3:]

        if not prev_3_amounts:
            continue

        norm = sum(prev_3_amounts) / len(prev_3_amounts)
        deviation = (current_amount - norm) / norm if norm > 0 else 0

        if deviation >= OVERSPEND_THRESHOLD:
            deviations.append(
                {
                    "cat_id": cat_id,
                    "cat_name": category_names.get(cat_id, "Unknown"),
                    "current": float(current_amount),
                    "norm": float(norm),
                    "deviation": deviation,
                    "absolute": float(current_amount - norm),
                }
            )

    deviations.sort(key=lambda x: x["absolute"], reverse=True)

    for item in deviations[:OVERSPEND_SAVING_LIMIT]:
        message = (
            f'В этом месяце ты тратишь на "{item["cat_name"]}" примерно на {int(item["deviation"] * 100)}% больше, чем обычно.\n\n'
            f"Обычно ты тратил {item['norm']:.0f} ₽, а сейчас уже {item['current']:.0f} ₽.\n\n"
            "Это заметно увеличивает долю «приятных, но не обязательных» расходов. "
            "Попробуй пару раз выбрать альтернативу подешевле или отказаться от импульсивной покупки — "
            "так можно освободить часть денег под более важные цели."
        )

        rec = RecommendationCreate(
            type="overspend",
            title=f'Перерасход в категории "{item["cat_name"]}"',
            message=message,
            period_start=period_start,
            period_end=period_end,
            category_id=item["cat_id"],
        )
        recommendations.append(rec)

    return recommendations


def generate_saving_recommendations(
    stats_4m: Dict,
    period_start: date,
    period_end: date,
    category_names: Dict[int, str],
) -> List[RecommendationCreate]:
    """Generate saving recommendations."""
    recommendations: List[RecommendationCreate] = []

    now = datetime.now()
    current_year, current_month = now.year, now.month

    category_data: Dict[int, List[Tuple[int, int, Decimal]]] = {}
    for (year, month, cat_id), amount in stats_4m.items():
        if cat_id not in category_data:
            category_data[cat_id] = []
        category_data[cat_id].append((year, month, amount))

    deviations: List[Dict[str, Any]] = []
    for cat_id, monthly_amounts in category_data.items():
        if len(monthly_amounts) < 3:
            continue

        monthly_amounts.sort()
        current_data = [a for y, m, a in monthly_amounts if y == current_year and m == current_month]
        if not current_data:
            continue

        current_amount = current_data[0]
        prev_3_amounts = [a for y, m, a in monthly_amounts[:-1]][-3:]

        if not prev_3_amounts:
            continue

        norm = sum(prev_3_amounts) / len(prev_3_amounts)
        deviation = (norm - current_amount) / norm if norm > 0 else 0

        if deviation >= SAVING_THRESHOLD:
            yearly_saving = float((norm - current_amount) * 12)
            deviations.append(
                {
                    "cat_id": cat_id,
                    "cat_name": category_names.get(cat_id, "Unknown"),
                    "current": float(current_amount),
                    "norm": float(norm),
                    "deviation": deviation,
                    "absolute": float(norm - current_amount),
                    "yearly": yearly_saving,
                }
            )

    deviations.sort(key=lambda x: x["absolute"], reverse=True)

    for item in deviations[:OVERSPEND_SAVING_LIMIT]:
        message = (
            f'Расходы на "{item["cat_name"]}" в этом месяце примерно на {int(item["deviation"] * 100)}% ниже твоего обычного уровня.\n\n'
            f"Обычно ты тратил {item['norm']:.0f} ₽, а в этом месяце только {item['current']:.0f} ₽.\n\n"
            "Это отличный результат! Если держать такой стиль, за год можно отложить уже около "
            f"{item['yearly']:.0f} ₽ — это почти полная подушка безопасности или хороший подарок самому себе."
        )

        rec = RecommendationCreate(
            type="saving",
            title=f'Отличная экономия на "{item["cat_name"]}"',
            message=message,
            period_start=period_start,
            period_end=period_end,
            category_id=item["cat_id"],
        )
        recommendations.append(rec)

    return recommendations


def generate_habit_report(
    month_stats: Dict,
    period_start: date,
    period_end: date,
) -> RecommendationCreate:
    """Generate monthly habit report."""
    total: Decimal = month_stats["total_expenses"]
    by_cat = month_stats["by_category"]

    # >>> ИЗМЕНЕНО: обработка случая без расходов
    if total <= 0 or not by_cat:
        message = (
            "В этом месяце у тебя практически не было расходов.\n\n"
            "Это отличный повод поддерживать такую привычку и использовать высвободившиеся деньги "
            "для сбережений или важных целей."
        )
        return RecommendationCreate(
            type="habit_report",
            title="Твои привычки этого месяца",
            message=message,
            period_start=period_start,
            period_end=period_end,
        )

    sorted_cats = sorted(
        by_cat.items(),
        key=lambda x: x[1]["sum"],
        reverse=True,
    )[:3]

    top3_total = sum(item[1]["sum"] for item in sorted_cats)
    savings_10 = top3_total * Decimal("0.10")

    lines: List[str] = [f"В этом месяце ты потратил всего {total:.0f} ₽."]

    if len(sorted_cats) == 1:
        lines.append("Больше всего денег ушло в одно направление:\n")
    else:
        lines.append("Больше всего денег ушло в такие направления:\n")

    for idx, (cat_id, cat_data) in enumerate(sorted_cats, 1):
        share = (cat_data["sum"] / total * 100) if total > 0 else 0
        lines.append(
            f"{idx}. {cat_data['name']} — {cat_data['sum']:.0f} ₽ ({share:.0f}% всех расходов)"
        )

    lines.append(
        f"\nЕсли сократить каждую из этих категорий всего на 10%, ты освободишь примерно {savings_10:.0f} ₽ в месяц."
    )
    lines.append(
        f"При сокращении на 20% — уже примерно {(savings_10 * 2):.0f} ₽."
    )
    lines.append(
        "Эти деньги можно отложить на крупную покупку или подушку безопасности."
    )

    message = "\n".join(lines)

    return RecommendationCreate(
        type="habit_report",
        title="Твои привычки этого месяца",
        message=message,
        period_start=period_start,
        period_end=period_end,
    )


def generate_edu_cards(
    month_stats: Dict,
    stats_4m: Dict,
    period_start: date,
    period_end: date,
    category_names: Dict[int, str],
) -> List[RecommendationCreate]:
    """Generate educational cards."""
    cards: List[RecommendationCreate] = []
    by_cat = month_stats["by_category"]
    transactions = month_stats["transactions"]
    total: Decimal = month_stats["total_expenses"]

    # ---------- Card 1: 50/30/20 rule (АДАПТИРОВАНО) ----------
    needs_sum = sum(
        cat_data["sum"] for cat_data in by_cat.values() if cat_data["name"] in NEEDS_CATEGORIES
    )
    wants_sum = sum(
        cat_data["sum"] for cat_data in by_cat.values() if cat_data["name"] in WANTS_CATEGORIES
    )

    if total > 0:
        needs_pct = float(needs_sum / total * 100)
        wants_pct = float(wants_sum / total * 100)
        raw_savings_pct = 100 - needs_pct - wants_pct
        savings_pct = max(0.0, raw_savings_pct)
    else:
        needs_pct = wants_pct = savings_pct = 0.0

    # Если вообще нет размеченных нужд/желаний – отдельный текст
    if total > 0 and needs_sum == 0 and wants_sum == 0:
        msg_503020 = (
            "Есть простое правило бюджета 50/30/20: 50% на нужды, 30% на желания, 20% на сбережения.\n\n"
            "Сейчас твои траты не попадают в типичные категории «нужды» и «желания» "
            "(например, это могла быть разовая крупная покупка). Для таких месяцев правило 50/30/20 "
            "стоит применять с оговорками, но всё равно полезно держать в голове баланс между "
            "обязательными расходами и сбережениями."
        )
    else:
        is_near_ideal = abs(needs_pct - 50) < 10 and abs(wants_pct - 30) < 10

        if is_near_ideal:
            tail_message = "Отлично! Ты близко к идеальному распределению."
        else:
            # >>> ИЗМЕНЕНО: выбираем, что логичнее «резать»
            if wants_pct > needs_pct:
                target_label = "желания"
            else:
                target_label = "нужды"
            tail_message = (
                f"Попробуй чуть сократить {target_label}, чтобы добавить к сбережениям."
            )

        msg_503020 = (
            "Есть простое правило бюджета 50/30/20: 50% на нужды, 30% на желания, 20% на сбережения.\n\n"
            f"Сейчас у тебя:\n"
            f"• Нужды — {needs_pct:.0f}%\n"
            f"• Желания — {wants_pct:.0f}%\n"
            f"• Сбережения — {savings_pct:.0f}%\n\n"
            f"{tail_message}"
        )

    cards.append(
        RecommendationCreate(
            type="edu_card",
            title="Правило 50/30/20 для твоего бюджета",
            message=msg_503020,
            period_start=period_start,
            period_end=period_end,
        )
    )

    # ---------- Card 2: Subscriptions (чуть аккуратнее текст) ----------
    subs_sum = sum(
        cat_data["sum"]
        for cat_data in by_cat.values()
        if any(kw.lower() in cat_data["name"].lower() for kw in SUBSCRIPTIONS_KEYWORDS)
    )
    if subs_sum > 0:
        msg_subs = (
            "Регулярные платежи часто незаметны в текущих тратах.\n\n"
            f"В этом месяце у тебя на подписки и другие регулярные услуги ушло {subs_sum:.0f} ₽.\n\n"
            "Проверь, всеми ли из них ты реально пользуешься. Даже отмена одной лишней подписки "
            f"даст до {subs_sum:.0f} ₽ дополнительного бюджета в год."
        )

        cards.append(
            RecommendationCreate(
                type="edu_card",
                title="Подписки и регулярные платежи",
                message=msg_subs,
                period_start=period_start,
                period_end=period_end,
            )
        )

    # ---------- Card 3: Small daily purchases (фикс диапазона и текста) ----------
    small_txs = [
        tx for tx in transactions
        if 50 <= tx.amount < SMALL_TRANSACTION_LIMIT  # >>> ИЗМЕНЕНО: диапазон 50–200
    ]
    if small_txs:
        small_sum = sum(tx.amount for tx in small_txs)
        small_count = len(small_txs)
        potential_save = small_sum * Decimal("0.5")

        msg_small = (
            "Мелкие траты по 50–200 ₽ часто незаметны, но складываются в солидную сумму.\n\n"
            f"За этот месяц у тебя было {small_count} таких покупок, всего на {small_sum:.0f} ₽.\n\n"
            "Если каждую вторую такую покупку пропустить или выбрать вариант подешевле, "
            f"можно сэкономить примерно {potential_save:.0f} ₽ в месяц — это уже реальный бюджет на сбережения."
        )

        cards.append(
            RecommendationCreate(
                type="edu_card",
                title="Мелкие ежедневные траты",
                message=msg_small,
                period_start=period_start,
                period_end=period_end,
            )
        )

    # ---------- Card 4: Most expensive habit ----------
    by_cat_sorted = sorted(by_cat.items(), key=lambda x: x[1]["sum"], reverse=True)
    if by_cat_sorted and total > 0:
        top_cat_id, top_cat_data = by_cat_sorted[0]
        top_sum = top_cat_data["sum"]
        # >>> ИЗМЕНЕНО: слегка ограничим шум — не делать карту, если сумма совсем мала
        if top_sum >= Decimal("500"):
            potential_10pct = top_sum * Decimal("0.10")
            share_pct = float(top_sum / total * 100) if total > 0 else 0.0

            msg_top = (
                f'В этом месяце твоя главная денежная привычка — "{top_cat_data["name"]}": {top_sum:.0f} ₽.\n\n'
                f"Это занимает {share_pct:.0f}% всех расходов.\n\n"
                f"Если урезать её хотя бы на 10%, освободится примерно {potential_10pct:.0f} ₽ в месяц — "
                "это уже часть сбережений или другая важная покупка."
            )

            cards.append(
                RecommendationCreate(
                    type="edu_card",
                    title=f'Самая дорогая привычка: "{top_cat_data["name"]}"',
                    message=msg_top,
                    period_start=period_start,
                    period_end=period_end,
                )
            )

    return cards

# ==================== DATABASE OPERATIONS ====================


async def clear_old_recommendations(
    user_id: int,
    period_start: date,
    period_end: date,
    session: AsyncSession,
) -> None:
    """Clear old recommendations for the given period."""
    query = select(Recommendation).where(
        and_(
            Recommendation.user_id == user_id,
            Recommendation.period_start >= period_start,
            Recommendation.period_end <= period_end,
        )
    )
    result = await session.execute(query)
    old_recs = result.scalars().all()

    for rec in old_recs:
        await session.delete(rec)

    await session.commit()


async def save_recommendations(
    user_id: int,
    recommendations: List[RecommendationCreate],
    session: AsyncSession,
) -> None:
    """Save recommendations to database."""
    for rec_schema in recommendations:
        rec_obj = Recommendation(
            user_id=user_id,
            category_id=rec_schema.category_id,
            type=rec_schema.type,
            title=rec_schema.title,
            message=rec_schema.message,
            period_start=rec_schema.period_start,
            period_end=rec_schema.period_end,
            is_read=False,
        )
        session.add(rec_obj)

    await session.commit()

# ==================== MAIN ENTRY POINT ====================


def get_current_month_bounds() -> Tuple[date, date]:
    """Get start and end date of current month."""
    today = datetime.now().date()
    first_day = today.replace(day=1)

    if today.month == 12:
        last_day = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        last_day = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

    return first_day, last_day


async def recalculate_recommendations_for_user(
    user_id: int,
    session: AsyncSession,
) -> None:
    """
    Main function to recalculate all recommendations for a user.
    Called when user opens recommendations or on schedule.
    """
    period_start, period_end = get_current_month_bounds()

    # Get all necessary data
    stats_4m = await get_user_category_month_stats(user_id, session)
    month_stats = await get_user_month_stats(user_id, period_start, period_end, session)
    category_names = await get_user_category_names(session)

    # Clear old recommendations
    await clear_old_recommendations(user_id, period_start, period_end, session)

    # Generate new recommendations
    overspend_recs = generate_overspend_recommendations(
        stats_4m, period_start, period_end, category_names
    )
    saving_recs = generate_saving_recommendations(
        stats_4m, period_start, period_end, category_names
    )
    habit_report = [generate_habit_report(month_stats, period_start, period_end)]
    edu_cards = generate_edu_cards(
        month_stats, stats_4m, period_start, period_end, category_names
    )

    all_recs = overspend_recs + saving_recs + habit_report + edu_cards

    # Save to database
    await save_recommendations(user_id, all_recs, session)
