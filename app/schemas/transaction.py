from typing import Optional
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class TransactionCreate(BaseModel):
    """Schema for creating a transaction."""
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    description: Optional[str] = Field(None, max_length=500)
    date: date
    category_id: int


class TransactionUpdate(BaseModel):
    """Schema for updating a transaction."""
    amount: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    description: Optional[str] = Field(None, max_length=500)
    date: Optional[date] = None
    category_id: Optional[int] = None


class TransactionResponse(BaseModel):
    """Schema for transaction response."""
    id: int
    amount: Decimal
    description: Optional[str]
    date: date
    category_id: int
    user_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

