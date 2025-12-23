from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.category import CategoryType


class CategoryCreate(BaseModel):
    """Schema for creating a category."""
    name: str = Field(..., min_length=1, max_length=100)
    type: CategoryType


class CategoryUpdate(BaseModel):
    """Schema for updating a category."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[CategoryType] = None


class CategoryResponse(BaseModel):
    """Schema for category response."""
    id: int
    name: str
    type: CategoryType
    user_id: int
    is_default: bool
    
    model_config = ConfigDict(from_attributes=True)

