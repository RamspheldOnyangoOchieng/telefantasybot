# Token Model Documentation

## Overview

TelefantasyBot operates on a credit-based token system where users purchase tokens to interact with the AI companion. This document outlines the complete token economy, pricing structure, and usage patterns.

## Token Economics

### Basic Principles

1. **Pre-paid Credits**: Users must purchase tokens before chatting
2. **Per-Message Billing**: Each AI interaction costs tokens
3. **Transparent Pricing**: Clear cost display before purchase
4. **No Subscriptions**: Pay-as-you-go model only

### Token Pricing Structure

```python
# Default Token Packs
TOKEN_PACKS = [
    {
        "name": "Starter Pack",
        "credits": 50,
        "price_cents": 500,  # $5.00
        "cost_per_message": "$0.10"
    },
    {
        "name": "Regular Pack", 
        "credits": 100,
        "price_cents": 900,  # $9.00 (10% discount)
        "cost_per_message": "$0.09"
    },
    {
        "name": "Premium Pack",
        "credits": 250,
        "price_cents": 2000,  # $20.00 (20% discount)
        "cost_per_message": "$0.08"
    },
    {
        "name": "Ultra Pack",
        "credits": 500,
        "price_cents": 3500,  # $35.00 (30% discount)
        "cost_per_message": "$0.07"
    }
]
```

### Token Consumption

#### Standard Messages
- **Text Messages**: 1 token per message sent by user
- **All Messages**: Flat rate of 1 token per user message, regardless of length or complexity
- **AI Response Length**: No impact on token cost (1 token covers full conversation turn)
- **Context Retention**: No extra cost (included in per-message price)

#### Future Features (Not Yet Implemented)
- **Image Generation**: 5 tokens per image request
- **Voice Messages**: 2 tokens per voice message sent
- **File Uploads**: 1 token per file processed

#### Special Features
- **Personality Switching**: No extra cost
- **Language Translation**: No extra cost (included in per-message price)
- **Long Conversations**: Same 1 token per message regardless of chat history length

## User Credit Management

### Credit Operations

#### Adding Credits
```python
async def add_credits(user_id: str, credits: int, purchase_id: str = None):
    """
    Add credits to user account after successful payment.
    
    Args:
        user_id: Telegram user ID
        credits: Number of credits to add
        purchase_id: Reference to purchase record
    
    Returns:
        Updated user balance
    """
```

#### Spending Credits
```python
async def spend_credits(user_id: str, amount: int, message_content: str):
    """
    Deduct credits for AI interaction.
    
    Args:
        user_id: Telegram user ID  
        amount: Always 1 credit per message
        message_content: User message for logging
        
    Returns:
        Success status and remaining balance
        
    Note:
        Every user message costs exactly 1 token, regardless of:
        - Message length or complexity
        - AI response length or processing time
        - Previous conversation context
    """
```

#### Balance Checking
```python
async def get_balance(user_id: str) -> dict:
    """
    Get user's current credit balance and usage statistics.
    
    Returns:
        {
            "credits": int,
            "total_purchased": int,
            "total_spent": int,
            "messages_sent": int,
            "average_cost": float
        }
    """
```

### Credit Flow States

```mermaid
graph LR
    A[User Registration] --> B[0 Credits]
    B --> C[Purchase Tokens]
    C --> D[Credits Added]
    D --> E[Chat Message]
    E --> F[Credits Deducted]
    F --> G{Balance > 0?}
    G -->|Yes| E
    G -->|No| H[Purchase Required]
    H --> C
```

## Payment Integration

### Stripe Integration

#### Payment Intent Creation
```python
stripe_payment_intent = stripe.PaymentIntent.create(
    amount=token_pack.price_cents,
    currency='usd',
    metadata={
        'user_id': user.telegram_id,
        'token_pack_id': token_pack.id,
        'credits': token_pack.credits
    }
)
```

#### Webhook Processing
```python
@router.post("/stripe/webhook")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhook events for payment completion.
    Processes successful payments and adds credits to user accounts.
    """
    event = stripe.Webhook.construct_event(
        payload, sig_header, endpoint_secret
    )
    
    if event['type'] == 'payment_intent.succeeded':
        await process_successful_payment(event['data']['object'])
```

### Currency Support

#### Supported Currencies
- **USD** (Primary): All pricing in US Dollars
- **EUR**: Auto-conversion at checkout
- **GBP**: Auto-conversion at checkout
- **CAD**: Auto-conversion at checkout

#### International Pricing
- Base prices set in USD
- Real-time conversion via Stripe
- Local payment methods supported
- Tax handling per jurisdiction

## Token Usage Analytics

### User Metrics

#### Individual User Tracking
```python
class UserUsageStats:
    total_purchased: int
    total_spent: int  
    messages_sent: int
    average_session_length: float
    favorite_features: List[str]
    retention_days: int
```

#### Usage Patterns
- **Peak Usage Hours**: Track when users are most active
- **Session Duration**: Average time spent chatting
- **Feature Adoption**: Which features users engage with most
- **Churn Indicators**: Usage patterns that predict churn

### Business Metrics

#### Revenue Analytics
```python
class RevenueMetrics:
    daily_revenue: float
    monthly_recurring_revenue: float
    average_revenue_per_user: float
    lifetime_value: float
    conversion_rate: float
    churn_rate: float
```

#### Token Economics Health
- **Token Velocity**: How quickly users spend purchased tokens
- **Purchase Frequency**: How often users buy more tokens
- **Pack Preference**: Which token packs are most popular
- **Price Sensitivity**: Response to pricing changes

## Rate Limiting & Fair Usage

### Anti-Abuse Measures

#### Message Rate Limiting
```python
RATE_LIMITS = {
    'messages_per_minute': 10,
    'messages_per_hour': 100,
    'messages_per_day': 500,
    'consecutive_messages': 5  # Before requiring pause
}
```

#### Credit Usage Monitoring
- Detect unusual spending patterns
- Flag potential account sharing
- Monitor for bot/automated usage
- Implement cooling-off periods for rapid usage

### Fair Usage Policy

#### Acceptable Use
- Personal AI companionship conversations
- Educational and creative interactions
- Language practice and learning
- Entertainment and roleplay

#### Prohibited Use
- Commercial API access without permission
- Automated/bot interactions
- Account sharing or reselling
- Inappropriate content generation

## Credit Expiration Policy

### Current Policy
- **No Expiration**: Purchased credits never expire
- **Account Dormancy**: Credits remain after 1 year inactivity
- **Account Deletion**: Credits lost if user deletes account

### Future Considerations
- **Promotional Credits**: May have expiration dates
- **Bonus Credits**: Could expire after set period
- **Referral Credits**: May have usage restrictions

## Refund & Support Policy

### Refund Conditions
- Technical issues preventing usage
- Accidental duplicate purchases
- Service unavailability for >24 hours
- First-time user satisfaction guarantee

### Support Processes
1. **Automated Refunds**: System-detected issues
2. **Manual Review**: User-initiated refund requests
3. **Credit Restoration**: For service interruptions
4. **Account Recovery**: For lost access issues

## Token Model Configuration

### Environment Variables
```env
# Token Economics
DEFAULT_WELCOME_CREDITS=10
MIN_PURCHASE_AMOUNT=500  # $5.00
MAX_PURCHASE_AMOUNT=10000  # $100.00
BULK_DISCOUNT_THRESHOLD=250
REFERRAL_BONUS_CREDITS=25

# Rate Limiting
MAX_MESSAGES_PER_MINUTE=10
MAX_MESSAGES_PER_HOUR=100
THROTTLE_COOLDOWN_SECONDS=60

# Credit Expiration
CREDITS_EXPIRE_DAYS=365  # 0 = never expire
DORMANT_ACCOUNT_DAYS=730
```

### Dynamic Pricing
```python
class DynamicPricing:
    """
    Future feature: Adjust pricing based on demand,
    user behavior, and market conditions.
    """
    
    def calculate_personalized_price(
        self, 
        user_id: str, 
        base_pack: TokenPack
    ) -> int:
        """Calculate personalized pricing for user."""
        pass
        
    def apply_promotional_discount(
        self, 
        user_id: str, 
        promo_code: str
    ) -> float:
        """Apply promotional discounts."""
        pass
```

## Integration Points

### API Endpoints

#### Token Management
- `GET /users/{user_id}/balance` - Get current balance
- `POST /users/{user_id}/spend` - Deduct credits for usage
- `GET /token-packs` - List available token packs
- `POST /purchases` - Create purchase intent

#### Analytics
- `GET /admin/analytics/revenue` - Revenue metrics
- `GET /admin/analytics/usage` - Usage statistics  
- `GET /admin/users/{user_id}/history` - User purchase history

### Database Schema

#### Users Table
```sql
users (
    id SERIAL PRIMARY KEY,
    telegram_id VARCHAR(50) UNIQUE NOT NULL,
    credits INTEGER DEFAULT 0,
    total_purchased INTEGER DEFAULT 0,
    total_spent INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### Purchases Table
```sql
purchases (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    token_pack_id INTEGER REFERENCES token_packs(id),
    stripe_payment_intent_id VARCHAR(100),
    amount_cents INTEGER NOT NULL,
    credits_purchased INTEGER NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW()
);
```

## Monitoring & Alerts

### Key Metrics to Monitor
- Credit purchase conversion rates
- Average revenue per user trends
- Token consumption patterns
- Payment failure rates
- User balance distribution

### Alert Conditions
- Unusual spending spikes (potential fraud)
- Payment processing failures
- Low credit balance notifications
- High churn rate indicators
- Revenue target deviations
