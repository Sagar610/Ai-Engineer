"""
API dependencies for authentication, database, and common functionality.
"""

from typing import Optional, Generator
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import logging

from app.core.database import get_db
from app.core.security import verify_token, TokenData
from app.models.user import User
from app.services.rate_limiter import RateLimiter
from app.services.usage_tracker import UsageTracker

logger = logging.getLogger(__name__)

# Security scheme
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token.
    
    Args:
        credentials: Bearer token from Authorization header
        db: Database session
        
    Returns:
        Current authenticated user
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if not credentials or not credentials.credentials:
        raise credentials_exception
    
    # Verify token
    payload = verify_token(credentials.credentials)
    if payload is None:
        raise credentials_exception
    
    # Extract user data
    token_data = TokenData.from_payload(payload)
    if token_data.user_id is None:
        raise credentials_exception
    
    # Get user from database
    stmt = select(User).where(User.id == token_data.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user (alias for clarity)."""
    return current_user


async def get_current_premium_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current premium user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current premium user
        
    Raises:
        HTTPException: If user is not premium
    """
    if not current_user.is_premium:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Premium subscription required"
        )
    return current_user


async def get_current_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Get current admin user.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current admin user
        
    Raises:
        HTTPException: If user is not admin
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Get current user if authenticated, otherwise None.
    Useful for optional authentication endpoints.
    
    Args:
        credentials: Optional bearer token
        db: Database session
        
    Returns:
        Current user if authenticated, None otherwise
    """
    if not credentials or not credentials.credentials:
        return None
    
    try:
        payload = verify_token(credentials.credentials)
        if payload is None:
            return None
        
        token_data = TokenData.from_payload(payload)
        if token_data.user_id is None:
            return None
        
        stmt = select(User).where(User.id == token_data.user_id)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if user and user.is_active:
            return user
        
    except Exception as e:
        logger.warning(f"Optional authentication failed: {e}")
    
    return None


async def check_generation_limit(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Check if user can generate more code.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current user if allowed
        
    Raises:
        HTTPException: If generation limit exceeded
    """
    if not current_user.can_generate:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Generation limit exceeded. {current_user.remaining_generations} remaining this month."
        )
    return current_user


async def rate_limit_check(
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user)
) -> None:
    """
    Check rate limits for API endpoints.
    
    Args:
        request: FastAPI request object
        current_user: Optional current user
        
    Raises:
        HTTPException: If rate limit exceeded
    """
    # Get client IP
    client_ip = request.client.host
    
    # Use user ID if authenticated, otherwise IP
    identifier = str(current_user.id) if current_user else client_ip
    
    # Check rate limit
    rate_limiter = RateLimiter()
    if not await rate_limiter.check_rate_limit(identifier, current_user):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )


async def track_usage(
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user)
) -> None:
    """
    Track API usage for analytics.
    
    Args:
        request: FastAPI request object
        current_user: Optional current user
    """
    try:
        usage_tracker = UsageTracker()
        await usage_tracker.track_request(request, current_user)
    except Exception as e:
        logger.warning(f"Usage tracking failed: {e}")


class CommonQueryParams:
    """Common query parameters for list endpoints."""
    
    def __init__(
        self,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_desc: bool = False
    ):
        self.skip = max(0, skip)
        self.limit = min(100, max(1, limit))  # Limit to 100 items max
        self.search = search
        self.sort_by = sort_by
        self.sort_desc = sort_desc


def get_query_params(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_desc: bool = False
) -> CommonQueryParams:
    """Dependency for common query parameters."""
    return CommonQueryParams(skip, limit, search, sort_by, sort_desc)