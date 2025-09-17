from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List

from ..core.db import get_db
from ..core.security import verify_telegram_webhook
from ..core.utils import get_logger, APIResponse
from ..schemas import TokenPack, CheckoutRequest, CheckoutResponse
from ..crud import get_active_token_packs, get_token_pack_by_id, get_user_by_telegram_id
from ..services.stripe_service import create_checkout_session

logger = get_logger("payments")
router = APIRouter()

@router.get("/token-packs", response_model=List[TokenPack])
async def get_available_token_packs(
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get all available token packs for purchase."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    token_packs = await get_active_token_packs(db)
    logger.info("Token packs requested", count=len(token_packs))
    
    return token_packs

@router.post("/checkout", response_model=CheckoutResponse)
async def create_payment_checkout(
    request: CheckoutRequest,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Create a Stripe checkout session for token purchase."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    # Verify user exists
    user = await get_user_by_telegram_id(db, request.telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get token pack
    token_pack = await get_token_pack_by_id(db, request.token_pack_id)
    if not token_pack or not token_pack.active:
        raise HTTPException(status_code=404, detail="Token pack not found or inactive")
    
    try:
        # Create Stripe checkout session
        checkout_session = await create_checkout_session(
            user=user,
            token_pack=token_pack,
            success_url=request.success_url,
            cancel_url=request.cancel_url
        )
        
        logger.info(
            "Checkout session created",
            user_id=user.telegram_id[:6] + "***",
            token_pack_id=token_pack.id,
            session_id=checkout_session["id"]
        )
        
        return CheckoutResponse(
            checkout_url=checkout_session["url"],
            session_id=checkout_session["id"]
        )
        
    except Exception as e:
        logger.error("Checkout creation failed", error=str(e), user_id=user.telegram_id[:6] + "***")
        raise HTTPException(status_code=500, detail="Failed to create checkout session")

@router.get("/purchases/{telegram_id}")
async def get_user_purchases(
    telegram_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Get user's purchase history."""
    # Verify webhook token
    if not authorization or not verify_telegram_webhook(authorization.replace("Bearer ", "")):
        raise HTTPException(status_code=401, detail="Invalid authorization")
    
    user = await get_user_by_telegram_id(db, telegram_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    from ..crud import get_user_purchases
    purchases = await get_user_purchases(db, user.id, limit)
    
    return APIResponse.success([
        {
            "id": purchase.id,
            "credits_purchased": purchase.credits_purchased,
            "amount_cents": purchase.amount_cents,
            "currency": purchase.currency,
            "status": purchase.status,
            "product_name": purchase.product_name,
            "created_at": purchase.created_at.isoformat(),
            "completed_at": purchase.completed_at.isoformat() if purchase.completed_at else None
        } for purchase in purchases
    ])
