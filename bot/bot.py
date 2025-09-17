import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from handlers import start, verify, balance, buy, chat
from middlewares.throttling import ThrottlingMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
WEBHOOK_URL = os.getenv("TELEGRAM_WEBHOOK_URL")
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET")

# API configuration
API_URL = os.getenv("API_URL")

if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is required")

# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Add middleware
dp.message.middleware(ThrottlingMiddleware())

# Register handlers
dp.include_router(start.router)
dp.include_router(verify.router)
dp.include_router(balance.router)
dp.include_router(buy.router)
dp.include_router(chat.router)

async def on_startup(bot: Bot) -> None:
    """Set webhook on startup."""
    webhook_url = f"{WEBHOOK_URL.rstrip('/')}{WEBHOOK_PATH}"
    await bot.set_webhook(
        url=webhook_url,
        secret_token=WEBHOOK_SECRET,
        allowed_updates=["message", "callback_query"]
    )
    logger.info(f"Webhook set to {webhook_url}")

async def on_shutdown(bot: Bot) -> None:
    """Clean up on shutdown."""
    await bot.delete_webhook()
    logger.info("Webhook deleted")

def main():
    """Run the bot in webhook mode only."""
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Create aiohttp application
    app = web.Application()

    # Setup webhook handler
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET,
    )
    webhook_requests_handler.register(app, path=WEBHOOK_PATH)

    setup_application(app, dp, bot=bot)

    # Start server
    web.run_app(app, host="0.0.0.0", port=8080)

if __name__ == "__main__":
    main()