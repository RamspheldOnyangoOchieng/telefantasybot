import redis.asyncio as redis
import json
import time
from typing import Dict, List, Optional
from ..core.config import settings
from ..core.utils import get_logger

logger = get_logger("redis_context")

class ChatContext:
    """Manages chat context and conversation history using Redis."""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.context_ttl = 3600  # 1 hour TTL for conversation context
        self.max_messages = 10   # Keep last 10 messages for context
    
    async def get_conversation_history(self, user_id: str) -> List[Dict]:
        """Get conversation history for a user."""
        try:
            key = f"chat_history:{user_id}"
            history_json = await self.redis_client.get(key)
            
            if history_json:
                return json.loads(history_json)
            return []
        
        except Exception as e:
            logger.error("Failed to get conversation history", error=str(e), user_id=user_id[:6] + "***")
            return []
    
    async def add_message_to_history(self, user_id: str, user_message: str, ai_response: str):
        """Add a message exchange to conversation history."""
        try:
            key = f"chat_history:{user_id}"
            
            # Get existing history
            history = await self.get_conversation_history(user_id)
            
            # Add new message
            message_entry = {
                "user": user_message,
                "assistant": ai_response,
                "timestamp": int(time.time())
            }
            
            history.append(message_entry)
            
            # Keep only last N messages
            if len(history) > self.max_messages:
                history = history[-self.max_messages:]
            
            # Save back to Redis
            await self.redis_client.setex(
                key, 
                self.context_ttl, 
                json.dumps(history)
            )
            
            logger.info("Message added to history", user_id=user_id[:6] + "***", history_length=len(history))
            
        except Exception as e:
            logger.error("Failed to add message to history", error=str(e), user_id=user_id[:6] + "***")
    
    async def get_context_for_ai(self, user_id: str, current_message: str) -> List[Dict]:
        """Get formatted conversation context for AI."""
        try:
            history = await self.get_conversation_history(user_id)
            
            # Format for AI (OpenAI format)
            context_messages = []
            
            # Add recent conversation history
            for entry in history[-5:]:  # Last 5 exchanges for context
                context_messages.append({"role": "user", "content": entry["user"]})
                context_messages.append({"role": "assistant", "content": entry["assistant"]})
            
            # Add current message
            context_messages.append({"role": "user", "content": current_message})
            
            return context_messages
            
        except Exception as e:
            logger.error("Failed to get AI context", error=str(e), user_id=user_id[:6] + "***")
            return [{"role": "user", "content": current_message}]
    
    async def clear_user_history(self, user_id: str):
        """Clear conversation history for a user."""
        try:
            key = f"chat_history:{user_id}"
            await self.redis_client.delete(key)
            logger.info("User history cleared", user_id=user_id[:6] + "***")
        
        except Exception as e:
            logger.error("Failed to clear user history", error=str(e), user_id=user_id[:6] + "***")
    
    async def get_user_session_info(self, user_id: str) -> Dict:
        """Get user session information (messages today, etc.)."""
        try:
            key = f"session:{user_id}"
            session_info = await self.redis_client.get(key)
            
            if session_info:
                return json.loads(session_info)
            
            # Create new session
            from datetime import datetime
            
            session_data = {
                "messages_today": 0,
                "session_start": int(time.time()),
                "last_activity": int(time.time()),
                "date": datetime.utcnow().strftime("%Y-%m-%d")
            }
            
            await self.redis_client.setex(key, 86400, json.dumps(session_data))  # 24 hour TTL
            return session_data
        
        except Exception as e:
            logger.error("Failed to get session info", error=str(e), user_id=user_id[:6] + "***")
            return {"messages_today": 0, "session_start": int(time.time())}
    
    async def update_user_session(self, user_id: str):
        """Update user session activity."""
        try:
            session_info = await self.get_user_session_info(user_id)
            
            from datetime import datetime
            
            current_date = datetime.utcnow().strftime("%Y-%m-%d")
            
            # Reset counter if new day
            if session_info.get("date") != current_date:
                session_info = {
                    "messages_today": 1,
                    "session_start": int(time.time()),
                    "last_activity": int(time.time()),
                    "date": current_date
                }
            else:
                session_info["messages_today"] += 1
                session_info["last_activity"] = int(time.time())
            
            key = f"session:{user_id}"
            await self.redis_client.setex(key, 86400, json.dumps(session_info))
            
        except Exception as e:
            logger.error("Failed to update session", error=str(e), user_id=user_id[:6] + "***")

# Global instance
chat_context = ChatContext()

# Convenience functions
async def get_conversation_context(user_id: str, message: str) -> List[Dict]:
    """Get conversation context for AI."""
    return await chat_context.get_context_for_ai(user_id, message)

async def save_conversation(user_id: str, user_message: str, ai_response: str):
    """Save conversation exchange."""
    await chat_context.add_message_to_history(user_id, user_message, ai_response)
    await chat_context.update_user_session(user_id)

async def clear_conversation_history(user_id: str):
    """Clear user's conversation history."""
    await chat_context.clear_user_history(user_id)

async def get_session_stats(user_id: str) -> Dict:
    """Get user session statistics."""
    return await chat_context.get_user_session_info(user_id)
