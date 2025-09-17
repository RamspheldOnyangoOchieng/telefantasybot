from aiogram import Router, F
from aiogram.types import Message
from utils.api_client import APIClient
import logging

logger = logging.getLogger(__name__)
router = Router()

@router.message(F.text & ~F.text.startswith("/"))
async def chat_handler(message: Message):
    """Handle regular chat messages."""
    user = message.from_user
    text = message.text
    
    if not text or text.strip() == "":
        return
    
    api_client = APIClient()
    
    try:
        # Check if user exists and is verified
        user_info = await api_client.get_user(str(user.id))
        
        if not user_info:
            await message.answer(
                "❌ Please start the bot first with /start",
                parse_mode="Markdown"
            )
            return

        # Check if user has enough credits (1 token per message)
        if user_info.get("credits", 0) <= 0:
            no_credits_messages = {
                "en": "❌ **No tokens left!**\n\nEach message costs 1 token. Use /buy to purchase more!",
                "es": "❌ **¡Sin tokens!**\n\nCada mensaje cuesta 1 token. ¡Usa /buy para comprar más!",
                "fr": "❌ **Plus de tokens!**\n\nChaque message coûte 1 token. Utilisez /buy pour en acheter plus!"
            }
            
            language = user.language_code or "en"
            await message.answer(
                no_credits_messages.get(language, no_credits_messages["en"]),
                parse_mode="Markdown"
            )
            return
        
        # Show typing indicator
        await message.bot.send_chat_action(message.chat.id, "typing")
        
        # Send message to AI API
        chat_request = {
            "message": text,
            "telegram_id": str(user.id),
            "language": user.language_code or "en"
        }
        
        response = await api_client.send_chat_message(chat_request)
        
        if response.get("success"):
            ai_response = response["data"]["response"]
            remaining_credits = response["data"]["remaining_credits"]
            
            # Add balance warning if low
            if remaining_credits <= 5:
                low_balance_warnings = {
                    "en": f"\n\n💰 **{remaining_credits} tokens left** - Each message costs 1 token. Use /buy to get more!",
                    "es": f"\n\n💰 **{remaining_credits} tokens restantes** - Cada mensaje cuesta 1 token. ¡Usa /buy para obtener más!",
                    "fr": f"\n\n💰 **{remaining_credits} tokens restants** - Chaque message coûte 1 token. Utilisez /buy pour en obtenir plus!"
                }
                
                language = user.language_code or "en"
                ai_response += low_balance_warnings.get(language, low_balance_warnings["en"])
            
            await message.answer(ai_response, parse_mode="Markdown")
            
            logger.info(f"Chat processed for user {user.id}, 1 token spent, {remaining_credits} tokens remaining")
            
        else:
            error_message = response.get("message", "Unknown error")
            
            if "Insufficient credits" in error_message:
                await message.answer(
                    "❌ **No tokens left!**\n\nEach message costs 1 token. Use /buy to purchase more tokens!",
                    parse_mode="Markdown"
                )
            else:
                await message.answer(
                    "❌ Sorry, I'm having trouble right now. Please try again in a moment.",
                    parse_mode="Markdown"
                )
        
    except Exception as e:
        logger.error(f"Error processing chat for user {user.id}: {e}")
        
        error_messages = {
            "en": "❌ Sorry, something went wrong. Please try again.",
            "es": "❌ Lo siento, algo salió mal. Por favor intenta de nuevo.",
            "fr": "❌ Désolé, quelque chose s'est mal passé. Veuillez réessayer."
        }
        
        language = user.language_code or "en"
        await message.answer(error_messages.get(language, error_messages["en"]))
