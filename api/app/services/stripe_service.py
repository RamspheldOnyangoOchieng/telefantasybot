import stripe
from typing import Dict, Optional
from ..core.config import settings
from ..core.utils import get_logger
from ..models import User, TokenPack
from ..crud import create_purchase
from ..schemas import PurchaseCreate

logger = get_logger("stripe_service")

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

async def create_checkout_session(
    user: User,
    token_pack: TokenPack,
    success_url: Optional[str] = None,
    cancel_url: Optional[str] = None
) -> Dict:
    """
    Create a Stripe checkout session for token purchase.
    
    Args:
        user: User making the purchase
        token_pack: Token pack being purchased
        success_url: URL to redirect after successful payment
        cancel_url: URL to redirect after cancelled payment
        
    Returns:
        Checkout session data
    """
    try:
        # Default URLs if not provided
        if not success_url:
            from ..core.config import settings
            success_url = settings.TELEGRAM_WEBHOOK_URL + "/payment_success"
        if not cancel_url:
            from ..core.config import settings
            cancel_url = settings.TELEGRAM_WEBHOOK_URL + "/payment_cancelled"
        
        # Create Stripe checkout session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price': token_pack.stripe_price_id,
                'quantity': 1,
            }],
            mode='payment',
            success_url=success_url + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=cancel_url,
            customer_email=None,  # We don't collect emails
            metadata={
                'user_id': str(user.id),
                'telegram_id': user.telegram_id,
                'token_pack_id': str(token_pack.id),
                'credits': str(token_pack.credits)
            },
            # Allow promotion codes
            allow_promotion_codes=True,
        )
        
        logger.info(
            "Stripe checkout session created",
            session_id=session.id,
            user_id=user.telegram_id[:6] + "***",
            token_pack_id=token_pack.id,
            amount=token_pack.price_cents
        )
        
        # Create purchase record in our database
        from sqlalchemy.ext.asyncio import AsyncSession
        from ..core.db import async_session
        
        async with async_session() as db:
            await create_purchase(db, user.id, PurchaseCreate(
                stripe_payment_intent_id=session.payment_intent,
                stripe_checkout_session_id=session.id,
                credits_purchased=token_pack.credits,
                amount_cents=token_pack.price_cents,
                currency=token_pack.currency,
                product_name=token_pack.name
            ))
        
        return {
            "id": session.id,
            "url": session.url,
            "payment_intent": session.payment_intent
        }
        
    except Exception as e:
        logger.error("Failed to create checkout session", error=str(e))
        raise

async def create_token_pack_products():
    """
    Create Stripe products and prices for token packs.
    This should be run during initial setup.
    """
    token_packs = [
        {"name": "Starter Pack", "credits": 50, "price_cents": 499, "description": "50 tokens to get started"},
        {"name": "Popular Pack", "credits": 200, "price_cents": 1499, "description": "200 tokens - Best value!"},
        {"name": "Premium Pack", "credits": 500, "price_cents": 2999, "description": "500 tokens for power users"},
        {"name": "Ultimate Pack", "credits": 1000, "price_cents": 4999, "description": "1000 tokens - Maximum value"},
    ]
    
    created_packs = []
    
    for pack_data in token_packs:
        try:
            # Create Stripe product
            product = stripe.Product.create(
                name=pack_data["name"],
                description=pack_data["description"],
                metadata={
                    "credits": str(pack_data["credits"]),
                    "type": "token_pack"
                }
            )
            
            # Create Stripe price
            price = stripe.Price.create(
                unit_amount=pack_data["price_cents"],
                currency="usd",
                product=product.id,
            )
            
            created_packs.append({
                "name": pack_data["name"],
                "credits": pack_data["credits"],
                "price_cents": pack_data["price_cents"],
                "description": pack_data["description"],
                "stripe_product_id": product.id,
                "stripe_price_id": price.id
            })
            
            logger.info(
                "Token pack created in Stripe",
                name=pack_data["name"],
                product_id=product.id,
                price_id=price.id
            )
            
        except Exception as e:
            logger.error("Failed to create token pack", error=str(e), pack=pack_data["name"])
    
    return created_packs

def format_price(price_cents: int, currency: str = "usd") -> str:
    """Format price for display."""
    if currency.lower() == "usd":
        return f"${price_cents / 100:.2f}"
    return f"{price_cents / 100:.2f} {currency.upper()}"

def calculate_savings(credits: int, price_cents: int, base_pack_credits: int = 50, base_pack_price: int = 499) -> float:
    """Calculate percentage savings compared to base pack."""
    base_price_per_credit = base_pack_price / base_pack_credits
    current_price_per_credit = price_cents / credits
    
    savings_per_credit = base_price_per_credit - current_price_per_credit
    savings_percentage = (savings_per_credit / base_price_per_credit) * 100
    
    return max(0, savings_percentage)
