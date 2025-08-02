"""
Usage tracking model for analytics and monitoring.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Float, JSON, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.core.database import Base


class UsageType(str, enum.Enum):
    """Type of usage action."""
    GENERATION = "generation"
    API_CALL = "api_call"
    LOGIN = "login"
    SIGNUP = "signup"
    SUBSCRIPTION = "subscription"
    PAYMENT = "payment"
    EXPORT = "export"
    BOOKMARK = "bookmark"


class UsageLog(Base):
    """Model for tracking user usage and analytics."""
    
    __tablename__ = "usage_logs"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key to user (nullable for anonymous actions)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Usage information
    action = Column(String(50), nullable=False)
    usage_type = Column(String(20), nullable=False)
    resource = Column(String(100), nullable=True)  # What resource was used
    
    # Request details
    endpoint = Column(String(200), nullable=True)
    method = Column(String(10), nullable=True)  # GET, POST, etc.
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    
    # Metadata
    metadata = Column(JSON, nullable=True)  # Additional context
    request_id = Column(String(100), nullable=True)  # For request tracing
    session_id = Column(String(100), nullable=True)  # User session
    
    # Performance metrics
    response_time = Column(Float, nullable=True)  # Response time in seconds
    status_code = Column(Integer, nullable=True)  # HTTP status code
    tokens_used = Column(Integer, nullable=True)  # For AI operations
    cost = Column(Float, nullable=True)  # Cost in USD
    
    # Success/failure
    success = Column(Boolean, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="usage_logs")
    
    def __repr__(self) -> str:
        return f"<UsageLog(id={self.id}, action='{self.action}', user_id={self.user_id})>"
    
    @property
    def is_success(self) -> bool:
        """Check if the action was successful."""
        return self.success is True
    
    @property
    def response_time_ms(self) -> Optional[float]:
        """Get response time in milliseconds."""
        if self.response_time:
            return round(self.response_time * 1000, 2)
        return None