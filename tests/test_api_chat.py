import pytest
import json
from unittest.mock import patch, AsyncMock

class TestChatAPI:
    """Test chat API endpoints."""
    
    async def test_chat_without_user(self, client, auth_headers):
        """Test chat with non-existent user."""
        chat_request = {
            "message": "Hello",
            "telegram_id": "999999999"
        }
        
        response = await client.post("/api/v1/chat", json=chat_request, headers=auth_headers)
        assert response.status_code == 404
        assert "User not found" in response.json()["detail"]
    
    async def test_chat_without_auth(self, client, sample_user_data):
        """Test chat without proper authentication."""
        # First create user
        await client.post("/api/v1/users", json=sample_user_data, headers={"Authorization": "Bearer test_webhook_secret"})
        
        chat_request = {
            "message": "Hello",
            "telegram_id": sample_user_data["telegram_id"]
        }
        
        response = await client.post("/api/v1/chat", json=chat_request)
        assert response.status_code == 401
    
    @patch('api.app.ai_client.get_ai_response')
    async def test_successful_chat(self, mock_ai_response, client, auth_headers, sample_user_data):
        """Test successful chat interaction."""
        # Mock AI response
        mock_ai_response.return_value = {
            "response": "Hello! How can I help you today?",
            "model": "gpt-3.5-turbo",
            "tokens_used": 1,
            "language": "en"
        }
        
        # Create user
        user_response = await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        assert user_response.status_code == 200
        
        # Send chat message
        chat_request = {
            "message": "Hello",
            "telegram_id": sample_user_data["telegram_id"],
            "language": "en"
        }
        
        response = await client.post("/api/v1/chat", json=chat_request, headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["response"] == "Hello! How can I help you today?"
        assert data["tokens_used"] == 1
        assert data["remaining_credits"] == 9  # Started with 10, used 1
    
    async def test_chat_insufficient_credits(self, client, auth_headers, sample_user_data):
        """Test chat with insufficient credits."""
        # Create user
        await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        
        # Drain user's credits by making multiple requests
        chat_request = {
            "message": "Hello",
            "telegram_id": sample_user_data["telegram_id"]
        }
        
        with patch('api.app.ai_client.get_ai_response') as mock_ai:
            mock_ai.return_value = {
                "response": "Test response",
                "model": "test",
                "tokens_used": 1,
                "language": "en"
            }
            
            # Use up all 10 free credits
            for _ in range(10):
                response = await client.post("/api/v1/chat", json=chat_request, headers=auth_headers)
                assert response.status_code == 200
            
            # 11th request should fail
            response = await client.post("/api/v1/chat", json=chat_request, headers=auth_headers)
            assert response.status_code == 402
            assert "Insufficient credits" in response.json()["detail"]
    
    @patch('api.app.ai_client.get_ai_response')
    async def test_chat_history(self, mock_ai_response, client, auth_headers, sample_user_data):
        """Test chat history retrieval."""
        mock_ai_response.return_value = {
            "response": "Test response",
            "model": "test", 
            "tokens_used": 1,
            "language": "en"
        }
        
        # Create user
        await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        
        # Send a few messages
        messages = ["Hello", "How are you?", "Tell me a joke"]
        for msg in messages:
            chat_request = {
                "message": msg,
                "telegram_id": sample_user_data["telegram_id"]
            }
            await client.post("/api/v1/chat", json=chat_request, headers=auth_headers)
        
        # Get chat history
        response = await client.get(
            f"/api/v1/chat/history/{sample_user_data['telegram_id']}",
            headers=auth_headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert len(data["data"]) == 3
        
        # Check messages are in reverse chronological order
        history_messages = [item["user_message"] for item in data["data"]]
        assert history_messages == list(reversed(messages))
