from fastapi import APIRouter, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import stripe
import json

from ..core.db import get_db
from ..core.config import settings
from ..core.utils import get_logger
from ..crud import get_purchase_by_payment_intent, complete_purchase

logger = get_logger("stripe_webhook")
router = APIRouter()

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

@router.post("/stripe")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events."""
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')
    
    try:
        # Verify webhook signature
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        logger.error("Invalid payload in Stripe webhook")
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.SignatureVerificationError:
        logger.error("Invalid signature in Stripe webhook")
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle the event
    try:
        if event['type'] == 'payment_intent.succeeded':
            await handle_payment_succeeded(event['data']['object'])
        elif event['type'] == 'payment_intent.payment_failed':
            await handle_payment_failed(event['data']['object'])
        else:
            logger.info(f"Unhandled event type: {event['type']}")
            
    except Exception as e:
        logger.error("Error processing webhook", error=str(e), event_type=event['type'])
        raise HTTPException(status_code=500, detail="Webhook processing failed")
    
    return {"status": "success"}

async def handle_payment_succeeded(payment_intent):
    """Handle successful payment."""
    payment_intent_id = payment_intent['id']
    
    logger.info("Payment succeeded", payment_intent_id=payment_intent_id)
    
    # Get database session (need to handle this properly in production)
    from ..core.db import async_session
    async with async_session() as db:
        # Complete the purchase
        purchase = await complete_purchase(db, payment_intent_id)
        
        if purchase:
            logger.info(
                "Purchase completed",
                payment_intent_id=payment_intent_id,
                user_id=purchase.user_id,
                credits_added=purchase.credits_purchased
            )
            
            # TODO: Send notification to bot about successful purchase
            # await notify_bot_of_purchase(purchase)
        else:
            logger.warning("Purchase not found for payment intent", payment_intent_id=payment_intent_id)

async def handle_payment_failed(payment_intent):
    """Handle failed payment."""
    payment_intent_id = payment_intent['id']
    
    logger.warning("Payment failed", payment_intent_id=payment_intent_id)
    
    # Update purchase status to failed
    from ..core.db import async_session
    async with async_session() as db:
        from sqlalchemy import update
        from ..models import Purchase
        
        await db.execute(
            update(Purchase)
            .where(Purchase.stripe_payment_intent_id == payment_intent_id)
            .values(status="failed")
        )
        await db.commit()
        
        logger.info("Purchase marked as failed", payment_intent_id=payment_intent_id)
