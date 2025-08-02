"""
Generation model for storing AI code generation requests and results.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.core.database import Base


class GenerationType(str, enum.Enum):
    """Type of code generation."""
    FRONTEND = "frontend"
    BACKEND = "backend"
    FULLSTACK = "fullstack"
    DATABASE = "database"
    CONFIG = "config"
    TEST = "test"
    REFACTOR = "refactor"
    OPTIMIZE = "optimize"
    DEBUG = "debug"


class GenerationStatus(str, enum.Enum):
    """Status of code generation."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Generation(Base):
    """Model for storing code generation requests and results."""
    
    __tablename__ = "generations"
    
    # Primary key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign key to user
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Request information
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    generation_type = Column(String(20), nullable=False)
    
    # Input parameters
    requirements = Column(JSON, nullable=True)  # Structured requirements
    tech_stack = Column(JSON, nullable=True)    # Technologies to use
    context = Column(Text, nullable=True)       # Additional context
    
    # Generation settings
    model_used = Column(String(50), nullable=False, default="gpt-4-turbo-preview")
    max_tokens = Column(Integer, default=4000)
    temperature = Column(Float, default=0.1)
    
    # Results
    generated_code = Column(Text, nullable=True)
    file_structure = Column(JSON, nullable=True)  # For multi-file generations
    explanation = Column(Text, nullable=True)
    suggestions = Column(JSON, nullable=True)  # Follow-up suggestions
    
    # Metadata
    status = Column(String(20), default=GenerationStatus.PENDING, nullable=False)
    error_message = Column(Text, nullable=True)
    processing_time = Column(Float, nullable=True)  # Time in seconds
    tokens_used = Column(Integer, nullable=True)
    cost = Column(Float, nullable=True)  # Cost in USD
    
    # Quality metrics
    confidence_score = Column(Float, nullable=True)  # AI confidence (0-1)
    complexity_score = Column(Integer, nullable=True)  # Code complexity (1-10)
    
    # User feedback
    user_rating = Column(Integer, nullable=True)  # 1-5 stars
    user_feedback = Column(Text, nullable=True)
    is_bookmarked = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="generations")
    
    def __repr__(self) -> str:
        return f"<Generation(id={self.id}, title='{self.title}', status='{self.status}')>"
    
    @property
    def is_completed(self) -> bool:
        """Check if generation is completed successfully."""
        return self.status == GenerationStatus.COMPLETED
    
    @property
    def is_failed(self) -> bool:
        """Check if generation failed."""
        return self.status == GenerationStatus.FAILED
    
    @property
    def duration_minutes(self) -> Optional[float]:
        """Get processing duration in minutes."""
        if self.processing_time:
            return round(self.processing_time / 60, 2)
        return None