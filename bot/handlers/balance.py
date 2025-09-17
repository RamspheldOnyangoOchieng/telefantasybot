from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from utils.api_client import APIClient
import logging

logger = logging.getLogger(__name__)
router = Router()

@router.message(Command("balance"))
async def balance_handler(message: Message):
    """Handle balance check."""
    user = message.from_user
    
    api_client = APIClient()
    
    try:
        balance_info = await api_client.get_balance(str(user.id))
        
        credits = balance_info.get("credits", 0)
        total_purchased = balance_info.get("total_purchased", 0)
        total_spent = balance_info.get("total_spent", 0)
        
        balance_messages = {
            "en": f"""💰 **Your Token Balance**

🪙 **Current Balance:** {credits} tokens
📊 **Purchased:** {total_purchased} tokens
💸 **Spent:** {total_spent} tokens

💬 **Cost:** 1 token per message
{get_balance_status_message(credits, "en")}

🛍️ Need more tokens? Use /buy""",
            
            "es": f"""💰 **Tu Saldo de Tokens**

🪙 **Saldo Actual:** {credits} tokens
📊 **Comprados:** {total_purchased} tokens
💸 **Gastados:** {total_spent} tokens

💬 **Costo:** 1 token por mensaje
{get_balance_status_message(credits, "es")}

🛍️ ¿Necesitas más tokens? Usa /buy""",
            
            "fr": f"""💰 **Votre Solde de Tokens**

🪙 **Solde Actuel:** {credits} tokens
📊 **Achetés:** {total_purchased} tokens
💸 **Dépensés:** {total_spent} tokens

💬 **Coût:** 1 token par message

{get_balance_status_message(credits, "fr")}

🛍️ Besoin de plus de tokens? Utilisez /buy"""
        }
        
        language = user.language_code or "en"
        if language not in balance_messages:
            language = "en"
        
        await message.answer(
            balance_messages[language],
            parse_mode="Markdown"
        )
        
        logger.info(f"Balance check for user {user.id}: {credits} tokens")
        
    except Exception as e:
        logger.error(f"Error getting balance for user {user.id}: {e}")
        
        error_messages = {
            "en": "❌ Error retrieving balance. Please try again.",
            "es": "❌ Error obteniendo saldo. Por favor intenta de nuevo.",
            "fr": "❌ Erreur lors de la récupération du solde. Veuillez réessayer."
        }
        
        language = user.language_code or "en"
        await message.answer(error_messages.get(language, error_messages["en"]))

def get_balance_status_message(credits: int, language: str) -> str:
    """Get status message based on balance."""
    if credits == 0:
        messages = {
            "en": "⛔ **Out of tokens!** Purchase more to continue chatting.",
            "es": "⛔ **¡Sin tokens!** Compra más para seguir chateando.",
            "fr": "⛔ **Plus de tokens!** Achetez-en plus pour continuer à discuter."
        }
    elif credits <= 5:
        messages = {
            "en": "⚠️ **Low balance!** Consider purchasing more tokens.",
            "es": "⚠️ **¡Saldo bajo!** Considera comprar más tokens.",
            "fr": "⚠️ **Solde faible!** Considérez acheter plus de tokens."
        }
    else:
        messages = {
            "en": "✅ **Good balance!** You're all set to chat.",
            "es": "✅ **¡Buen saldo!** Estás listo para chatear.",
            "fr": "✅ **Bon solde!** Vous êtes prêt à discuter."
        }
    
    return messages.get(language, messages["en"])
