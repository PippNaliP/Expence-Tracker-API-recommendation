from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.user import User
from app.models.category import Category, CategoryType
from app.schemas.user import UserCreate, UserLogin, Token
from app.core.security import get_password_hash, verify_password, create_access_token


# Default categories to create for new users
DEFAULT_CATEGORIES = [
    {"name": "Зарплата", "type": CategoryType.INCOME, "is_default": True},
    {"name": "Подработка", "type": CategoryType.INCOME, "is_default": True},
    {"name": "Инвестиции", "type": CategoryType.INCOME, "is_default": True},
    {"name": "Продукты", "type": CategoryType.EXPENSE, "is_default": True},
    {"name": "Транспорт", "type": CategoryType.EXPENSE, "is_default": True},
    {"name": "Развлечения", "type": CategoryType.EXPENSE, "is_default": True},
    {"name": "Коммунальные услуги", "type": CategoryType.EXPENSE, "is_default": True},
]


async def create_user(db: AsyncSession, user_data: UserCreate) -> User:
    """Create a new user with default categories."""
    
    # Check if user already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    new_user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password)
    )
    
    db.add(new_user)
    await db.flush()  # Get user.id without committing
    
    # Create default categories for the user
    for cat_data in DEFAULT_CATEGORIES:
        category = Category(
            name=cat_data["name"],
            type=cat_data["type"],
            user_id=new_user.id,
            is_default=cat_data["is_default"]
        )
        db.add(category)
    
    await db.commit()
    await db.refresh(new_user)
    
    return new_user


async def authenticate_user(db: AsyncSession, user_data: UserLogin) -> Token:
    """Authenticate user and return JWT token."""
    
    # Find user by email
    result = await db.execute(select(User).where(User.email == user_data.email))
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user.id)})
    
    return Token(access_token=access_token, token_type="bearer")


async def get_current_user(db: AsyncSession, user_id: int) -> User:
    """Get current user by ID."""
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user

