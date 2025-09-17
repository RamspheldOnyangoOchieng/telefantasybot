from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from ..core.config import settings
from ..core.utils import get_logger
from ..crud import get_user_by_id

logger = get_logger("tokens")

async def check_user_balance(db: AsyncSession, user_id: int, required_credits: int = 1) -> bool:
    """
    Check if user has enough credits for an operation.
    
    Args:
        db: Database session
        user_id: User ID
        required_credits: Always 1 for chat messages (per-message billing)
        
    Returns:
        True if user has enough credits, False otherwise
        
    Note:
        Each chat message costs exactly 1 token regardless of length or complexity.
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        return False
    
    return user.credits >= required_credits

async def get_user_credit_balance(db: AsyncSession, user_id: int) -> int:
    """
    Get user's current credit balance.
    
    Args:
        db: Database session
        user_id: User ID
        
    Returns:
        Number of credits user has
    """
    user = await get_user_by_id(db, user_id)
    return user.credits if user else 0

async def is_low_balance(db: AsyncSession, user_id: int, threshold: Optional[int] = None) -> bool:
    """
    Check if user has low balance.
    
    Args:
        db: Database session
        user_id: User ID
        threshold: Custom threshold (uses config default if None)
        
    Returns:
        True if balance is low, False otherwise
    """
    if threshold is None:
        threshold = settings.LOW_BALANCE_THRESHOLD
    
    balance = await get_user_credit_balance(db, user_id)
    return balance <= threshold

async def calculate_message_cost(message_length: int, model_used: str = "default") -> int:
    """
    Calculate cost in credits for a message.
    Currently simple 1-credit-per-message, but can be extended
    to consider message length, model complexity, etc.
    
    Args:
        message_length: Length of the message
        model_used: AI model used
        
    Returns:
        Number of credits to deduct
    """
    # Simple flat rate for now
    base_cost = settings.TOKEN_COST_PER_MESSAGE
    
    # Could add logic for different models or message lengths
    # if model_used == "premium":
    #     base_cost *= 2
    # if message_length > 1000:
    #     base_cost += 1
    
    return base_cost

def get_token_pack_value(credits: int, price_cents: int) -> float:
    """
    Calculate value per credit for a token pack.
    
    Args:
        credits: Number of credits in pack
        price_cents: Price in cents
        
    Returns:
        Price per credit in cents
    """
    return price_cents / credits if credits > 0 else 0

def format_balance_message(credits: int, language: str = "en") -> str:
    """
    Format balance message for user in their language.
    
    Args:
        credits: User's credit balance
        language: Language code
        
    Returns:
        Formatted balance message
    """
    messages = {
        "en": {
            "balance": f"💰 Your balance: **{credits} tokens**",
            "low": f"⚠️ Low balance: **{credits} tokens**\nUse /buy to purchase more!",
            "empty": "❌ No tokens left! Use /buy to purchase tokens."
        },
        "es": {
            "balance": f"💰 Tu saldo: **{credits} tokens**",
            "low": f"⚠️ Saldo bajo: **{credits} tokens**\n¡Usa /buy para comprar más!",
            "empty": "❌ ¡No te quedan tokens! Usa /buy para comprar tokens."
        },
        "fr": {
            "balance": f"💰 Votre solde: **{credits} tokens**",
            "low": f"⚠️ Solde faible: **{credits} tokens**\nUtilisez /buy pour en acheter plus!",
            "empty": "❌ Plus de tokens! Utilisez /buy pour acheter des tokens."
        },
        "de": {
            "balance": f"💰 Ihr Guthaben: **{credits} Token**",
            "low": f"⚠️ Niedriges Guthaben: **{credits} Token**\nVerwenden Sie /buy, um mehr zu kaufen!",
            "empty": "❌ Keine Token mehr! Verwenden Sie /buy, um Token zu kaufen."
        },
        "it": {
            "balance": f"💰 Il tuo saldo: **{credits} token**",
            "low": f"⚠️ Saldo basso: **{credits} token**\nUsa /buy per comprarne di più!",
            "empty": "❌ Nessun token rimasto! Usa /buy per comprare token."
        }
    }
    
    lang_messages = messages.get(language, messages["en"])
    
    if credits == 0:
        return lang_messages["empty"]
    elif credits <= settings.LOW_BALANCE_THRESHOLD:
        return lang_messages["low"]
    else:
        return lang_messages["balance"]
