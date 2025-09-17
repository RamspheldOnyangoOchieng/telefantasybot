import pytest
from unittest.mock import AsyncMock, patch
from aiogram import Bot
from aiogram.types import Message, User, Chat

# Mock bot for testing
@pytest.fixture
def mock_bot():
    return AsyncMock(spec=Bot)

# Mock user
@pytest.fixture
def mock_user():
    return User(
        id=123456789,
        is_bot=False,
        first_name="Test",
        last_name="User",
        username="testuser",
        language_code="en"
    )

# Mock chat
@pytest.fixture
def mock_chat():
    return Chat(
        id=123456789,
        type="private"
    )

# Mock message
@pytest.fixture
def mock_message(mock_user, mock_chat):
    return Message(
        message_id=1,
        date=1234567890,
        chat=mock_chat,
        from_user=mock_user,
        text="Hello"
    )

class TestBotCommands:
    """Test Telegram bot command handlers."""
    
    @patch('bot.handlers.start.APIClient')
    async def test_start_command_new_user(self, mock_api_client, mock_bot, mock_message):
        """Test /start command for new user."""
        from bot.handlers.start import start_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.create_user.return_value = {"credits": 10}
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await start_handler(mock_message)
        
        # Verify API was called to create user
        mock_client_instance.create_user.assert_called_once()
        user_data = mock_client_instance.create_user.call_args[0][0]
        assert user_data["telegram_id"] == "123456789"
        assert user_data["first_name"] == "Test"
        
        # Verify welcome message was sent
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Welcome to TelefantasyBot" in call_args
    
    @patch('bot.handlers.verify.APIClient')
    async def test_verify_command(self, mock_api_client, mock_message):
        """Test /verify_18 command."""
        from bot.handlers.verify import verify_age_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await verify_age_handler(mock_message)
        
        # Verify API was called to update user
        mock_client_instance.update_user.assert_called_once_with(
            "123456789", 
            {"age_verified": True}
        )
        
        # Verify success message
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Age Verified Successfully" in call_args
    
    @patch('bot.handlers.balance.APIClient')
    async def test_balance_command(self, mock_api_client, mock_message):
        """Test /balance command."""
        from bot.handlers.balance import balance_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.get_balance.return_value = {
            "credits": 25,
            "total_purchased": 50,
            "total_spent": 25
        }
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await balance_handler(mock_message)
        
        # Verify API was called
        mock_client_instance.get_balance.assert_called_once_with("123456789")
        
        # Verify balance message
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "25 tokens" in call_args
        assert "Purchased: 50" in call_args
    
    @patch('bot.handlers.buy.APIClient')
    async def test_buy_command(self, mock_api_client, mock_message):
        """Test /buy command."""
        from bot.handlers.buy import buy_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.get_token_packs.return_value = [
            {
                "id": 1,
                "name": "Starter Pack",
                "credits": 50,
                "price_cents": 500
            }
        ]
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await buy_handler(mock_message)
        
        # Verify API was called
        mock_client_instance.get_token_packs.assert_called_once()
        
        # Verify token packs message
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args
        assert "Purchase Tokens" in call_args[0][0]
        # Should have keyboard markup
        assert "reply_markup" in call_args[1]
    
    @patch('bot.handlers.chat.APIClient')
    async def test_chat_message_success(self, mock_api_client, mock_message):
        """Test successful chat message."""
        from bot.handlers.chat import chat_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.get_user.return_value = {
            "age_verified": True,
            "credits": 10
        }
        mock_client_instance.send_chat_message.return_value = {
            "success": True,
            "data": {
                "response": "Hello! How can I help you?",
                "remaining_credits": 9
            }
        }
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer and bot
        mock_message.answer = AsyncMock()
        mock_message.bot = AsyncMock()
        mock_message.bot.send_chat_action = AsyncMock()
        
        # Execute handler
        await chat_handler(mock_message)
        
        # Verify typing indicator
        mock_message.bot.send_chat_action.assert_called_once_with(
            123456789, "typing"
        )
        
        # Verify API calls
        mock_client_instance.get_user.assert_called_once_with("123456789")
        mock_client_instance.send_chat_message.assert_called_once()
        
        # Verify AI response was sent
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Hello! How can I help you?" in call_args
    
    @patch('bot.handlers.chat.APIClient')
    async def test_chat_message_unverified_user(self, mock_api_client, mock_message):
        """Test chat message from unverified user."""
        from bot.handlers.chat import chat_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.get_user.return_value = {
            "age_verified": False,
            "credits": 10
        }
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await chat_handler(mock_message)
        
        # Verify verification required message
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Age verification required" in call_args
        assert "/verify_18" in call_args
    
    @patch('bot.handlers.chat.APIClient')
    async def test_chat_message_no_credits(self, mock_api_client, mock_message):
        """Test chat message with no credits."""
        from bot.handlers.chat import chat_handler
        
        # Mock API client
        mock_client_instance = AsyncMock()
        mock_client_instance.get_user.return_value = {
            "age_verified": True,
            "credits": 0
        }
        mock_api_client.return_value = mock_client_instance
        
        # Mock message answer
        mock_message.answer = AsyncMock()
        
        # Execute handler
        await chat_handler(mock_message)
        
        # Verify no credits message
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "No tokens left" in call_args
        assert "/buy" in call_args

class TestBotMiddleware:
    """Test bot middleware functionality."""
    
    async def test_throttling_middleware(self):
        """Test message throttling."""
        from bot.middlewares.throttling import ThrottlingMiddleware
        
        middleware = ThrottlingMiddleware(rate_limit=1.0)  # 1 second throttle
        
        # Mock handler and message
        mock_handler = AsyncMock()
        mock_message1 = AsyncMock()
        mock_message1.from_user.id = 123
        mock_message1.answer = AsyncMock()
        
        mock_message2 = AsyncMock()
        mock_message2.from_user.id = 123
        mock_message2.from_user.language_code = "en"
        mock_message2.answer = AsyncMock()
        
        # First message should pass through
        await middleware(mock_handler, mock_message1, {})
        mock_handler.assert_called_once()
        
        # Reset mock
        mock_handler.reset_mock()
        
        # Second message immediately after should be throttled
        await middleware(mock_handler, mock_message2, {})
        mock_handler.assert_not_called()  # Handler should not be called
        mock_message2.answer.assert_called_once()  # Throttle message should be sent
