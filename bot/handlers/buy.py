from aiogram import Router
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.filters import Command
from utils.api_client import APIClient
from utils.keyboards import get_token_packs_keyboard
import logging

logger = logging.getLogger(__name__)
router = Router()

@router.message(Command("buy"))
async def buy_handler(message: Message):
    """Handle token purchase."""
    user = message.from_user
    
    api_client = APIClient()
    
    try:
        # Get available token packs
        token_packs = await api_client.get_token_packs()
        
        if not token_packs:
            await message.answer("❌ No token packs available right now. Please try again later.")
            return
        
        buy_messages = {
            "en": """🛍️ **Purchase Tokens**

Choose a token pack below:
Each message costs 1 token.""",
            
            "es": """🛍️ **Comprar Tokens**

Elige un paquete de tokens abajo:
Cada mensaje cuesta 1 token.""",
            
            "fr": """🛍️ **Acheter des Tokens**

Choisissez un pack de tokens ci-dessous:
Chaque message coûte 1 token."""
        }
        
        language = user.language_code or "en"
        if language not in buy_messages:
            language = "en"
        
        keyboard = get_token_packs_keyboard(token_packs, language)
        
        await message.answer(
            buy_messages[language],
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        
        logger.info(f"Token packs shown to user {user.id}")
        
    except Exception as e:
        logger.error(f"Error showing token packs to user {user.id}: {e}")
        await message.answer("❌ Error loading token packs. Please try again.")

@router.callback_query(lambda c: c.data.startswith("buy_"))
async def process_token_pack_purchase(callback_query: CallbackQuery):
    """Process token pack selection."""
    user = callback_query.from_user
    pack_id = int(callback_query.data.split("_")[1])
    
    api_client = APIClient()
    
    try:
        # Create checkout session
        checkout_data = {
            "token_pack_id": pack_id,
            "telegram_id": str(user.id),
            "success_url": f"https://t.me/{callback_query.bot.me.username}?start=payment_success",
            "cancel_url": f"https://t.me/{callback_query.bot.me.username}?start=payment_cancelled"
        }
        
        checkout_session = await api_client.create_checkout(checkout_data)
        
        checkout_messages = {
            "en": f"""💳 **Checkout Ready**

Click the button below to complete your purchase securely with Stripe.

🔒 Your payment is processed securely
🎯 Tokens will be added immediately after payment

[Complete Purchase]({checkout_session['checkout_url']})""",
            
            "es": f"""💳 **Pago Listo**

Haz clic en el botón de abajo para completar tu compra de forma segura con Stripe.

🔒 Tu pago se procesa de forma segura
🎯 Los tokens se añadirán inmediatamente después del pago

[Completar Compra]({checkout_session['checkout_url']})""",
            
            "fr": f"""💳 **Commande Prête**

Cliquez sur le bouton ci-dessous pour effectuer votre achat en toute sécurité avec Stripe.

🔒 Votre paiement est traité en toute sécurité
🎯 Les tokens seront ajoutés immédiatement après le paiement

[Finaliser l'Achat]({checkout_session['checkout_url']})"""
        }
        
        language = user.language_code or "en"
        if language not in checkout_messages:
            language = "en"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 Pay with Stripe", url=checkout_session["checkout_url"])]
        ])
        
        await callback_query.message.answer(
            checkout_messages[language],
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        
        await callback_query.answer()
        
        logger.info(f"Checkout session created for user {user.id}, pack {pack_id}")
        
    except Exception as e:
        logger.error(f"Error creating checkout for user {user.id}: {e}")
        
        error_messages = {
            "en": "❌ Error creating payment. Please try again.",
            "es": "❌ Error creando pago. Por favor intenta de nuevo.",
            "fr": "❌ Erreur de création de paiement. Veuillez réessayer."
        }
        
        language = user.language_code or "en"
        await callback_query.message.answer(
            error_messages.get(language, error_messages["en"])
        )
        await callback_query.answer()
