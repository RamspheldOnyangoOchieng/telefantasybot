from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from sqlalchemy.orm import selectinload
from typing import Optional, List
from .models import User, Message, Purchase, TokenPack
from .schemas import UserCreate, UserUpdate, MessageCreate, PurchaseCreate
from .core.config import settings

# User CRUD operations
async def get_user_by_telegram_id(db: AsyncSession, telegram_id: str) -> Optional[User]:
    """Get user by Telegram ID."""
    result = await db.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()

async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    """Get user by ID."""
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()

async def create_user(db: AsyncSession, user: UserCreate) -> User:
    """Create a new user with default free tokens."""
    db_user = User(
        **user.model_dump(),
        credits=settings.DEFAULT_FREE_TOKENS
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

async def update_user(db: AsyncSession, user_id: int, user_update: UserUpdate) -> Optional[User]:
    """Update user information."""
    await db.execute(
        update(User)
        .where(User.id == user_id)
        .values(**user_update.model_dump(exclude_unset=True))
    )
    await db.commit()
    return await get_user_by_id(db, user_id)

async def update_user_credits(db: AsyncSession, user_id: int, credits_change: int) -> Optional[User]:
    """Update user credits (can be positive or negative)."""
    await db.execute(
        update(User)
        .where(User.id == user_id)
        .values(credits=User.credits + credits_change)
    )
    await db.commit()
    return await get_user_by_id(db, user_id)

async def spend_user_credits(db: AsyncSession, user_id: int, amount: int) -> bool:
    """Spend user credits if they have enough. Returns True if successful."""
    # First check if user has enough credits
    user = await get_user_by_id(db, user_id)
    if not user or user.credits < amount:
        return False
    
    # Deduct credits and update spent counter
    await db.execute(
        update(User)
        .where(and_(User.id == user_id, User.credits >= amount))
        .values(
            credits=User.credits - amount,
            total_credits_spent=User.total_credits_spent + amount
        )
    )
    await db.commit()
    return True

# Message CRUD operations
async def create_message(db: AsyncSession, user_id: int, message: MessageCreate, bot_response: str, tokens_used: int = 1) -> Message:
    """Create a new message record."""
    db_message = Message(
        user_id=user_id,
        user_message=message.user_message,
        bot_response=bot_response,
        tokens_used=tokens_used,
        language=message.language
    )
    db.add(db_message)
    await db.commit()
    await db.refresh(db_message)
    return db_message

async def get_user_messages(db: AsyncSession, user_id: int, limit: int = 10) -> List[Message]:
    """Get recent messages for a user."""
    result = await db.execute(
        select(Message)
        .where(Message.user_id == user_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    return result.scalars().all()

# Purchase CRUD operations
async def create_purchase(db: AsyncSession, user_id: int, purchase: PurchaseCreate) -> Purchase:
    """Create a new purchase record."""
    db_purchase = Purchase(
        user_id=user_id,
        **purchase.model_dump()
    )
    db.add(db_purchase)
    await db.commit()
    await db.refresh(db_purchase)
    return db_purchase

async def get_purchase_by_payment_intent(db: AsyncSession, payment_intent_id: str) -> Optional[Purchase]:
    """Get purchase by Stripe payment intent ID."""
    result = await db.execute(
        select(Purchase).where(Purchase.stripe_payment_intent_id == payment_intent_id)
    )
    return result.scalar_one_or_none()

async def complete_purchase(db: AsyncSession, payment_intent_id: str) -> Optional[Purchase]:
    """Mark purchase as completed and add credits to user."""
    # Get the purchase
    purchase = await get_purchase_by_payment_intent(db, payment_intent_id)
    if not purchase:
        return None
    
    # Update purchase status
    await db.execute(
        update(Purchase)
        .where(Purchase.stripe_payment_intent_id == payment_intent_id)
        .values(
            status="completed",
            completed_at=db.execute(select(db.func.now())).scalar_one()
        )
    )
    
    # Add credits to user
    await db.execute(
        update(User)
        .where(User.id == purchase.user_id)
        .values(
            credits=User.credits + purchase.credits_purchased,
            total_credits_purchased=User.total_credits_purchased + purchase.credits_purchased
        )
    )
    
    await db.commit()
    return await get_purchase_by_payment_intent(db, payment_intent_id)

# Token Pack CRUD operations
async def get_active_token_packs(db: AsyncSession) -> List[TokenPack]:
    """Get all active token packs ordered by display order."""
    result = await db.execute(
        select(TokenPack)
        .where(TokenPack.active == True)
        .order_by(TokenPack.display_order)
    )
    return result.scalars().all()

async def get_token_pack_by_id(db: AsyncSession, pack_id: int) -> Optional[TokenPack]:
    """Get token pack by ID."""
    result = await db.execute(select(TokenPack).where(TokenPack.id == pack_id))
    return result.scalar_one_or_none()

# Statistics
async def get_users_with_low_credits(db: AsyncSession, threshold: int = None) -> List[User]:
    """Get users with credits below threshold."""
    if threshold is None:
        threshold = settings.LOW_BALANCE_THRESHOLD
    
    result = await db.execute(
        select(User).where(and_(User.credits <= threshold, User.status == "active"))
    )
    return result.scalars().all()
