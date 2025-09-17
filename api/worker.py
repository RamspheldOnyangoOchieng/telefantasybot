import asyncio
import time
from datetime import datetime, timedelta
from rq import Worker, Queue
import redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import async_session
from app.core.utils import get_logger
from app.crud import get_users_with_low_credits
from app.services.notifications import send_low_balance_notification

logger = get_logger("worker")

# Redis connection for RQ
redis_conn = redis.from_url(settings.REDIS_QUEUE_URL)
queue = Queue(connection=redis_conn)

def check_low_balance_users():
    """Check for users with low balance and send notifications."""
    async def _check():
        try:
            async with async_session() as db:
                # Get users with low credits
                low_balance_users = await get_users_with_low_credits(db)
                
                logger.info(f"Found {len(low_balance_users)} users with low balance")
                
                for user in low_balance_users:
                    try:
                        # Send notification via bot
                        await send_low_balance_notification(user)
                        logger.info(f"Low balance notification sent to user {user.telegram_id[:6]}***")
                        
                    except Exception as e:
                        logger.error(f"Failed to send notification to user {user.id}: {e}")
                        
        except Exception as e:
            logger.error(f"Error in low balance check: {e}")
    
    # Run async function
    asyncio.run(_check())

def cleanup_old_sessions():
    """Clean up old Redis sessions and chat history."""
    async def _cleanup():
        try:
            from app.core.db import redis_client
            
            # Get all session keys
            session_keys = await redis_client.keys("session:*")
            chat_keys = await redis_client.keys("chat_history:*")
            
            cleaned_sessions = 0
            cleaned_chats = 0
            
            # Clean sessions older than 7 days
            cutoff_time = time.time() - (7 * 24 * 3600)
            
            for key in session_keys:
                try:
                    session_data = await redis_client.get(key)
                    if session_data:
                        import json
                        session_info = json.loads(session_data)
                        
                        if session_info.get("last_activity", 0) < cutoff_time:
                            await redis_client.delete(key)
                            cleaned_sessions += 1
                            
                except Exception as e:
                    logger.warning(f"Error cleaning session {key}: {e}")
            
            # Clean chat history older than 3 days
            chat_cutoff = time.time() - (3 * 24 * 3600)
            
            for key in chat_keys:
                try:
                    history_data = await redis_client.get(key)
                    if history_data:
                        import json
                        history = json.loads(history_data)
                        
                        if history and history[-1].get("timestamp", 0) < chat_cutoff:
                            await redis_client.delete(key)
                            cleaned_chats += 1
                            
                except Exception as e:
                    logger.warning(f"Error cleaning chat history {key}: {e}")
            
            logger.info(f"Cleanup complete: {cleaned_sessions} sessions, {cleaned_chats} chat histories removed")
            
        except Exception as e:
            logger.error(f"Error in cleanup task: {e}")
    
    asyncio.run(_cleanup())

def generate_usage_stats():
    """Generate daily usage statistics."""
    async def _generate_stats():
        try:
            async with async_session() as db:
                from sqlalchemy import select, func
                from app.models import User, Message, Purchase
                from datetime import datetime, timedelta
                
                today = datetime.utcnow().date()
                yesterday = today - timedelta(days=1)
                
                # Get statistics
                stats = {}
                
                # Total users
                result = await db.execute(select(func.count(User.id)))
                stats['total_users'] = result.scalar()
                
                # Active users (messaged in last 24h)
                result = await db.execute(
                    select(func.count(func.distinct(Message.user_id)))
                    .where(Message.created_at >= yesterday)
                )
                stats['active_users_24h'] = result.scalar()
                
                # Messages sent yesterday
                result = await db.execute(
                    select(func.count(Message.id))
                    .where(func.date(Message.created_at) == yesterday)
                )
                stats['messages_yesterday'] = result.scalar()
                
                # Revenue yesterday
                result = await db.execute(
                    select(func.sum(Purchase.amount_cents))
                    .where(
                        func.date(Purchase.completed_at) == yesterday,
                        Purchase.status == "completed"
                    )
                )
                revenue_cents = result.scalar() or 0
                stats['revenue_yesterday_usd'] = revenue_cents / 100
                
                # Tokens sold yesterday
                result = await db.execute(
                    select(func.sum(Purchase.credits_purchased))
                    .where(
                        func.date(Purchase.completed_at) == yesterday,
                        Purchase.status == "completed"
                    )
                )
                stats['tokens_sold_yesterday'] = result.scalar() or 0
                
                logger.info("Daily stats generated", **stats)
                
                # TODO: Send to analytics service or save to database
                
        except Exception as e:
            logger.error(f"Error generating usage stats: {e}")
    
    asyncio.run(_generate_stats())

def send_marketing_reminders():
    """Send marketing reminders to inactive users."""
    async def _send_reminders():
        try:
            async with async_session() as db:
                from sqlalchemy import select, and_
                from app.models import User, Message
                from datetime import datetime, timedelta
                
                # Users who haven't messaged in 3 days but have credits
                inactive_cutoff = datetime.utcnow() - timedelta(days=3)
                
                # Find inactive users with credits
                result = await db.execute(
                    select(User)
                    .where(
                        and_(
                            User.last_active < inactive_cutoff,
                            User.credits > 0,
                            User.status == "active"
                        )
                    )
                    .limit(100)  # Process in batches
                )
                
                inactive_users = result.scalars().all()
                
                logger.info(f"Found {len(inactive_users)} inactive users with credits")
                
                for user in inactive_users:
                    try:
                        # Send reminder via bot
                        from app.services.notifications import send_comeback_reminder
                        await send_comeback_reminder(user)
                        
                        # Update last_active to prevent spam
                        from app.crud import update_user
                        await update_user(db, user.id, {"last_active": datetime.utcnow()})
                        
                        logger.info(f"Comeback reminder sent to user {user.telegram_id[:6]}***")
                        
                    except Exception as e:
                        logger.error(f"Failed to send reminder to user {user.id}: {e}")
                        
        except Exception as e:
            logger.error(f"Error in marketing reminders: {e}")
    
    asyncio.run(_send_reminders())

# Schedule jobs
def schedule_background_tasks():
    """Schedule recurring background tasks."""
    
    # Low balance check every 30 minutes
    queue.enqueue_in(
        timedelta(minutes=30),
        check_low_balance_users,
        job_timeout=300
    )
    
    # Cleanup old data daily at 3 AM
    queue.enqueue_at(
        datetime.now().replace(hour=3, minute=0, second=0) + timedelta(days=1),
        cleanup_old_sessions,
        job_timeout=600
    )
    
    # Generate stats daily at 1 AM
    queue.enqueue_at(
        datetime.now().replace(hour=1, minute=0, second=0) + timedelta(days=1),
        generate_usage_stats,
        job_timeout=300
    )
    
    # Marketing reminders twice a week
    queue.enqueue_in(
        timedelta(days=3),
        send_marketing_reminders,
        job_timeout=600
    )

if __name__ == '__main__':
    # Start the worker
    logger.info("Starting RQ worker")
    
    # Schedule initial tasks
    schedule_background_tasks()
    
    # Start worker
    worker = Worker([queue], connection=redis_conn)
    worker.work()
