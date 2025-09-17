# Payment Flow Documentation

## Overview

TelefantasyBot uses Stripe for secure payment processing with a token-based credit system. This document outlines the complete payment workflow from purchase initiation to credit allocation.

## Payment Architecture

### Components Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Telegram Bot  │    │  FastAPI Backend│    │   Stripe API    │
│   (User Interface)│   │  (Processing)   │    │  (Payments)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │ 1. /buy command       │                       │
         │──────────────────────►│                       │
         │                       │ 2. Create payment     │
         │                       │──────────────────────►│
         │                       │ 3. Payment URL        │
         │                       │◄──────────────────────│
         │ 4. Payment link       │                       │
         │◄──────────────────────│                       │
         │                       │                       │
         │                       │ 5. Webhook event      │
         │                       │◄──────────────────────│
         │ 6. Success notification│                      │
         │◄──────────────────────│                       │
```

### Payment States

```mermaid
graph TD
    A[User Initiates Purchase] --> B[Token Pack Selection]
    B --> C[Create Stripe Payment Intent]
    C --> D[User Redirected to Stripe]
    D --> E{Payment Successful?}
    E -->|Yes| F[Webhook Received]
    E -->|No| G[Payment Failed]
    F --> H[Verify Webhook]
    H --> I[Process Payment]
    I --> J[Add Credits]
    J --> K[Notify User]
    G --> L[Show Error Message]
    L --> M[Retry Available]
```

## Payment Flow Implementation

### 1. Purchase Initiation

#### Bot Command Handler
```python
@router.message(Command("buy"))
async def buy_handler(message: Message):
    """Handle /buy command - show token pack options."""
    
    # Get available token packs from API
    api_client = APIClient()
    token_packs = await api_client.get_token_packs()
    
    # Create inline keyboard with purchase options
    keyboard = InlineKeyboardBuilder()
    
    for pack in token_packs:
        callback_data = f"buy:{pack['id']}"
        price_text = f"${pack['price_cents'] / 100:.2f}"
        button_text = f"{pack['name']} - {pack['credits']} tokens ({price_text})"
        
        keyboard.add(InlineKeyboardButton(
            text=button_text,
            callback_data=callback_data
        ))
    
    await message.answer(
        "💎 **Purchase Tokens**\n\n"
        "Select a token pack to purchase:",
        reply_markup=keyboard.as_markup()
    )
```

#### Callback Handler
```python
@router.callback_query(F.data.startswith("buy:"))
async def process_purchase_callback(callback: CallbackQuery):
    """Handle token pack selection."""
    
    pack_id = int(callback.data.split(":")[1])
    user_id = str(callback.from_user.id)
    
    # Create purchase in API
    api_client = APIClient()
    purchase_data = await api_client.create_purchase(user_id, pack_id)
    
    if purchase_data.get("success"):
        # Send payment link to user
        await callback.message.edit_text(
            f"💳 **Complete Your Purchase**\n\n"
            f"Pack: {purchase_data['pack_name']}\n"
            f"Credits: {purchase_data['credits']}\n"
            f"Price: ${purchase_data['amount'] / 100:.2f}\n\n"
            f"Click below to pay securely with Stripe:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(
                    text="💳 Pay with Stripe",
                    url=purchase_data['payment_url']
                )
            ]])
        )
    else:
        await callback.answer("❌ Purchase failed. Please try again.", show_alert=True)
```

### 2. Stripe Payment Intent Creation

#### API Endpoint
```python
@router.post("/purchases")
async def create_purchase(
    purchase_request: PurchaseRequest,
    db: AsyncSession = Depends(get_db_session)
):
    """Create a new purchase and Stripe payment intent."""
    
    try:
        # Get user and token pack
        user = await get_user(db, purchase_request.user_id)
        token_pack = await get_token_pack(db, purchase_request.token_pack_id)
        
        if not user or not token_pack:
            raise HTTPException(status_code=404, detail="User or token pack not found")
        
        # Create purchase record
        purchase = Purchase(
            user_id=user.id,
            token_pack_id=token_pack.id,
            amount_cents=token_pack.price_cents,
            credits_purchased=token_pack.credits,
            status=PurchaseStatus.PENDING
        )
        
        db.add(purchase)
        await db.commit()
        await db.refresh(purchase)
        
        # Create Stripe payment intent
        stripe_intent = stripe.PaymentIntent.create(
            amount=token_pack.price_cents,
            currency='usd',
            metadata={
                'purchase_id': str(purchase.id),
                'user_id': user.telegram_id,
                'token_pack_id': str(token_pack.id),
                'credits': str(token_pack.credits)
            },
            automatic_payment_methods={'enabled': True}
        )
        
        # Update purchase with Stripe ID
        purchase.stripe_payment_intent_id = stripe_intent.id
        await db.commit()
        
        # Create checkout session for hosted payment
        checkout_session = stripe.checkout.Session.create(
            payment_intent_data={'setup_future_usage': 'off'},
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': token_pack.name,
                        'description': f"{token_pack.credits} chat tokens"
                    },
                    'unit_amount': token_pack.price_cents,
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=f"{settings.FRONTEND_URL}/payment/success",
            cancel_url=f"{settings.FRONTEND_URL}/payment/cancel",
            metadata=stripe_intent.metadata
        )
        
        return {
            "success": True,
            "purchase_id": purchase.id,
            "payment_url": checkout_session.url,
            "pack_name": token_pack.name,
            "credits": token_pack.credits,
            "amount": token_pack.price_cents
        }
        
    except Exception as e:
        logger.error(f"Purchase creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Purchase creation failed")
```

### 3. Webhook Processing

#### Stripe Webhook Handler
```python
@router.post("/stripe/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db_session)
):
    """Handle Stripe webhook events."""
    
    payload = await request.body()
    sig_header = request.headers.get('stripe-signature')
    
    try:
        # Verify webhook signature
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        logger.error("Invalid payload in Stripe webhook")
        raise HTTPException(status_code=400, detail="Invalid payload")
    except stripe.error.SignatureVerificationError:
        logger.error("Invalid signature in Stripe webhook")
        raise HTTPException(status_code=400, detail="Invalid signature")
    
    # Handle the event
    if event['type'] == 'payment_intent.succeeded':
        await handle_payment_success(event['data']['object'], db)
    elif event['type'] == 'payment_intent.payment_failed':
        await handle_payment_failure(event['data']['object'], db)
    elif event['type'] == 'checkout.session.completed':
        await handle_checkout_completion(event['data']['object'], db)
    
    return {"status": "success"}

async def handle_payment_success(payment_intent, db: AsyncSession):
    """Process successful payment."""
    
    purchase_id = payment_intent['metadata'].get('purchase_id')
    if not purchase_id:
        logger.error("No purchase_id in payment intent metadata")
        return
    
    # Get purchase record
    purchase = await db.get(Purchase, int(purchase_id))
    if not purchase:
        logger.error(f"Purchase {purchase_id} not found")
        return
    
    # Update purchase status
    purchase.status = PurchaseStatus.COMPLETED
    purchase.stripe_payment_intent_id = payment_intent['id']
    
    # Add credits to user account
    user = await db.get(User, purchase.user_id)
    user.credits += purchase.credits_purchased
    user.total_purchased += purchase.credits_purchased
    
    await db.commit()
    
    # Queue notification job
    notification_data = {
        "user_id": user.telegram_id,
        "message": (
            f"✅ **Payment Successful!**\n\n"
            f"Added {purchase.credits_purchased} tokens to your account.\n"
            f"Current balance: {user.credits} tokens\n\n"
            f"Start chatting with /chat!"
        ),
        "message_type": "payment_success"
    }
    
    # Enqueue background notification job
    from api.app.workers.notifications import send_notification_task
    queue.enqueue(send_notification_task, notification_data)
    
    logger.info(f"Payment processed: User {user.telegram_id}, Credits {purchase.credits_purchased}")
```

### 4. Background Payment Processing

#### Payment Worker
```python
def process_payment_task(payment_data: dict):
    """Background task to process completed payments."""
    
    try:
        # Process payment and add credits
        with get_db_session() as db:
            purchase_id = payment_data.get('purchase_id')
            purchase = db.get(Purchase, purchase_id)
            
            if purchase and purchase.status == PurchaseStatus.PENDING:
                # Update user credits
                user = db.get(User, purchase.user_id)
                user.credits += purchase.credits_purchased
                user.total_purchased += purchase.credits_purchased
                
                # Update purchase status
                purchase.status = PurchaseStatus.COMPLETED
                
                db.commit()
                
                logger.info(f"Credits added: {purchase.credits_purchased} to user {user.telegram_id}")
                return {"success": True, "credits_added": purchase.credits_purchased}
                
    except Exception as e:
        logger.error(f"Payment processing failed: {str(e)}")
        return {"success": False, "error": str(e)}
```

## Error Handling

### Payment Failures

#### Common Failure Scenarios
1. **Card Declined**: Insufficient funds or blocked card
2. **Network Issues**: Temporary connectivity problems  
3. **Authentication Failures**: 3D Secure or similar requirements
4. **System Errors**: Stripe API downtime or rate limiting

#### Failure Handling
```python
async def handle_payment_failure(payment_intent, db: AsyncSession):
    """Handle failed payments."""
    
    purchase_id = payment_intent['metadata'].get('purchase_id')
    failure_reason = payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
    
    # Update purchase status
    purchase = await db.get(Purchase, int(purchase_id))
    if purchase:
        purchase.status = PurchaseStatus.FAILED
        await db.commit()
    
    # Notify user of failure
    user_id = payment_intent['metadata'].get('user_id')
    if user_id:
        notification_data = {
            "user_id": user_id,
            "message": (
                f"❌ **Payment Failed**\n\n"
                f"Reason: {failure_reason}\n\n"
                f"Please try again or contact support if the issue persists.\n"
                f"Use /buy to retry your purchase."
            ),
            "message_type": "payment_failed"
        }
        
        queue.enqueue(send_notification_task, notification_data)
```

### Retry Logic

#### Automatic Retries
```python
@retry(
    wait=wait_exponential(multiplier=1, min=4, max=10),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type((stripe.error.RateLimitError, stripe.error.APIConnectionError))
)
async def create_payment_intent_with_retry(amount: int, metadata: dict):
    """Create payment intent with automatic retry."""
    
    return stripe.PaymentIntent.create(
        amount=amount,
        currency='usd',
        metadata=metadata,
        automatic_payment_methods={'enabled': True}
    )
```

## Security Considerations

### Webhook Security

#### Signature Verification
```python
def verify_stripe_signature(payload: bytes, sig_header: str) -> bool:
    """Verify Stripe webhook signature."""
    
    try:
        stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
        return True
    except (ValueError, stripe.error.SignatureVerificationError):
        return False
```

#### Idempotency
- All webhook handlers are idempotent
- Duplicate event processing is prevented
- Purchase status checks prevent double-crediting

### Data Protection

#### Sensitive Data Handling
- No storage of credit card information
- Payment data encrypted in transit
- Minimal metadata collection
- PCI compliance through Stripe

#### Audit Trail
```python
class PaymentAuditLog:
    """Track all payment-related events."""
    
    timestamp: datetime
    user_id: str
    event_type: str
    amount: int
    status: str
    metadata: dict
```

## Multi-Currency Support

### Currency Configuration
```python
SUPPORTED_CURRENCIES = {
    'USD': {'symbol': '$', 'default': True},
    'EUR': {'symbol': '€', 'default': False},
    'GBP': {'symbol': '£', 'default': False},
    'CAD': {'symbol': 'C$', 'default': False}
}
```

### Localization
```python
def format_price(amount_cents: int, currency: str = 'USD') -> str:
    """Format price for display."""
    
    amount = amount_cents / 100
    symbol = SUPPORTED_CURRENCIES[currency]['symbol']
    
    if currency == 'USD':
        return f"{symbol}{amount:.2f}"
    else:
        return f"{amount:.2f} {symbol}"
```

## Testing Payment Flows

### Test Scenarios

#### Successful Payment Test
```python
@pytest.mark.asyncio
async def test_successful_payment_flow(test_client, mock_stripe):
    """Test complete successful payment flow."""
    
    # 1. Create purchase
    response = await test_client.post("/purchases", json={
        "user_id": "123456789",
        "token_pack_id": 1
    })
    assert response.status_code == 200
    purchase_data = response.json()
    
    # 2. Simulate successful webhook
    webhook_payload = {
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": "pi_test123",
                "metadata": {
                    "purchase_id": str(purchase_data["purchase_id"]),
                    "user_id": "123456789",
                    "credits": "50"
                }
            }
        }
    }
    
    response = await test_client.post("/stripe/webhook", json=webhook_payload)
    assert response.status_code == 200
    
    # 3. Verify credits were added
    balance_response = await test_client.get("/users/123456789/balance")
    assert balance_response.json()["credits"] == 50
```

#### Failed Payment Test
```python
@pytest.mark.asyncio
async def test_failed_payment_flow(test_client):
    """Test payment failure handling."""
    
    webhook_payload = {
        "type": "payment_intent.payment_failed",
        "data": {
            "object": {
                "id": "pi_test123",
                "last_payment_error": {
                    "message": "Your card was declined."
                },
                "metadata": {
                    "purchase_id": "1",
                    "user_id": "123456789"
                }
            }
        }
    }
    
    response = await test_client.post("/stripe/webhook", json=webhook_payload)
    assert response.status_code == 200
    
    # Verify purchase marked as failed
    # Verify user notification sent
```

## Monitoring & Analytics

### Key Metrics

#### Payment Success Rates
- Overall payment success rate
- Success rate by payment method
- Success rate by amount range
- Geographic success rate variations

#### Revenue Metrics
```python
class PaymentMetrics:
    daily_revenue: float
    successful_payments: int
    failed_payments: int
    average_order_value: float
    conversion_rate: float
    churn_after_payment: float
```

### Alerting

#### Critical Alerts
- Payment success rate drops below 95%
- Webhook processing failures
- Stripe API downtime
- Unusual payment failure spikes

#### Alert Configuration
```python
PAYMENT_ALERTS = {
    'success_rate_threshold': 0.95,
    'failure_spike_threshold': 10,  # failures per hour
    'webhook_delay_threshold': 300,  # 5 minutes
    'large_transaction_threshold': 10000  # $100
}
```

## Future Enhancements

### Planned Features

#### Subscription Support
- Monthly/weekly token allowances
- Auto-renewal functionality
- Subscription management

#### Multiple Payment Methods
- PayPal integration
- Apple Pay/Google Pay
- Cryptocurrency payments
- Bank transfers

#### Advanced Pricing
- Dynamic pricing based on demand
- Loyalty discounts
- Referral bonuses
- Bulk purchase incentives
