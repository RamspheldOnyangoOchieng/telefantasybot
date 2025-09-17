from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import structlog

from app.core.config import settings
from app.core.utils import get_logger
from app.routes import chat, users, payments, stripe

# Initialize structured logging
logger = get_logger("main")

# Create FastAPI app
app = FastAPI(
    title="Telefantasy Bot API",
    description="API for AI companion Telegram bot with token-based billing",
    version="1.0.0",
    docs_url="/docs" if settings.ENVIRONMENT == "development" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT == "development" else None,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add trusted host middleware for production
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["yourdomain.com", "*.yourdomain.com",  "localhost", "https://fd328271873d.ngrok-free.app"]  # Added localhost and ngrok URL for development purposes
    )

# Include routers
app.include_router(chat.router, prefix="/api/v1", tags=["chat"])
app.include_router(users.router, prefix="/api/v1", tags=["users"])
app.include_router(payments.router, prefix="/api/v1", tags=["payments"])
app.include_router(stripe.router, prefix="/webhooks", tags=["webhooks"])

@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting Telefantasy Bot API", environment=settings.ENVIRONMENT)

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down Telefantasy Bot API")

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Telefantasy Bot API is running", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Detailed health check."""
    try:
        # You can add database and Redis health checks here
        return {
            "status": "healthy",
            "environment": settings.ENVIRONMENT,
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Service unavailable")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower()
    )
