"""Pydantic schemas for recommendations."""
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class RecommendationBase(BaseModel):
    """Base schema for recommendations."""
    type: str = Field(
        ...,
        description="Type: overspend, saving, habit_report, edu_card"
    )
    title: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)
    period_start: date
    period_end: date
    category_id: Optional[int] = None


class RecommendationCreate(RecommendationBase):
    """Schema for creating a recommendation."""
    pass


class RecommendationUpdate(BaseModel):
    """Schema for updating a recommendation."""
    is_read: bool = Field(...)


class RecommendationOut(RecommendationBase):
    """Schema for API response."""
    id: int
    user_id: int
    created_at: datetime
    is_read: bool
    category_name: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class RecommendationListResponse(BaseModel):
    """List response with metadata."""
    total: int = Field(description="Total number of recommendations")
    unread_count: int = Field(description="Count of unread recommendations")
    recommendations: List[RecommendationOut]
