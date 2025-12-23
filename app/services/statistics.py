from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.transaction import Transaction
from app.models.category import Category, CategoryType
from app.schemas.statistics import StatisticsSummary


async def get_statistics_summary(db: AsyncSession, user_id: int) -> StatisticsSummary:
    """Get financial statistics summary for a user."""
    
    # Get total income
    income_result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .join(Category)
        .where(
            Transaction.user_id == user_id,
            Category.type == CategoryType.INCOME
        )
    )
    total_income = income_result.scalar() or Decimal(0)
    
    # Get total expenses
    expense_result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0))
        .join(Category)
        .where(
            Transaction.user_id == user_id,
            Category.type == CategoryType.EXPENSE
        )
    )
    total_expense = expense_result.scalar() or Decimal(0)
    
    # Get total transaction count
    count_result = await db.execute(
        select(func.count(Transaction.id))
        .where(Transaction.user_id == user_id)
    )
    transactions_count = count_result.scalar() or 0
    
    # Calculate balance
    balance = total_income - total_expense
    
    return StatisticsSummary(
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        transactions_count=transactions_count
    )

