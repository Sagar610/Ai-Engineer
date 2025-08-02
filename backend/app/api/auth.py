"""
Authentication API endpoints.
Handles user registration, login, password reset, and OAuth.
"""

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr, validator
import logging

from app.core.database import get_db
from app.core.security import (
    create_access_token, 
    create_refresh_token,
    verify_password, 
    get_password_hash,
    validate_password_strength,
    generate_verification_token,
    generate_reset_token
)
from app.models.user import User, AuthProvider
from app.api.deps import get_current_user, rate_limit_check, track_usage
from app.services.email_service import EmailService
from app.services.oauth_service import OAuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


# Pydantic models for request/response
class UserCreate(BaseModel):
    """User registration request."""
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    username: Optional[str] = None
    
    @validator("password")
    def validate_password(cls, v):
        is_valid, error_msg = validate_password_strength(v)
        if not is_valid:
            raise ValueError(error_msg)
        return v


class UserLogin(BaseModel):
    """User login request."""
    email: EmailStr
    password: str


class PasswordReset(BaseModel):
    """Password reset request."""
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation."""
    token: str
    new_password: str
    
    @validator("new_password")
    def validate_password(cls, v):
        is_valid, error_msg = validate_password_strength(v)
        if not is_valid:
            raise ValueError(error_msg)
        return v


class RefreshToken(BaseModel):
    """Refresh token request."""
    refresh_token: str


class TokenResponse(BaseModel):
    """Token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    """User response."""
    id: int
    email: str
    username: Optional[str]
    full_name: Optional[str]
    avatar_url: Optional[str]
    role: str
    is_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check),
    __: None = Depends(track_usage)
):
    """
    Register a new user account.
    
    Args:
        user_data: User registration data
        request: FastAPI request object
        db: Database session
        
    Returns:
        Created user information
        
    Raises:
        HTTPException: If email already exists or validation fails
    """
    # Check if user already exists
    stmt = select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check username uniqueness if provided
    if user_data.username:
        stmt = select(User).where(User.username == user_data.username)
        result = await db.execute(stmt)
        existing_username = result.scalar_one_or_none()
        
        if existing_username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken"
            )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    verification_token = generate_verification_token()
    
    new_user = User(
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=hashed_password,
        auth_provider=AuthProvider.EMAIL,
        email_verification_token=verification_token,
        is_verified=False
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # Send verification email
    try:
        email_service = EmailService()
        await email_service.send_verification_email(
            new_user.email, 
            new_user.full_name or new_user.email,
            verification_token
        )
    except Exception as e:
        logger.warning(f"Failed to send verification email: {e}")
    
    logger.info(f"New user registered: {new_user.email}")
    return new_user


@router.post("/login", response_model=TokenResponse)
async def login(
    user_data: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check),
    __: None = Depends(track_usage)
):
    """
    Authenticate user and return access tokens.
    
    Args:
        user_data: User login credentials
        request: FastAPI request object
        db: Database session
        
    Returns:
        Access and refresh tokens
        
    Raises:
        HTTPException: If credentials are invalid
    """
    # Get user by email
    stmt = select(User).where(User.email == user_data.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is deactivated"
        )
    
    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()
    
    # Create tokens
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    
    logger.info(f"User logged in: {user.email}")
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=30 * 60  # 30 minutes
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(
    token_data: RefreshToken,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check)
):
    """
    Refresh access token using refresh token.
    
    Args:
        token_data: Refresh token
        request: FastAPI request object
        db: Database session
        
    Returns:
        New access and refresh tokens
        
    Raises:
        HTTPException: If refresh token is invalid
    """
    from app.core.security import verify_token, TokenData
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token"
    )
    
    # Verify refresh token
    payload = verify_token(token_data.refresh_token)
    if payload is None:
        raise credentials_exception
    
    token_data_obj = TokenData.from_payload(payload)
    if token_data_obj.user_id is None or token_data_obj.token_type != "refresh":
        raise credentials_exception
    
    # Get user
    stmt = select(User).where(User.id == token_data_obj.user_id)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise credentials_exception
    
    # Create new tokens
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=30 * 60  # 30 minutes
    )


@router.post("/forgot-password")
async def forgot_password(
    reset_data: PasswordReset,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check),
    __: None = Depends(track_usage)
):
    """
    Send password reset email.
    
    Args:
        reset_data: Password reset request
        request: FastAPI request object
        db: Database session
        
    Returns:
        Success message
    """
    # Get user by email
    stmt = select(User).where(User.email == reset_data.email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    # Always return success to prevent email enumeration
    message = "If an account with this email exists, a password reset link has been sent."
    
    if user and user.is_active:
        # Generate reset token
        reset_token = generate_reset_token()
        user.password_reset_token = reset_token
        user.password_reset_expires = datetime.utcnow() + timedelta(hours=1)
        
        await db.commit()
        
        # Send reset email
        try:
            email_service = EmailService()
            await email_service.send_password_reset_email(
                user.email,
                user.full_name or user.email,
                reset_token
            )
        except Exception as e:
            logger.error(f"Failed to send password reset email: {e}")
    
    return {"message": message}


@router.post("/reset-password")
async def reset_password(
    reset_data: PasswordResetConfirm,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check),
    __: None = Depends(track_usage)
):
    """
    Reset password using reset token.
    
    Args:
        reset_data: Password reset confirmation
        request: FastAPI request object
        db: Database session
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    # Find user with reset token
    stmt = select(User).where(
        User.password_reset_token == reset_data.token,
        User.password_reset_expires > datetime.utcnow()
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    # Update password
    user.hashed_password = get_password_hash(reset_data.new_password)
    user.password_reset_token = None
    user.password_reset_expires = None
    
    await db.commit()
    
    logger.info(f"Password reset for user: {user.email}")
    return {"message": "Password reset successful"}


@router.post("/verify-email")
async def verify_email(
    token: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit_check)
):
    """
    Verify email address using verification token.
    
    Args:
        token: Email verification token
        request: FastAPI request object
        db: Database session
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If token is invalid
    """
    # Find user with verification token
    stmt = select(User).where(User.email_verification_token == token)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification token"
        )
    
    if user.is_verified:
        return {"message": "Email already verified"}
    
    # Verify email
    user.is_verified = True
    user.email_verified_at = datetime.utcnow()
    user.email_verification_token = None
    
    await db.commit()
    
    logger.info(f"Email verified for user: {user.email}")
    return {"message": "Email verification successful"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user information.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Current user information
    """
    return current_user


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user)
):
    """
    Logout user (client should discard tokens).
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        Success message
    """
    logger.info(f"User logged out: {current_user.email}")
    return {"message": "Logout successful"}


# OAuth endpoints
@router.get("/oauth/{provider}")
async def oauth_login(
    provider: str,
    request: Request
):
    """
    Initiate OAuth login with external provider.
    
    Args:
        provider: OAuth provider (google, github)
        request: FastAPI request object
        
    Returns:
        OAuth authorization URL
        
    Raises:
        HTTPException: If provider is not supported
    """
    oauth_service = OAuthService()
    auth_url = await oauth_service.get_authorization_url(provider)
    
    if not auth_url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth provider '{provider}' not supported"
        )
    
    return {"auth_url": auth_url}


@router.post("/oauth/{provider}/callback")
async def oauth_callback(
    provider: str,
    code: str,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Handle OAuth callback and create/login user.
    
    Args:
        provider: OAuth provider
        code: Authorization code from provider
        request: FastAPI request object
        db: Database session
        
    Returns:
        Access and refresh tokens
        
    Raises:
        HTTPException: If OAuth flow fails
    """
    oauth_service = OAuthService()
    user_info = await oauth_service.get_user_info(provider, code)
    
    if not user_info:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth authentication failed"
        )
    
    # Check if user exists
    stmt = select(User).where(User.email == user_info["email"])
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    
    if user:
        # Update OAuth info for existing user
        if not user.provider_id:
            user.auth_provider = getattr(AuthProvider, provider.upper())
            user.provider_id = user_info["id"]
            user.avatar_url = user_info.get("avatar_url")
            await db.commit()
    else:
        # Create new user
        user = User(
            email=user_info["email"],
            full_name=user_info.get("name"),
            username=user_info.get("username"),
            avatar_url=user_info.get("avatar_url"),
            auth_provider=getattr(AuthProvider, provider.upper()),
            provider_id=user_info["id"],
            is_verified=True,  # OAuth emails are pre-verified
            email_verified_at=datetime.utcnow()
        )
        
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()
    
    # Create tokens
    access_token = create_access_token(subject=user.id)
    refresh_token = create_refresh_token(subject=user.id)
    
    logger.info(f"OAuth login successful: {user.email} via {provider}")
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=30 * 60  # 30 minutes
    )