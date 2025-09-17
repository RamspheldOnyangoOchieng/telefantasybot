# Telefantasy Bot

A Telegram-first AI companion bot with token-based billing and multilingual support.

## Features

- 🤖 AI-powered conversations using Novita.ai
- 💳 Token-based billing system with Stripe integration
- 🌍 Multilingual support
- 🛡️ Content moderation and age verification
- 🔄 Redis-based chat memory
- 📊 User analytics and management
- 🚀 Production-ready with Docker

## Quick Start

1. Clone the repository:
```bash
git clone <your-repo-url>
cd telefantasybot
```

2. Copy environment configuration:
```bash
cp .env.example .env
```

3. Configure your environment variables in `.env`

4. Start with Docker Compose:
```bash
docker-compose up -d
```

5. Run database migrations:
```bash
docker-compose exec api alembic upgrade head
```

## Architecture

- **Bot**: aiogram-based Telegram bot
- **API**: FastAPI backend with PostgreSQL and Redis
- **Payments**: Stripe integration for token purchases
- **AI**: Novita.ai for multilingual conversations
- **Deployment**: Docker containers with nginx/traefik

## Token System

Users purchase tokens to interact with the AI:
- 1 message = 1 token (configurable)
- New users get 10 free tokens
- Low balance reminders when < 5 tokens
- Token packs available via Stripe

## Documentation

See the `/docs` folder for detailed documentation:
- [Architecture](docs/ARCHITECTURE.md)
- [Token Model](docs/TOKEN_MODEL.md)
- [Payment Flow](docs/PAYMENT_FLOW.md)
- [Telegram Flow](docs/TELEGRAM_FLOW.md)

## Development

### Running Tests
```bash
pytest tests/
```

### Database Migrations
```bash
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

### Background Worker
```bash
python api/worker.py
```

## License

MIT License
