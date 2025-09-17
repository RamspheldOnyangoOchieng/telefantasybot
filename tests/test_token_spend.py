import pytest
from api.app.services.tokens import (
    check_user_balance,
    get_user_credit_balance,
    is_low_balance,
    calculate_message_cost,
    format_balance_message
)
from api.app.crud import create_user, update_user_credits
from api.app.schemas import UserCreate

class TestTokenService:
    """Test token management service."""
    
    async def test_check_user_balance(self, db_session):
        """Test checking user balance."""
        # Create user with default credits
        user_data = UserCreate(
            telegram_id="123456789",
            first_name="Test",
            username="testuser"
        )
        user = await create_user(db_session, user_data)
        
        # Check balance (should have default 10 credits)
        has_balance = await check_user_balance(db_session, user.id, 5)
        assert has_balance == True
        
        has_balance = await check_user_balance(db_session, user.id, 15)
        assert has_balance == False
    
    async def test_get_user_credit_balance(self, db_session):
        """Test getting user credit balance."""
        # Create user
        user_data = UserCreate(
            telegram_id="123456789",
            first_name="Test"
        )
        user = await create_user(db_session, user_data)
        
        balance = await get_user_credit_balance(db_session, user.id)
        assert balance == 10  # Default free credits
        
        # Update balance
        await update_user_credits(db_session, user.id, 5)
        balance = await get_user_credit_balance(db_session, user.id)
        assert balance == 15
    
    async def test_is_low_balance(self, db_session):
        """Test low balance detection."""
        # Create user
        user_data = UserCreate(
            telegram_id="123456789",
            first_name="Test"
        )
        user = await create_user(db_session, user_data)
        
        # Should not be low balance initially (10 credits)
        low = await is_low_balance(db_session, user.id)
        assert low == False
        
        # Reduce credits to trigger low balance
        await update_user_credits(db_session, user.id, -7)  # Now has 3 credits
        low = await is_low_balance(db_session, user.id)
        assert low == True
        
        # Test custom threshold
        low = await is_low_balance(db_session, user.id, threshold=2)
        assert low == False  # 3 > 2
    
    def test_calculate_message_cost(self):
        """Test message cost calculation."""
        # Basic test
        cost = calculate_message_cost(100, "default")
        assert cost == 1  # Default is 1 credit per message
        
        # Test with different parameters (currently flat rate)
        cost = calculate_message_cost(1000, "premium")
        assert cost == 1  # Still 1 credit (can be extended later)
    
    def test_format_balance_message(self):
        """Test balance message formatting."""
        # Good balance
        msg = format_balance_message(10, "en")
        assert "Your balance" in msg
        assert "10 tokens" in msg
        
        # Low balance
        msg = format_balance_message(3, "en")
        assert "Low balance" in msg
        assert "3 tokens" in msg
        
        # No tokens
        msg = format_balance_message(0, "en")
        assert "No tokens left" in msg
        
        # Test different languages
        msg = format_balance_message(5, "es")
        assert "tokens" in msg
        
        msg = format_balance_message(5, "fr")
        assert "tokens" in msg
    
    async def test_nonexistent_user(self, db_session):
        """Test operations with non-existent user."""
        balance = await get_user_credit_balance(db_session, 99999)
        assert balance == 0
        
        has_balance = await check_user_balance(db_session, 99999, 1)
        assert has_balance == False
