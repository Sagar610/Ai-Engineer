"""
Code Generation API endpoints.
Main functionality for AI-powered code generation.
"""

import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc
from pydantic import BaseModel, validator
import logging

from app.core.database import get_db
from app.models.user import User
from app.models.generation import Generation, GenerationType, GenerationStatus
from app.api.deps import (
    get_current_user, 
    check_generation_limit,
    rate_limit_check, 
    track_usage,
    get_query_params,
    CommonQueryParams
)
from app.services.ai_agent import ai_agent, GenerationRequest
from app.services.usage_tracker import UsageTracker

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/generations", tags=["code-generation"])


# Pydantic models
class GenerationCreate(BaseModel):
    """Code generation request."""
    title: str
    description: str
    generation_type: GenerationType
    tech_stack: List[str]
    requirements: Dict[str, Any] = {}
    context: Optional[str] = None
    complexity: str = "medium"
    include_tests: bool = True
    include_docs: bool = True
    
    @validator("title")
    def validate_title(cls, v):
        if len(v.strip()) < 3:
            raise ValueError("Title must be at least 3 characters long")
        if len(v) > 200:
            raise ValueError("Title must be less than 200 characters")
        return v.strip()
    
    @validator("description")
    def validate_description(cls, v):
        if len(v.strip()) < 10:
            raise ValueError("Description must be at least 10 characters long")
        if len(v) > 5000:
            raise ValueError("Description must be less than 5000 characters")
        return v.strip()
    
    @validator("tech_stack")
    def validate_tech_stack(cls, v):
        if not v:
            raise ValueError("At least one technology must be specified")
        if len(v) > 10:
            raise ValueError("Maximum 10 technologies allowed")
        return [tech.strip() for tech in v if tech.strip()]
    
    @validator("complexity")
    def validate_complexity(cls, v):
        if v not in ["simple", "medium", "complex"]:
            raise ValueError("Complexity must be 'simple', 'medium', or 'complex'")
        return v


class GenerationUpdate(BaseModel):
    """Update generation request."""
    title: Optional[str] = None
    user_rating: Optional[int] = None
    user_feedback: Optional[str] = None
    is_bookmarked: Optional[bool] = None
    
    @validator("user_rating")
    def validate_rating(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError("Rating must be between 1 and 5")
        return v


class GenerationResponse(BaseModel):
    """Generation response."""
    id: int
    title: str
    description: str
    generation_type: str
    tech_stack: List[str]
    requirements: Dict[str, Any]
    context: Optional[str]
    
    # Results
    generated_code: Optional[str]
    file_structure: Optional[Dict[str, Any]]
    explanation: Optional[str]
    suggestions: Optional[List[str]]
    
    # Metadata
    status: str
    error_message: Optional[str]
    processing_time: Optional[float]
    tokens_used: Optional[int]
    confidence_score: Optional[float]
    complexity_score: Optional[int]
    
    # User feedback
    user_rating: Optional[int]
    user_feedback: Optional[str]
    is_bookmarked: bool
    
    # Timestamps
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class GenerationListResponse(BaseModel):
    """Generation list response."""
    items: List[GenerationResponse]
    total: int
    skip: int
    limit: int
    has_more: bool


@router.post("/", response_model=GenerationResponse, status_code=status.HTTP_201_CREATED)
async def create_generation(
    generation_data: GenerationCreate,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(check_generation_limit),
    _: None = Depends(rate_limit_check),
    __: None = Depends(track_usage)
):
    """
    Create a new code generation request.
    
    Args:
        generation_data: Generation request data
        background_tasks: FastAPI background tasks
        request: FastAPI request object
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Created generation with pending status
        
    Raises:
        HTTPException: If validation fails or limit exceeded
    """
    # Create generation record
    new_generation = Generation(
        user_id=current_user.id,
        title=generation_data.title,
        description=generation_data.description,
        generation_type=generation_data.generation_type,
        tech_stack=generation_data.tech_stack,
        requirements=generation_data.requirements,
        context=generation_data.context,
        status=GenerationStatus.PENDING
    )
    
    db.add(new_generation)
    await db.commit()
    await db.refresh(new_generation)
    
    # Update user generation count
    current_user.monthly_generations += 1
    await db.commit()
    
    # Start background generation
    background_tasks.add_task(
        process_generation,
        generation_id=new_generation.id,
        generation_data=generation_data
    )
    
    logger.info(f"Generation created: {new_generation.id} for user {current_user.id}")
    return new_generation


async def process_generation(generation_id: int, generation_data: GenerationCreate):
    """
    Background task to process code generation.
    
    Args:
        generation_id: Generation ID to process
        generation_data: Generation request data
    """
    from app.core.database import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        try:
            # Get generation record
            stmt = select(Generation).where(Generation.id == generation_id)
            result = await db.execute(stmt)
            generation = result.scalar_one_or_none()
            
            if not generation:
                logger.error(f"Generation {generation_id} not found")
                return
            
            # Update status to processing
            generation.status = GenerationStatus.PROCESSING
            await db.commit()
            
            # Create AI agent request
            ai_request = GenerationRequest(
                title=generation_data.title,
                description=generation_data.description,
                generation_type=generation_data.generation_type,
                tech_stack=generation_data.tech_stack,
                requirements=generation_data.requirements,
                context=generation_data.context,
                complexity=generation_data.complexity,
                include_tests=generation_data.include_tests,
                include_docs=generation_data.include_docs
            )
            
            # Generate code using AI agent
            result = await ai_agent.generate_code(ai_request)
            
            # Update generation with results
            generation.generated_code = result.generated_code
            generation.file_structure = result.file_structure
            generation.explanation = result.explanation
            generation.suggestions = result.suggestions
            generation.confidence_score = result.confidence_score
            generation.complexity_score = result.complexity_score
            generation.tokens_used = result.tokens_used
            generation.processing_time = result.processing_time
            generation.status = GenerationStatus.COMPLETED
            generation.completed_at = datetime.utcnow()
            
            await db.commit()
            
            # Track usage for analytics
            usage_tracker = UsageTracker()
            await usage_tracker.track_generation(generation)
            
            logger.info(f"Generation {generation_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Generation {generation_id} failed: {e}")
            
            # Update generation with error
            generation.status = GenerationStatus.FAILED
            generation.error_message = str(e)
            await db.commit()


@router.get("/", response_model=GenerationListResponse)
async def list_generations(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    params: CommonQueryParams = Depends(get_query_params),
    generation_type: Optional[GenerationType] = None,
    status: Optional[GenerationStatus] = None,
    bookmarked_only: bool = False
):
    """
    List user's code generations with filtering and pagination.
    
    Args:
        request: FastAPI request object
        db: Database session
        current_user: Current authenticated user
        params: Common query parameters
        generation_type: Filter by generation type
        status: Filter by status
        bookmarked_only: Show only bookmarked generations
        
    Returns:
        Paginated list of generations
    """
    # Build query
    query = select(Generation).where(Generation.user_id == current_user.id)
    
    # Apply filters
    if generation_type:
        query = query.where(Generation.generation_type == generation_type)
    
    if status:
        query = query.where(Generation.status == status)
    
    if bookmarked_only:
        query = query.where(Generation.is_bookmarked == True)
    
    if params.search:
        search_term = f"%{params.search}%"
        query = query.where(
            or_(
                Generation.title.ilike(search_term),
                Generation.description.ilike(search_term)
            )
        )
    
    # Apply sorting
    if params.sort_by == "created_at":
        order_col = Generation.created_at
    elif params.sort_by == "title":
        order_col = Generation.title
    elif params.sort_by == "status":
        order_col = Generation.status
    else:
        order_col = Generation.created_at
    
    if params.sort_desc:
        query = query.order_by(desc(order_col))
    else:
        query = query.order_by(order_col)
    
    # Get total count
    count_query = select(Generation).where(Generation.user_id == current_user.id)
    if generation_type:
        count_query = count_query.where(Generation.generation_type == generation_type)
    if status:
        count_query = count_query.where(Generation.status == status)
    if bookmarked_only:
        count_query = count_query.where(Generation.is_bookmarked == True)
    if params.search:
        search_term = f"%{params.search}%"
        count_query = count_query.where(
            or_(
                Generation.title.ilike(search_term),
                Generation.description.ilike(search_term)
            )
        )
    
    total_result = await db.execute(count_query)
    total = len(total_result.fetchall())
    
    # Apply pagination
    query = query.offset(params.skip).limit(params.limit)
    
    # Execute query
    result = await db.execute(query)
    generations = result.scalars().all()
    
    return GenerationListResponse(
        items=generations,
        total=total,
        skip=params.skip,
        limit=params.limit,
        has_more=params.skip + len(generations) < total
    )


@router.get("/{generation_id}", response_model=GenerationResponse)
async def get_generation(
    generation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a specific generation by ID.
    
    Args:
        generation_id: Generation ID
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Generation details
        
    Raises:
        HTTPException: If generation not found or access denied
    """
    stmt = select(Generation).where(
        and_(
            Generation.id == generation_id,
            Generation.user_id == current_user.id
        )
    )
    result = await db.execute(stmt)
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found"
        )
    
    return generation


@router.put("/{generation_id}", response_model=GenerationResponse)
async def update_generation(
    generation_id: int,
    update_data: GenerationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update generation (rating, feedback, bookmark status).
    
    Args:
        generation_id: Generation ID
        update_data: Update data
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Updated generation
        
    Raises:
        HTTPException: If generation not found or access denied
    """
    stmt = select(Generation).where(
        and_(
            Generation.id == generation_id,
            Generation.user_id == current_user.id
        )
    )
    result = await db.execute(stmt)
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found"
        )
    
    # Update fields
    if update_data.title is not None:
        generation.title = update_data.title
    if update_data.user_rating is not None:
        generation.user_rating = update_data.user_rating
    if update_data.user_feedback is not None:
        generation.user_feedback = update_data.user_feedback
    if update_data.is_bookmarked is not None:
        generation.is_bookmarked = update_data.is_bookmarked
    
    await db.commit()
    await db.refresh(generation)
    
    logger.info(f"Generation {generation_id} updated by user {current_user.id}")
    return generation


@router.delete("/{generation_id}")
async def delete_generation(
    generation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a generation.
    
    Args:
        generation_id: Generation ID
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Success message
        
    Raises:
        HTTPException: If generation not found or access denied
    """
    stmt = select(Generation).where(
        and_(
            Generation.id == generation_id,
            Generation.user_id == current_user.id
        )
    )
    result = await db.execute(stmt)
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found"
        )
    
    await db.delete(generation)
    await db.commit()
    
    logger.info(f"Generation {generation_id} deleted by user {current_user.id}")
    return {"message": "Generation deleted successfully"}


@router.post("/{generation_id}/regenerate", response_model=GenerationResponse)
async def regenerate_code(
    generation_id: int,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(check_generation_limit),
    _: None = Depends(rate_limit_check)
):
    """
    Regenerate code for an existing generation.
    
    Args:
        generation_id: Generation ID to regenerate
        background_tasks: FastAPI background tasks
        request: FastAPI request object
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Updated generation with pending status
        
    Raises:
        HTTPException: If generation not found or limit exceeded
    """
    stmt = select(Generation).where(
        and_(
            Generation.id == generation_id,
            Generation.user_id == current_user.id
        )
    )
    result = await db.execute(stmt)
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found"
        )
    
    # Reset generation status and clear previous results
    generation.status = GenerationStatus.PENDING
    generation.generated_code = None
    generation.file_structure = None
    generation.explanation = None
    generation.suggestions = None
    generation.error_message = None
    generation.processing_time = None
    generation.tokens_used = None
    generation.confidence_score = None
    generation.complexity_score = None
    generation.completed_at = None
    
    await db.commit()
    
    # Update user generation count
    current_user.monthly_generations += 1
    await db.commit()
    
    # Create generation data from existing generation
    generation_data = GenerationCreate(
        title=generation.title,
        description=generation.description,
        generation_type=generation.generation_type,
        tech_stack=generation.tech_stack,
        requirements=generation.requirements,
        context=generation.context
    )
    
    # Start background generation
    background_tasks.add_task(
        process_generation,
        generation_id=generation.id,
        generation_data=generation_data
    )
    
    logger.info(f"Generation {generation_id} regenerated by user {current_user.id}")
    return generation


@router.get("/{generation_id}/export")
async def export_generation(
    generation_id: int,
    format: str = "json",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Export generation in various formats.
    
    Args:
        generation_id: Generation ID
        format: Export format (json, zip, markdown)
        db: Database session
        current_user: Current authenticated user
        
    Returns:
        Exported generation data
        
    Raises:
        HTTPException: If generation not found or format not supported
    """
    stmt = select(Generation).where(
        and_(
            Generation.id == generation_id,
            Generation.user_id == current_user.id
        )
    )
    result = await db.execute(stmt)
    generation = result.scalar_one_or_none()
    
    if not generation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation not found"
        )
    
    if generation.status != GenerationStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Generation not completed yet"
        )
    
    if format == "json":
        return {
            "generation": generation,
            "export_format": "json",
            "exported_at": datetime.utcnow()
        }
    elif format == "markdown":
        # Generate markdown export
        markdown_content = f"""# {generation.title}

## Description
{generation.description}

## Generated Code
```{generation.tech_stack[0] if generation.tech_stack else ''}
{generation.generated_code}
```

## Explanation
{generation.explanation}

## Tech Stack
- {chr(10).join(f"- {tech}" for tech in generation.tech_stack)}

## Suggestions
{chr(10).join(f"- {suggestion}" for suggestion in generation.suggestions or [])}
"""
        return {
            "content": markdown_content,
            "filename": f"{generation.title.replace(' ', '_')}.md",
            "export_format": "markdown"
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format not supported. Use 'json' or 'markdown'"
        )