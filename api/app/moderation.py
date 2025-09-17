import re
from typing import Optional, List
from ..core.utils import get_logger

logger = get_logger("moderation")

class ContentModerator:
    """Content moderation for user inputs and AI responses."""
    
    def __init__(self):
        # Basic inappropriate content patterns (extend as needed)
        self.blocked_patterns = [
            r'\b(spam|scam|fraud)\b',
            r'(fake|phishing)',
            r'(malware|virus)',
            r'(illegal|drugs)',
        ]
        
        # Compile patterns for performance
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.blocked_patterns]
    
    def is_content_appropriate(self, text: str) -> bool:
        """
        Check if content is appropriate.
        
        Args:
            text: Text to check
            
        Returns:
            True if content is appropriate, False otherwise
        """
        if not text or not text.strip():
            return False
        
        # Check length (prevent very long messages)
        if len(text) > 2000:
            logger.warning("Message too long", length=len(text))
            return False
        
        # Check for blocked patterns
        for pattern in self.compiled_patterns:
            if pattern.search(text):
                logger.warning("Blocked content detected", pattern=pattern.pattern)
                return False
        
        return True
    
    def filter_response(self, response: str) -> str:
        """
        Filter AI response to ensure appropriateness.
        
        Args:
            response: AI generated response
            
        Returns:
            Filtered response
        """
        if not self.is_content_appropriate(response):
            return "I apologize, but I can't provide that type of response. Let's talk about something else!"
        
        return response
    
    def get_safety_message(self, language: str = "en") -> str:
        """Get safety message in different languages."""
        messages = {
            "en": "I'm designed to be helpful and respectful. Let's keep our conversation positive!",
            "es": "Estoy diseñado para ser útil y respetuoso. ¡Mantengamos nuestra conversación positiva!",
            "fr": "Je suis conçu pour être utile et respectueux. Gardons notre conversation positive!",
            "de": "Ich bin darauf ausgelegt, hilfreich und respektvoll zu sein. Lassen Sie uns unser Gespräch positiv halten!",
            "it": "Sono progettato per essere utile e rispettoso. Manteniamo la nostra conversazione positiva!",
            "pt": "Sou projetado para ser útil e respeitoso. Vamos manter nossa conversa positiva!",
            "ru": "Я создан, чтобы быть полезным и уважительным. Давайте поддерживать позитивный разговор!",
            "ja": "私は親切で礼儀正しくあるように設計されています。会話をポジティブに保ちましょう！",
            "ko": "저는 도움이 되고 정중하도록 설계되었습니다. 대화를 긍정적으로 유지합시다!",
            "zh": "我被设计为有用和尊重的。让我们保持积极的对话！"
        }
        
        return messages.get(language, messages["en"])

# Global moderator instance
moderator = ContentModerator()

def moderate_input(text: str) -> bool:
    """Check if user input is appropriate."""
    return moderator.is_content_appropriate(text)

def moderate_output(text: str) -> str:
    """Filter AI output for appropriateness."""
    return moderator.filter_response(text)

def get_safety_message(language: str = "en") -> str:
    """Get safety message in specified language."""
    return moderator.get_safety_message(language)
