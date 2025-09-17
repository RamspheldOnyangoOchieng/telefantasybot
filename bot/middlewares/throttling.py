from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject
import time
import logging

logger = logging.getLogger(__name__)

class ThrottlingMiddleware(BaseMiddleware):
    """Middleware to prevent spam by throttling user requests."""
    
    def __init__(self, rate_limit: float = 2.0):
        """
        Initialize throttling middleware.
        
        Args:
            rate_limit: Minimum seconds between messages per user
        """
        self.rate_limit = rate_limit
        self.user_timestamps: Dict[int, float] = {}
    
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        """Process the middleware."""
        
        if isinstance(event, Message):
            user_id = event.from_user.id
            current_time = time.time()
            
            # Check if user has sent a message recently
            if user_id in self.user_timestamps:
                time_diff = current_time - self.user_timestamps[user_id]
                
                if time_diff < self.rate_limit:
                    # User is sending messages too quickly
                    remaining_time = self.rate_limit - time_diff
                    
                    # Get language for throttle message
                    language = event.from_user.language_code or "en"
                    throttle_messages = {
                        "en": f"⚠️ Please wait {remaining_time:.1f} seconds before sending another message.",
                        "es": f"⚠️ Por favor espera {remaining_time:.1f} segundos antes de enviar otro mensaje.",
                        "fr": f"⚠️ Veuillez attendre {remaining_time:.1f} secondes avant d'envoyer un autre message.",
                        "de": f"⚠️ Bitte warte {remaining_time:.1f} Sekunden, bevor du eine weitere Nachricht sendest.",
                        "it": f"⚠️ Attendere {remaining_time:.1f} secondi prima di inviare un altro messaggio.",
                        "pt": f"⚠️ Aguarde {remaining_time:.1f} segundos antes de enviar outra mensagem.",
                        "ru": f"⚠️ Пожалуйста, подождите {remaining_time:.1f} секунд перед отправкой следующего сообщения."
                    }
                    
                    throttle_message = throttle_messages.get(language, throttle_messages["en"])
                    
                    await event.answer(throttle_message)
                    
                    logger.warning(f"User {user_id} throttled, {remaining_time:.1f}s remaining")
                    return  # Don't process the message
            
            # Update user's last message time
            self.user_timestamps[user_id] = current_time
            
            # Clean up old timestamps (older than 1 hour)
            cutoff_time = current_time - 3600
            self.user_timestamps = {
                uid: timestamp for uid, timestamp in self.user_timestamps.items() 
                if timestamp > cutoff_time
            }
        
        # Process the message normally
        return await handler(event, data)
