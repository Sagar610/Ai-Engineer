"""
User model for authentication and user management.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User role enumeration."""
    USER = "user"
    PREMIUM = "premium"
    ADMIN = "admin"


class AuthProvider(str, enum.Enum):
    """Authentication provider enumeration."""
    EMAIL = "email"
    GOOGLE = "google"
    GITHUB = "github"


class User(Base):
    """User model for storing user information and authentication."""
    
    __tablename__ = "users"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic information
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=True)
    full_name = Column(String(100), nullable=True)
    
    # Authentication
    hashed_password = Column(String(255), nullable=True)  # Nullable for OAuth users
    auth_provider = Column(Enum(AuthProvider), default=AuthProvider.EMAIL, nullable=False)
    provider_id = Column(String(255), nullable=True)  # External provider user ID
    
    # Profile
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)
    
    # Account status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_superuser = Column(Boolean, default=False, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Email verification
    email_verification_token = Column(String(255), nullable=True)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    
    # Password reset
    password_reset_token = Column(String(255), nullable=True)
    password_reset_expires = Column(DateTime(timezone=True), nullable=True)
    
    # Subscription info (basic fields)
    stripe_customer_id = Column(String(255), nullable=True)
    subscription_status = Column(String(50), default="free", nullable=False)
    subscription_expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # Usage limits
    monthly_generations = Column(Integer, default=0, nullable=False)
    monthly_limit = Column(Integer, default=50, nullable=False)  # Free tier limit
    
    # Relationships
    generations = relationship("Generation", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}')>"
    
    @property
    def is_premium(self) -> bool:
        """Check if user has premium subscription."""
        return self.role in [UserRole.PREMIUM, UserRole.ADMIN]
    
    @property
    def can_generate(self) -> bool:
        """Check if user can generate more code."""
        if self.is_premium:
            return True
        return self.monthly_generations < self.monthly_limit
    
    @property
    def remaining_generations(self) -> int:
        """Get remaining generations for the month."""
        if self.is_premium:
            return -1  # Unlimited
        return max(0, self.monthly_limit - self.monthly_generations)