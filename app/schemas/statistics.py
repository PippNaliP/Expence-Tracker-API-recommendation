from decimal import Decimal
from pydantic import BaseModel


class StatisticsSummary(BaseModel):
    """Schema for financial statistics summary."""
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    transactions_count: int

