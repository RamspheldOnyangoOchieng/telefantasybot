from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Dict

def get_welcome_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    """Get welcome keyboard with verification and balance options."""
    buttons = {
        "en": [
            [InlineKeyboardButton(text="✅ Verify Age (18+)", callback_data="verify_18")],
            [InlineKeyboardButton(text="💰 Check Balance", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Buy Tokens", callback_data="buy")]
        ],
        "es": [
            [InlineKeyboardButton(text="✅ Verificar Edad (18+)", callback_data="verify_18")],
            [InlineKeyboardButton(text="💰 Ver Saldo", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Comprar Tokens", callback_data="buy")]
        ],
        "fr": [
            [InlineKeyboardButton(text="✅ Vérifier l'âge (18+)", callback_data="verify_18")],
            [InlineKeyboardButton(text="💰 Voir le Solde", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Acheter des Tokens", callback_data="buy")]
        ]
    }
    
    return InlineKeyboardMarkup(
        inline_keyboard=buttons.get(language, buttons["en"])
    )

def get_verification_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    """Get age verification keyboard."""
    buttons = {
        "en": [
            [InlineKeyboardButton(text="✅ I am 18+ years old", callback_data="confirm_18")]
        ],
        "es": [
            [InlineKeyboardButton(text="✅ Tengo 18+ años", callback_data="confirm_18")]
        ],
        "fr": [
            [InlineKeyboardButton(text="✅ J'ai 18+ ans", callback_data="confirm_18")]
        ]
    }
    
    return InlineKeyboardMarkup(
        inline_keyboard=buttons.get(language, buttons["en"])
    )

def get_token_packs_keyboard(token_packs: List[Dict], language: str = "en") -> InlineKeyboardMarkup:
    """Generate keyboard for token pack selection."""
    keyboard = []
    
    for pack in token_packs:
        # Calculate price per token for display
        price_per_token = pack["price_cents"] / pack["credits"] / 100
        
        # Format pack display text
        pack_texts = {
            "en": f"🪙 {pack['credits']} tokens - ${pack['price_cents']/100:.2f} (${price_per_token:.3f}/token)",
            "es": f"🪙 {pack['credits']} tokens - ${pack['price_cents']/100:.2f} (${price_per_token:.3f}/token)",
            "fr": f"🪙 {pack['credits']} tokens - ${pack['price_cents']/100:.2f} (${price_per_token:.3f}/token)"
        }
        
        button_text = pack_texts.get(language, pack_texts["en"])
        
        # Add savings indicator for better packs
        if pack["credits"] >= 200:  # Show savings for larger packs
            savings_texts = {
                "en": f" 💰 SAVE {calculate_savings_percentage(pack)}%",
                "es": f" 💰 AHORRA {calculate_savings_percentage(pack)}%",
                "fr": f" 💰 ÉCONOMIE {calculate_savings_percentage(pack)}%"
            }
            savings = calculate_savings_percentage(pack)
            if savings > 0:
                button_text += savings_texts.get(language, savings_texts["en"])
        
        keyboard.append([
            InlineKeyboardButton(
                text=button_text,
                callback_data=f"buy_{pack['id']}"
            )
        ])
    
    # Add cancel button
    cancel_texts = {
        "en": "❌ Cancel",
        "es": "❌ Cancelar", 
        "fr": "❌ Annuler"
    }
    
    keyboard.append([
        InlineKeyboardButton(
            text=cancel_texts.get(language, cancel_texts["en"]),
            callback_data="cancel_purchase"
        )
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def calculate_savings_percentage(pack: Dict, base_price_per_token: float = 0.01) -> int:
    """Calculate savings percentage compared to base price."""
    current_price_per_token = pack["price_cents"] / pack["credits"] / 100
    if current_price_per_token >= base_price_per_token:
        return 0
    
    savings = (base_price_per_token - current_price_per_token) / base_price_per_token * 100
    return int(savings)

def get_payment_success_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    """Get keyboard for successful payment."""
    buttons = {
        "en": [
            [InlineKeyboardButton(text="💰 Check New Balance", callback_data="balance")],
            [InlineKeyboardButton(text="💬 Start Chatting", callback_data="start_chat")]
        ],
        "es": [
            [InlineKeyboardButton(text="💰 Ver Nuevo Saldo", callback_data="balance")],
            [InlineKeyboardButton(text="💬 Empezar a Chatear", callback_data="start_chat")]
        ],
        "fr": [
            [InlineKeyboardButton(text="💰 Voir le Nouveau Solde", callback_data="balance")],
            [InlineKeyboardButton(text="💬 Commencer à Discuter", callback_data="start_chat")]
        ]
    }
    
    return InlineKeyboardMarkup(
        inline_keyboard=buttons.get(language, buttons["en"])
    )

def get_support_keyboard(language: str = "en") -> InlineKeyboardMarkup:
    """Get support/help keyboard."""
    buttons = {
        "en": [
            [InlineKeyboardButton(text="📖 Help", callback_data="help")],
            [InlineKeyboardButton(text="💰 Balance", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Buy Tokens", callback_data="buy")]
        ],
        "es": [
            [InlineKeyboardButton(text="📖 Ayuda", callback_data="help")],
            [InlineKeyboardButton(text="💰 Saldo", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Comprar Tokens", callback_data="buy")]
        ],
        "fr": [
            [InlineKeyboardButton(text="📖 Aide", callback_data="help")],
            [InlineKeyboardButton(text="💰 Solde", callback_data="balance")],
            [InlineKeyboardButton(text="🛍️ Acheter des Tokens", callback_data="buy")]
        ]
    }
    
    return InlineKeyboardMarkup(
        inline_keyboard=buttons.get(language, buttons["en"])
    )
