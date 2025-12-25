"""Recommendation ORM model."""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, Boolean,
    ForeignKey, func, Index
)
from sqlalchemy.orm import relationship

from app.core.database import Base


class Recommendation(Base):
    """
    Recommendation model for personalized financial advice.
    
    Stores generated recommendations for users based on their transaction patterns.
    """
    
    __tablename__ = "recommendations"

    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Keys
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    category_id = Column(
        Integer,
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    # Content
    type = Column(
        String(50),
        nullable=False,
        index=True
    )
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    
    # Period Information
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    
    # Metadata
    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False,
        index=True
    )
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="recommendations")
    category = relationship("Category")
    
    # Table arguments (indexes)
    __table_args__ = (
        Index('idx_recommendations_user_created', 'user_id', 'created_at'),
        Index('idx_recommendations_user_type', 'user_id', 'type'),
        Index('idx_recommendations_period', 'period_start', 'period_end'),
    )
    
    class Config:
        from_attributes = True
    
    def __repr__(self) -> str:
        return f"<Recommendation {self.id}: {self.type}>"
