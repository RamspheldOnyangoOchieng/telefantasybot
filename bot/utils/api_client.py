import httpx
import os
import logging
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)

class APIClient:
    """Client for communicating with the FastAPI backend."""
    
    def __init__(self):
    self.base_url = os.getenv("API_URL")
        self.webhook_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET")
        self.headers = {
            "Authorization": f"Bearer {self.webhook_secret}",
            "Content-Type": "application/json"
        }
        self.timeout = 30.0
    
    async def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None) -> Dict:
        """Make HTTP request to API."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                if method.upper() == "GET":
                    response = await client.get(url, headers=self.headers)
                elif method.upper() == "POST":
                    response = await client.post(url, headers=self.headers, json=data)
                elif method.upper() == "PUT":
                    response = await client.put(url, headers=self.headers, json=data)
                elif method.upper() == "DELETE":
                    response = await client.delete(url, headers=self.headers)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 401:
                    logger.error("API authentication failed")
                    return {"success": False, "message": "Authentication failed"}
                elif response.status_code == 404:
                    logger.warning(f"API endpoint not found: {endpoint}")
                    return {"success": False, "message": "Resource not found"}
                else:
                    logger.error(f"API error {response.status_code}: {response.text}")
                    return {"success": False, "message": f"API error: {response.status_code}"}
        
        except httpx.TimeoutException:
            logger.error(f"API timeout for {endpoint}")
            return {"success": False, "message": "Request timeout"}
        except Exception as e:
            logger.error(f"API request failed for {endpoint}: {e}")
            return {"success": False, "message": "API request failed"}
    
    # User management
    async def create_user(self, user_data: Dict) -> Dict:
        """Create a new user."""
        response = await self._make_request("POST", "users", user_data)
        if "id" in response:  # Direct user object returned
            return response
        return response.get("data", {})
    
    async def get_user(self, telegram_id: str) -> Optional[Dict]:
        """Get user information."""
        response = await self._make_request("GET", f"users/{telegram_id}")
        if "id" in response:  # Direct user object returned
            return response
        return response.get("data")
    
    async def update_user(self, telegram_id: str, update_data: Dict) -> Dict:
        """Update user information."""
        response = await self._make_request("PUT", f"users/{telegram_id}", update_data)
        if "id" in response:
            return response
        return response.get("data", {})
    
    async def get_balance(self, telegram_id: str) -> Dict:
        """Get user balance."""
        response = await self._make_request("GET", f"users/{telegram_id}/balance")
        if "credits" in response:  # Direct balance object returned
            return response
        return response.get("data", {})
    
    # Chat
    async def send_chat_message(self, chat_request: Dict) -> Dict:
        """Send a chat message to AI."""
        response = await self._make_request("POST", "chat", chat_request)
        
        # Check if we got a direct ChatResponse
        if "response" in response and "tokens_used" in response:
            return {
                "success": True,
                "data": response
            }
        
        # Otherwise it's wrapped
        return response
    
    # Payments
    async def get_token_packs(self) -> list:
        """Get available token packs."""
        response = await self._make_request("GET", "token-packs")
        if isinstance(response, list):  # Direct list returned
            return response
        return response.get("data", [])
    
    async def create_checkout(self, checkout_data: Dict) -> Dict:
        """Create a payment checkout session."""
        response = await self._make_request("POST", "checkout", checkout_data)
        if "checkout_url" in response:  # Direct checkout response
            return response
        return response.get("data", {})
