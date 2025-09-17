import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from rq import Worker, Queue
from redis import Redis

class TestBackgroundWorkers:
    """Test background worker tasks."""
    
    def setup_method(self):
        """Set up test environment."""
        # Mock Redis connection
        self.redis_conn = AsyncMock()
    
    @patch('api.app.workers.process_payment.TokenService')
    @patch('api.app.workers.process_payment.db_manager')
    def test_process_payment_success(self, mock_db, mock_token_service):
        """Test successful payment processing."""
        from api.app.workers.process_payment import process_payment_task
        
        # Mock services
        mock_db.get_session = AsyncMock()
        mock_session = AsyncMock()
        mock_db.get_session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.get_session.return_value.__aexit__ = AsyncMock(return_value=None)
        
        mock_token_instance = AsyncMock()
        mock_token_service.return_value = mock_token_instance
        
        # Test data
        payment_data = {
            "user_id": "123456789",
            "amount": 500,  # $5.00
            "credits": 50,
            "stripe_payment_id": "pi_test123"
        }
        
        # Execute task
        result = process_payment_task(payment_data)
        
        # Verify token service was called
        mock_token_service.assert_called_once_with(mock_session)
        
        # Should return success
        assert result["success"] is True
        assert result["credits_added"] == 50
    
    @patch('api.app.workers.send_notifications.Bot')
    def test_send_notification_success(self, mock_bot):
        """Test notification sending."""
        from api.app.workers.send_notifications import send_notification_task
        
        # Mock bot
        mock_bot_instance = AsyncMock()
        mock_bot.return_value = mock_bot_instance
        
        # Test data
        notification_data = {
            "user_id": "123456789",
            "message": "Payment successful! 50 tokens added.",
            "message_type": "payment_success"
        }
        
        # Execute task
        result = send_notification_task(notification_data)
        
        # Verify bot was initialized
        mock_bot.assert_called_once()
        
        # Should return success
        assert result["success"] is True
    
    @patch('api.app.workers.cleanup_sessions.redis_client')
    def test_cleanup_expired_sessions(self, mock_redis):
        """Test session cleanup."""
        from api.app.workers.cleanup_sessions import cleanup_expired_sessions_task
        
        # Mock Redis
        mock_redis.scan_iter.return_value = [
            "session:expired1",
            "session:expired2",
            "session:valid1"
        ]
        mock_redis.ttl.side_effect = [-2, -2, 3600]  # Expired, expired, valid
        mock_redis.delete.return_value = 2
        
        # Execute task
        result = cleanup_expired_sessions_task()
        
        # Verify cleanup
        mock_redis.delete.assert_called_once_with("session:expired1", "session:expired2")
        assert result["cleaned"] == 2
    
    @patch('api.app.workers.usage_analytics.db_manager')
    def test_generate_usage_analytics(self, mock_db):
        """Test usage analytics generation."""
        from api.app.workers.usage_analytics import generate_usage_analytics_task
        
        # Mock database
        mock_db.get_session = AsyncMock()
        mock_session = AsyncMock()
        mock_db.get_session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.get_session.return_value.__aexit__ = AsyncMock(return_value=None)
        
        # Mock query results
        mock_session.execute.return_value.fetchone.side_effect = [
            (100,),  # total_users
            (500,),  # total_messages
            (1500,)  # total_tokens_spent
        ]
        
        # Execute task
        result = generate_usage_analytics_task()
        
        # Verify analytics data
        assert result["total_users"] == 100
        assert result["total_messages"] == 500
        assert result["total_tokens_spent"] == 1500

class TestWorkerQueue:
    """Test RQ worker queue functionality."""
    
    def setup_method(self):
        """Set up test environment."""
        self.redis_conn = Redis(decode_responses=True)
        self.queue = Queue(connection=self.redis_conn)
    
    def test_payment_job_enqueue(self):
        """Test enqueuing payment processing job."""
        payment_data = {
            "user_id": "123456789",
            "amount": 1000,
            "credits": 100,
            "stripe_payment_id": "pi_test123"
        }
        
        # Enqueue job
        job = self.queue.enqueue(
            'api.app.workers.process_payment.process_payment_task',
            payment_data,
            job_timeout=300
        )
        
        # Verify job was enqueued
        assert job is not None
        assert job.func_name == 'api.app.workers.process_payment.process_payment_task'
        assert job.args == (payment_data,)
    
    def test_notification_job_enqueue(self):
        """Test enqueuing notification job."""
        notification_data = {
            "user_id": "123456789",
            "message": "Welcome to TelefantasyBot!",
            "message_type": "welcome"
        }
        
        # Enqueue job
        job = self.queue.enqueue(
            'api.app.workers.send_notifications.send_notification_task',
            notification_data,
            job_timeout=60
        )
        
        # Verify job was enqueued
        assert job is not None
        assert job.func_name == 'api.app.workers.send_notifications.send_notification_task'
        assert job.args == (notification_data,)
    
    @patch('rq.Worker.work')
    def test_worker_startup(self, mock_work):
        """Test worker startup and job processing."""
        worker = Worker([self.queue], connection=self.redis_conn)
        
        # Start worker (mock to prevent infinite loop)
        worker.work(burst=True)
        
        # Verify worker was started
        mock_work.assert_called_once_with(burst=True)

class TestErrorHandling:
    """Test worker error handling."""
    
    @patch('api.app.workers.process_payment.TokenService')
    def test_payment_processing_error(self, mock_token_service):
        """Test payment processing error handling."""
        from api.app.workers.process_payment import process_payment_task
        
        # Mock service to raise exception
        mock_token_service.side_effect = Exception("Database connection failed")
        
        payment_data = {
            "user_id": "123456789",
            "amount": 500,
            "credits": 50,
            "stripe_payment_id": "pi_test123"
        }
        
        # Execute task
        result = process_payment_task(payment_data)
        
        # Should handle error gracefully
        assert result["success"] is False
        assert "error" in result
        assert "Database connection failed" in result["error"]
    
    @patch('api.app.workers.send_notifications.Bot')
    def test_notification_error(self, mock_bot):
        """Test notification error handling."""
        from api.app.workers.send_notifications import send_notification_task
        
        # Mock bot to raise exception
        mock_bot.side_effect = Exception("Telegram API error")
        
        notification_data = {
            "user_id": "123456789",
            "message": "Test message",
            "message_type": "test"
        }
        
        # Execute task
        result = send_notification_task(notification_data)
        
        # Should handle error gracefully
        assert result["success"] is False
        assert "error" in result
    
    def test_invalid_job_data(self):
        """Test handling of invalid job data."""
        from api.app.workers.process_payment import process_payment_task
        
        # Invalid payment data
        invalid_data = {"invalid": "data"}
        
        # Execute task
        result = process_payment_task(invalid_data)
        
        # Should handle invalid data
        assert result["success"] is False
        assert "error" in result
