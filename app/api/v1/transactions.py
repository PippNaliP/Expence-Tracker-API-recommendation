from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.transaction import TransactionCreate, TransactionUpdate, TransactionResponse
from app.services import finance as finance_service
from app.api.dependencies import CurrentUser


router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("", response_model=TransactionResponse, status_code=201)
async def create_transaction(
    transaction_data: TransactionCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Create a new transaction."""
    transaction = await finance_service.create_transaction(db, transaction_data, current_user.id)
    return transaction


@router.get("", response_model=list[TransactionResponse])
async def get_transactions(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get all transactions for the current user."""
    transactions = await finance_service.get_user_transactions(db, current_user.id)
    return transactions


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Get a specific transaction."""
    transaction = await finance_service.get_transaction_by_id(db, transaction_id, current_user.id)
    return transaction


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: int,
    transaction_data: TransactionUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Update a transaction."""
    transaction = await finance_service.update_transaction(db, transaction_id, transaction_data, current_user.id)
    return transaction


@router.delete("/{transaction_id}", status_code=204)
async def delete_transaction(
    transaction_id: int,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    """Delete a transaction."""
    await finance_service.delete_transaction(db, transaction_id, current_user.id)
    return None

