from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.services import finance as finance_service
from app.api.dependencies import CurrentUser


router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryResponse, status_code=201)
async def create_category(
    category_data: CategoryCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Create a new category."""
    category = await finance_service.create_category(db, category_data, current_user.id)
    return category


@router.get("", response_model=list[CategoryResponse])
async def get_categories(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get all categories for the current user."""
    categories = await finance_service.get_user_categories(db, current_user.id)
    return categories


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get a specific category."""
    category = await finance_service.get_category_by_id(db, category_id, current_user.id)
    return category


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Update a category."""
    category = await finance_service.update_category(db, category_id, category_data, current_user.id)
    return category


@router.delete("/{category_id}", status_code=204)
async def delete_category(
    category_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Delete a category."""
    await finance_service.delete_category(db, category_id, current_user.id)
    return None

