from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from ..core.db import get_db
from ..core.security import verify_telegram_webhook
from ..core.utils import get_logger, APIResponse
from ..schemas import User, UserCreate, UserUpdate, BalanceResponse, UserStats
from ..crud import (
    get_user_by_telegram_id, 
    get_user_by_id,
    create_user, 
    update_user,
    get_user_messages
)

logger = get_logger("users")
router = APIRouter()

@router.post("/users", response_model=User)
async def create_new_user(
    user: UserCreate,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Create a new user (called by bot on /start)."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    # Check if user already exists
    existing_user = await get_user_by_telegram_id(db, user.telegram_id)
    if existing_user:
        logger.info("User already exists", telegram_id=user.telegram_id[:6] + "***")
        return existing_user
    
    # Create new user
    new_user = await create_user(db, user)
    logger.info("New user created", telegram_id=user.telegram_id[:6] + "***", credits=new_user.credits)
    
    return new_user

@router.get("/users/{telegram_id}", response_model=User)
async def get_user_info(
    telegram_id: str,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get user information."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user

@router.put("/users/{telegram_id}", response_model=User)
async def update_user_info(
    telegram_id: str,
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Update user information."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    updated_user = await update_user(db, user.id, user_update)
    logger.info("User updated", telegram_id=telegram_id[:6] + "***")
    
    return updated_user

@router.get("/users/{telegram_id}/balance", response_model=BalanceResponse)
async def get_user_balance(
    telegram_id: str,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get user's token balance."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return BalanceResponse(
        credits=user.credits,
        total_purchased=user.total_credits_purchased,
        total_spent=user.total_credits_spent,
        low_balance_warning=user.credits <= 5
    )

@router.get("/users/{telegram_id}/stats", response_model=UserStats)
async def get_user_stats(
    telegram_id: str,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get user statistics."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get user messages for stats
    messages = await get_user_messages(db, user.id, limit=1000)  # Get more for accurate stats
    
    total_messages = len(messages)
    total_tokens_spent = sum(msg.tokens_used for msg in messages)
    avg_tokens_per_message = total_tokens_spent / total_messages if total_messages > 0 else 0
    
    # Calculate days active (simplified)
    from datetime import datetime
    days_active = (datetime.utcnow() - user.created_at.replace(tzinfo=None)).days + 1
    
    # Find favorite language
    language_counts = {}
    for msg in messages:
        if msg.language:
            language_counts[msg.language] = language_counts.get(msg.language, 0) + 1
    
    favorite_language = max(language_counts, key=language_counts.get) if language_counts else user.language_code
    
    return UserStats(
        total_messages=total_messages,
        total_tokens_spent=total_tokens_spent,
        avg_tokens_per_message=round(avg_tokens_per_message, 2),
        days_active=days_active,
        favorite_language=favorite_language
    )
