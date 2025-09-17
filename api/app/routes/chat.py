from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import time

from ..core.db import get_db
from ..core.security import verify_telegram_webhook
from ..core.utils import get_logger, log_execution_time, APIResponse
from ..schemas import ChatRequest, ChatResponse
from ..crud import get_user_by_telegram_id, spend_user_credits, create_message
from ..ai_client import get_ai_response
from ..services.tokens import check_user_balance

logger = get_logger("chat")
router = APIRouter()

@router.post("/chat", response_model=ChatResponse)
@log_execution_time
async def chat_with_ai(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """
    Process a chat message from the Telegram bot.
    Requires valid telegram webhook token for security.
    """
    # Verify webhook token for security
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    start_time = time.time()
    
    try:
        # Get or create user
        user = await get_user_by_telegram_id(db, request.telegram_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found. Please start the bot first.")
        
        # Check if user has enough credits
        if not await check_user_balance(db, user.id, required_credits=1):
            raise HTTPException(
                status_code=402,
                detail="Insufficient credits. Please purchase more tokens to continue chatting."
            )
        
        # Get AI response
        ai_response = await get_ai_response(
            message=request.message,
            user_id=user.telegram_id,
            language=request.language or user.language_code
        )
        
        # Spend credits
        credits_spent = await spend_user_credits(db, user.id, 1)
        if not credits_spent:
            raise HTTPException(status_code=402, detail="Failed to deduct credits")
        
        # Record the conversation
        await create_message(
            db=db,
            user_id=user.id,
            message=request,
            bot_response=ai_response.get("response", ""),
            tokens_used=1
        )
        
        # Get updated user info for remaining credits
        updated_user = await get_user_by_telegram_id(db, request.telegram_id)
        response_time_ms = int((time.time() - start_time) * 1000)
        
        logger.info(
            "Chat processed successfully",
            user_id=user.telegram_id[:6] + "***",
            credits_remaining=updated_user.credits,
            response_time_ms=response_time_ms
        )
        
        return ChatResponse(
            response=ai_response.get("response", ""),
            tokens_used=1,
            remaining_credits=updated_user.credits,
            model_used=ai_response.get("model", "novita"),
            response_time_ms=response_time_ms
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Chat processing failed", error=str(e), user_id=request.telegram_id[:6] + "***")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/chat/history/{telegram_id}")
async def get_chat_history(
    telegram_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get recent chat history for a user."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    from ..crud import get_user_messages
    messages = await get_user_messages(db, user.id, limit)
    
    return APIResponse.success([
        {
            "user_message": msg.user_message,
            "bot_response": msg.bot_response,
            "tokens_used": msg.tokens_used,
            "created_at": msg.created_at.isoformat(),
            "language": msg.language
        } for msg in messages
    ])
