# Telegram Bot Flow Documentation

## Overview

TelefantasyBot is designed as a Telegram-first AI companion, providing a seamless chat experience with token-based monetization. This document details the user journey, command flows, and integration points for the Telegram bot.

## User Journey

### 1. Onboarding
- **/start**: Registers user, displays welcome message, and initial credits
- **/verify_18**: Age verification for NSFW content
- **/help**: Shows available commands and usage tips

### 2. Chatting
- **Text Message**: Each message costs 1 token, receives AI response
- **/balance**: Shows current token balance and purchase history  
- **/buy**: Initiates token purchase flow
- **Token Deduction**: Exactly 1 token per user message, regardless of length or AI response complexity

### 3. Payments
- **/buy**: Lists token packs, user selects pack
- **Payment Link**: User redirected to Stripe checkout
- **Success Notification**: Credits added, user notified

### 4. Error Handling
- **No Credits**: Prompt to purchase tokens
- **Unverified Age**: Prompt to verify age
- **Rate Limit**: Informative message on throttling

## Command Handlers

### /start
- Registers user with backend
- Sends welcome message and initial credits
- Multilingual support (EN, ES, FR, IT)

### /verify_18
- Updates user profile as age-verified
- Enables access to NSFW/18+ content
- Confirmation message sent

### /balance
- Fetches user balance and purchase stats from API
- Displays credits, total purchased, total spent

### /buy
- Fetches available token packs from API
- Displays inline keyboard for pack selection
- On selection, creates purchase and sends Stripe payment link

### /help
- Lists all available commands
- Explains token system and support options

## Chat Message Flow

```mermaid
graph TD
    A[User Sends Message] --> B[Bot Handler]
    B --> C[Check Age Verification]
    C -->|Not Verified| D[Prompt /verify_18]
    C -->|Verified| E[Check Token Balance >= 1]
    E -->|No Credits| F[Prompt /buy]
    E -->|Has Credits| G[Deduct 1 Token]
    G --> H[Send to API /chat]
    H --> I[AI Response]
    I --> J[Send Response to User]
    J --> K[Log: 1 token spent]
```

## Inline Keyboard Flows

### Token Purchase
- User sends /buy
- Bot displays token packs as inline buttons
- User selects pack
- Bot creates purchase, sends Stripe payment link
- User completes payment
- Webhook triggers credit addition
- Bot notifies user of new balance

### Language Selection (Future)
- User sends /language
- Bot displays supported languages
- User selects language
- Bot updates user profile

## Middleware & Security

### Throttling Middleware
- Prevents spam and abuse
- Per-user rate limits (e.g., 1 message/sec)
- Sends informative message if throttled

### Authentication
- All actions tied to Telegram user ID
- No passwords or manual login required

### Webhook Security
- Only accepts requests from Telegram IPs
- Validates incoming updates

## Error & Edge Case Handling

### No Credits
- User tries to chat with 0 tokens
- Bot sends message: "No tokens left. Use /buy to purchase more."

### Unverified Age
- User tries to access NSFW content
- Bot sends message: "Age verification required. Use /verify_18."

### Payment Failure
- Stripe webhook indicates payment failed
- Bot notifies user: "Payment failed. Please try again."

### API Downtime
- Bot sends fallback message: "Service temporarily unavailable. Please try again later."

## Multilingual Support

### Supported Languages
- English (default)
- Spanish
- French
- Italian

### Language Detection
- Uses Telegram user language_code
- All messages localized

## User Support & Feedback

### /support
- Sends contact info or opens support chat

### /feedback
- Collects user feedback, sends to admin

## Admin & Moderation (Future)

### /admin
- Restricted to admin users
- View user stats, ban users, manage credits

### /broadcast
- Send message to all users

## Integration Points

### API Endpoints Used
- `POST /users` - Register user
- `POST /users/{user_id}/verify` - Age verification
- `GET /users/{user_id}/balance` - Get balance
- `GET /token-packs` - List token packs
- `POST /purchases` - Create purchase
- `POST /chat` - Send chat message

### Webhook URLs
- `/bot/webhook` - Telegram webhook endpoint
- `/stripe/webhook` - Stripe payment webhook

## Monitoring & Analytics

### Key Metrics
- Active users per day
- Messages sent per user
- Token purchase conversion rate
- Payment success/failure rates
- User retention and churn

## Future Enhancements
- Group chat support
- Voice message support
- AI personality customization
- Referral and bonus credits
- Admin dashboard for analytics

---

For more details, see [ARCHITECTURE.md](./ARCHITECTURE.md), [TOKEN_MODEL.md](./TOKEN_MODEL.md), and [PAYMENT_FLOW.md](./PAYMENT_FLOW.md).
