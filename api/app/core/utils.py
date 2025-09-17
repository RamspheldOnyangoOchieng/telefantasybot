import logging
import structlog
from typing import Any, Dict
import asyncio
from functools import wraps

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

def get_logger(name: str):
    """Get a structured logger instance."""
    return structlog.get_logger(name)

def log_execution_time(func):
    """Decorator to log function execution time."""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start_time = asyncio.get_event_loop().time()
        try:
            result = await func(*args, **kwargs)
            execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
            logger.info(
                "Function executed",
                function=func.__name__,
                execution_time_ms=round(execution_time, 2)
            )
            return result
        except Exception as e:
            execution_time = (asyncio.get_event_loop().time() - start_time) * 1000
            logger.error(
                "Function failed",
                function=func.__name__,
                execution_time_ms=round(execution_time, 2),
                error=str(e)
            )
            raise
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        import time
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = (time.time() - start_time) * 1000
            logger.info(
                "Function executed",
                function=func.__name__,
                execution_time_ms=round(execution_time, 2)
            )
            return result
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(
                "Function failed",
                function=func.__name__,
                execution_time_ms=round(execution_time, 2),
                error=str(e)
            )
            raise
    
    return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper

def format_user_id(telegram_id: str) -> str:
    """Format telegram ID for logging (partial anonymization)."""
    if len(telegram_id) > 6:
        return f"{telegram_id[:3]}***{telegram_id[-3:]}"
    return "***"

class APIResponse:
    """Standard API response helper."""
    
    @staticmethod
    def success(data: Any = None, message: str = "Success") -> Dict:
        return {
            "success": True,
            "message": message,
            "data": data
        }
    
    @staticmethod
    def error(message: str = "Error", data: Any = None, status_code: int = 400) -> Dict:
        return {
            "success": False,
            "message": message,
            "data": data,
            "status_code": status_code
        }
