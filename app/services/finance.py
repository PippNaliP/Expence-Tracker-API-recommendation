from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.category import Category
from app.models.transaction import Transaction
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.schemas.transaction import TransactionCreate, TransactionUpdate


# ============ CATEGORIES ============

async def create_category(db: AsyncSession, category_data: CategoryCreate, user_id: int) -> Category:
    """Create a new category for a user."""
    
    new_category = Category(
        name=category_data.name,
        type=category_data.type,
        user_id=user_id,
        is_default=False
    )
    
    db.add(new_category)
    await db.commit()
    await db.refresh(new_category)
    
    return new_category


async def get_user_categories(db: AsyncSession, user_id: int) -> list[Category]:
    """Get all categories for a user."""
    
    result = await db.execute(
        select(Category)
        .where(Category.user_id == user_id)
        .order_by(Category.type, Category.name)
    )
    
    return list(result.scalars().all())


async def get_category_by_id(db: AsyncSession, category_id: int, user_id: int) -> Category:
    """Get a specific category by ID, ensuring it belongs to the user."""
    
    result = await db.execute(
        select(Category).where(
            Category.id == category_id,
            Category.user_id == user_id
        )
    )
    
    category = result.scalar_one_or_none()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )
    
    return category


async def update_category(
    db: AsyncSession, 
    category_id: int, 
    category_data: CategoryUpdate, 
    user_id: int
) -> Category:
    """Update a category."""
    
    category = await get_category_by_id(db, category_id, user_id)
    
    # Don't allow updating default categories
    if category.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot update default categories"
        )
    
    # Update fields
    if category_data.name is not None:
        category.name = category_data.name
    if category_data.type is not None:
        category.type = category_data.type
    
    await db.commit()
    await db.refresh(category)
    
    return category


async def delete_category(db: AsyncSession, category_id: int, user_id: int) -> None:
    """Delete a category."""
    
    category = await get_category_by_id(db, category_id, user_id)
    
    # Don't allow deleting default categories
    if category.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete default categories"
        )
    
    await db.delete(category)
    await db.commit()


# ============ TRANSACTIONS ============

async def create_transaction(
    db: AsyncSession, 
    transaction_data: TransactionCreate, 
    user_id: int
) -> Transaction:
    """Create a new transaction for a user."""
    
    # Verify category belongs to user
    await get_category_by_id(db, transaction_data.category_id, user_id)
    
    new_transaction = Transaction(
        amount=transaction_data.amount,
        description=transaction_data.description,
        date=transaction_data.date,
        category_id=transaction_data.category_id,
        user_id=user_id
    )
    
    db.add(new_transaction)
    await db.commit()
    await db.refresh(new_transaction)
    
    return new_transaction


async def get_user_transactions(db: AsyncSession, user_id: int) -> list[Transaction]:
    """Get all transactions for a user."""
    
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(Transaction.date.desc(), Transaction.created_at.desc())
    )
    
    return list(result.scalars().all())


async def get_transaction_by_id(db: AsyncSession, transaction_id: int, user_id: int) -> Transaction:
    """Get a specific transaction by ID, ensuring it belongs to the user."""
    
    result = await db.execute(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id
        )
    )
    
    transaction = result.scalar_one_or_none()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    return transaction


async def update_transaction(
    db: AsyncSession,
    transaction_id: int,
    transaction_data: TransactionUpdate,
    user_id: int
) -> Transaction:
    """Update a transaction."""
    
    transaction = await get_transaction_by_id(db, transaction_id, user_id)
    
    # If category_id is being updated, verify it belongs to user
    if transaction_data.category_id is not None:
        await get_category_by_id(db, transaction_data.category_id, user_id)
        transaction.category_id = transaction_data.category_id
    
    # Update other fields
    if transaction_data.amount is not None:
        transaction.amount = transaction_data.amount
    if transaction_data.description is not None:
        transaction.description = transaction_data.description
    if transaction_data.date is not None:
        transaction.date = transaction_data.date
    
    await db.commit()
    await db.refresh(transaction)
    
    return transaction


async def delete_transaction(db: AsyncSession, transaction_id: int, user_id: int) -> None:
    """Delete a transaction."""
    
    transaction = await get_transaction_by_id(db, transaction_id, user_id)
    
    await db.delete(transaction)
    await db.commit()

