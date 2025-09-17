import pytest
import json
from unittest.mock import patch, MagicMock
from api.app.schemas import UserCreate, PurchaseCreate

class TestPaymentFlow:
    """Test payment and Stripe integration."""
    
    async def test_get_token_packs(self, client, auth_headers):
        """Test getting available token packs."""
        response = await client.get("/api/v1/token-packs", headers=auth_headers)
        assert response.status_code == 200
        # Should return empty list initially (packs need to be seeded)
        assert isinstance(response.json(), list)
    
    @patch('api.app.services.stripe_service.stripe.checkout.Session.create')
    async def test_create_checkout_session(self, mock_stripe_create, client, auth_headers, sample_user_data):
        """Test creating Stripe checkout session."""
        # Mock Stripe response
        mock_stripe_create.return_value = MagicMock(
            id="cs_test_123",
            url="https://checkout.stripe.com/pay/cs_test_123",
            payment_intent="pi_test_123"
        )
        
        # Create user first
        await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        
        # Create a token pack in the database first
        from api.app.models import TokenPack
        from api.app.core.db import async_session
        
        async with async_session() as db:
            token_pack = TokenPack(
                id=1,
                name="Test Pack",
                credits=50,
                price_cents=500,
                stripe_price_id="price_test_123",
                stripe_product_id="prod_test_123"
            )
            db.add(token_pack)
            await db.commit()
        
        # Create checkout request
        checkout_request = {
            "token_pack_id": 1,
            "telegram_id": sample_user_data["telegram_id"],
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel"
        }
        
        response = await client.post("/api/v1/checkout", json=checkout_request, headers=auth_headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "checkout_url" in data
        assert "session_id" in data
        assert data["session_id"] == "cs_test_123"
    
    async def test_checkout_nonexistent_user(self, client, auth_headers):
        """Test checkout with non-existent user."""
        checkout_request = {
            "token_pack_id": 1,
            "telegram_id": "999999999",
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel"
        }
        
        response = await client.post("/api/v1/checkout", json=checkout_request, headers=auth_headers)
        assert response.status_code == 404
        assert "User not found" in response.json()["detail"]
    
    async def test_checkout_nonexistent_pack(self, client, auth_headers, sample_user_data):
        """Test checkout with non-existent token pack."""
        # Create user
        await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        
        checkout_request = {
            "token_pack_id": 999,
            "telegram_id": sample_user_data["telegram_id"],
            "success_url": "https://example.com/success",
            "cancel_url": "https://example.com/cancel"
        }
        
        response = await client.post("/api/v1/checkout", json=checkout_request, headers=auth_headers)
        assert response.status_code == 404
        assert "Token pack not found" in response.json()["detail"]
    
    @patch('stripe.Webhook.construct_event')
    async def test_stripe_webhook_success(self, mock_construct_event, client, sample_user_data):
        """Test successful Stripe webhook processing."""
        # Create user and purchase first
        from api.app.core.db import async_session
        from api.app.models import User, Purchase
        
        async with async_session() as db:
            user = User(
                telegram_id=sample_user_data["telegram_id"],
                first_name=sample_user_data["first_name"],
                credits=10
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            
            purchase = Purchase(
                user_id=user.id,
                stripe_payment_intent_id="pi_test_123",
                credits_purchased=50,
                amount_cents=500,
                status="pending"
            )
            db.add(purchase)
            await db.commit()
        
        # Mock webhook event
        mock_construct_event.return_value = {
            'type': 'payment_intent.succeeded',
            'data': {
                'object': {
                    'id': 'pi_test_123',
                    'status': 'succeeded'
                }
            }
        }
        
        # Send webhook
        response = await client.post(
            "/webhooks/stripe",
            content=b'{"test": "data"}',
            headers={'stripe-signature': 'test_signature'}
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "success"
        
        # Verify user credits were added
        async with async_session() as db:
            from sqlalchemy import select
            result = await db.execute(select(User).where(User.telegram_id == sample_user_data["telegram_id"]))
            updated_user = result.scalar_one()
            assert updated_user.credits == 60  # 10 + 50
            
            # Verify purchase status
            result = await db.execute(select(Purchase).where(Purchase.stripe_payment_intent_id == "pi_test_123"))
            updated_purchase = result.scalar_one()
            assert updated_purchase.status == "completed"
    
    @patch('stripe.Webhook.construct_event')
    async def test_stripe_webhook_invalid_signature(self, mock_construct_event, client):
        """Test Stripe webhook with invalid signature."""
        from stripe import SignatureVerificationError
        
        mock_construct_event.side_effect = SignatureVerificationError("Invalid signature", "sig_header")
        
        response = await client.post(
            "/webhooks/stripe",
            content=b'{"test": "data"}',
            headers={'stripe-signature': 'invalid_signature'}
        )
        
        assert response.status_code == 400
        assert "Invalid signature" in response.json()["detail"]
    
    async def test_purchase_history(self, client, auth_headers, sample_user_data):
        """Test getting user purchase history."""
        # Create user first
        await client.post("/api/v1/users", json=sample_user_data, headers=auth_headers)
        
        # Create some purchase records
        from api.app.core.db import async_session
        from api.app.models import User, Purchase
        from datetime import datetime
        
        async with async_session() as db:
            from sqlalchemy import select
            result = await db.execute(select(User).where(User.telegram_id == sample_user_data["telegram_id"]))
            user = result.scalar_one()
            
            purchases = [
                Purchase(
                    user_id=user.id,
                    stripe_payment_intent_id=f"pi_test_{i}",
                    credits_purchased=50,
                    amount_cents=500,
                    status="completed",
                    product_name=f"Test Pack {i}",
                    completed_at=datetime.utcnow()
                )
                for i in range(3)
            ]
            
            for purchase in purchases:
                db.add(purchase)
            await db.commit()
        
        # Get purchase history
        response = await client.get(
            f"/api/v1/purchases/{sample_user_data['telegram_id']}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert len(data["data"]) == 3
        
        # Check purchase data
        purchase_data = data["data"][0]
        assert purchase_data["credits_purchased"] == 50
        assert purchase_data["amount_cents"] == 500
        assert purchase_data["status"] == "completed"
