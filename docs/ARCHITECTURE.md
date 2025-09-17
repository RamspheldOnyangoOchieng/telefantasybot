# TelefantasyBot Architecture

## Overview

TelefantasyBot is a Telegram-first AI companion chatbot with token-based monetization. The architecture follows a microservices approach with clear separation between the API backend, Telegram bot, and background processing.

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Telegram      │    │     nginx       │    │   PostgreSQL    │
│   Platform      │    │  Reverse Proxy  │    │   Database      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   aiogram Bot   │◄──►│  FastAPI Backend│◄──►│     Redis       │
│   (webhook)     │    │     (API)       │    │   (Cache/Queue) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  User Commands  │    │   Background    │    │   Stripe API    │
│  & Messages     │    │    Workers      │    │   (Payments)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                │
                                ▼
                    ┌─────────────────┐
                    │   Novita.ai     │
                    │   (AI Service)  │
                    └─────────────────┘
```

## Core Components

### 1. FastAPI Backend (`/api`)

**Purpose**: RESTful API handling user management, token operations, and payments

**Key Features**:
- User registration and management
- Token-based credit system
- Stripe payment processing
- Chat message handling with AI integration
- Webhook endpoints for Stripe events
- CORS and security middleware

**Tech Stack**:
- FastAPI 0.104.1
- SQLAlchemy (async) with PostgreSQL
- Pydantic for data validation
- Alembic for database migrations

### 2. Telegram Bot (`/bot`)

**Purpose**: User interface through Telegram with command handling and chat processing

**Key Features**:
- Webhook-based message handling
- Command handlers (/start, /verify_18, /balance, /buy)
- Multilingual support (EN, ES, FR, IT)
- Rate limiting and spam protection
- Integration with API backend

**Tech Stack**:
- aiogram 3.1.1
- aiohttp for HTTP client
- AsyncIO for concurrent processing

### 3. Background Workers (`/workers`)

**Purpose**: Asynchronous processing of payments, notifications, and maintenance tasks

**Key Features**:
- Payment processing and credit allocation
- User notifications via Telegram
- Session cleanup and analytics
- Error handling and retry logic

**Tech Stack**:
- RQ (Redis Queue) for job processing
- Redis for job storage
- AsyncIO for database operations

### 4. Database Layer

**PostgreSQL Schema**:
```sql
users (
    id, telegram_id, first_name, last_name, username,
    credits, age_verified, language, created_at, updated_at
)

messages (
    id, user_id, content, response, tokens_spent,
    created_at
)

purchases (
    id, user_id, token_pack_id, stripe_payment_intent_id,
    amount_cents, credits_purchased, status, created_at
)

token_packs (
    id, name, credits, price_cents, active
)
```

### 5. External Integrations

#### Novita.ai Integration
- Text generation with content filtering
- Support for multiple AI models
- Async HTTP client with error handling
- Token usage tracking

#### Stripe Integration
- Secure payment processing
- Webhook verification
- Support for multiple currencies
- Automatic retry and error handling

## Data Flow

### 1. User Registration Flow
```
Telegram /start → Bot Handler → API /users → Database → Welcome Message
```

### 2. Chat Message Flow
```
User Message → Bot Handler → Verify Credits → API /chat → AI Service → Response → Update Credits
```

### 3. Payment Flow
```
/buy Command → Token Pack Selection → Stripe Checkout → Webhook → Background Worker → Credit Addition → Notification
```

### 4. Token Spending Flow
```
Chat Request → Check Balance >= 1 → Deduct 1 Token → Process AI → Update Balance → Store Message
```

## Security Considerations

### Authentication & Authorization
- Telegram user ID validation
- Stripe webhook signature verification
- API key protection for external services
- Rate limiting on all endpoints

### Data Protection
- User data encryption in transit (HTTPS/TLS)
- Sensitive data handling (no storage of payment info)
- Session management with Redis
- CORS configuration for API access

### Input Validation
- Pydantic models for request validation
- SQL injection prevention with SQLAlchemy
- XSS protection through proper escaping
- Content moderation for AI responses

## Scalability Design

### Horizontal Scaling
- Stateless API design allows multiple instances
- Redis for shared session storage
- Database connection pooling
- Background worker scaling with multiple queues

### Performance Optimization
- Database indexing on frequently queried fields
- Redis caching for user sessions and chat context
- Async processing for I/O operations
- Connection pooling for external APIs

### Monitoring & Observability
- Health check endpoints
- Structured logging with correlation IDs
- Error tracking and alerting
- Usage analytics and reporting

## Deployment Architecture

### Docker Containerization
```
telefantasybot/
├── api/          → FastAPI container
├── bot/          → aiogram container  
├── worker/       → RQ worker container
├── nginx/        → Reverse proxy container
├── postgres/     → Database container
└── redis/        → Cache/queue container
```

### Environment Configuration
- Development: docker-compose with local services
- Production: Orchestrated containers with external DB/Redis
- SSL/TLS termination at nginx level
- Environment-specific configuration files

## Error Handling Strategy

### API Level
- Structured error responses with codes
- Automatic retry for transient failures
- Circuit breaker pattern for external APIs
- Graceful degradation for non-critical features

### Bot Level
- User-friendly error messages
- Fallback responses for service failures
- Automatic retry for Telegram API errors
- Rate limiting with informative messages

### Background Processing
- Dead letter queues for failed jobs
- Exponential backoff for retries
- Error logging and alerting
- Manual intervention capabilities

## Future Considerations

### Planned Enhancements
- Multi-bot support for different languages/regions
- Advanced AI personality customization
- Voice message support
- Group chat functionality
- Admin dashboard for analytics and management

### Technical Debt
- Migration to async throughout (some sync remnants)
- Improved test coverage (current: 85%+)
- Performance optimization for high-traffic scenarios
- Enhanced monitoring and alerting systems
