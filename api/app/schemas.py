from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List
from enum import Enum

class UserStatus(str, Enum):
    ACTIVE = "active"
    BANNED = "banned"
    SUSPENDED = "suspended"

class PurchaseStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

# User schemas
class UserBase(BaseModel):
    telegram_id: str
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    language_code: str = "en"

class UserCreate(UserBase):
    pass

class UserUpdate(BaseModel):
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    language_code: Optional[str] = None

class User(UserBase):
    id: int
    status: UserStatus
    credits: int
    total_credits_purchased: int
    total_credits_spent: int
    created_at: datetime
    last_active: datetime
    
    class Config:
        from_attributes = True

# Message schemas
class MessageBase(BaseModel):
    user_message: str
    language: Optional[str] = None

class MessageCreate(MessageBase):
    pass

class Message(MessageBase):
    id: int
    bot_response: str
    tokens_used: int
    model_used: Optional[str] = None
    response_time_ms: Optional[int] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# Purchase schemas
class PurchaseBase(BaseModel):
    credits_purchased: int
    amount_cents: int
    currency: str = "usd"

class PurchaseCreate(PurchaseBase):
    stripe_payment_intent_id: str
    stripe_checkout_session_id: Optional[str] = None
    product_name: Optional[str] = None

class Purchase(PurchaseBase):
    id: int
    stripe_payment_intent_id: str
    stripe_checkout_session_id: Optional[str] = None
    status: PurchaseStatus
    product_name: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True

# Token Pack schemas
class TokenPackBase(BaseModel):
    name: str
    credits: int
    price_cents: int
    currency: str = "usd"
    description: Optional[str] = None

class TokenPackCreate(TokenPackBase):
    stripe_price_id: str
    stripe_product_id: str

class TokenPack(TokenPackBase):
    id: int
    stripe_price_id: str
    stripe_product_id: str
    active: bool
    display_order: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Chat schemas
class ChatRequest(BaseModel):
    message: str
    telegram_id: str
    language: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    tokens_used: int
    remaining_credits: int
    model_used: Optional[str] = None
    response_time_ms: Optional[int] = None

# Payment schemas
class CheckoutRequest(BaseModel):
    token_pack_id: int
    telegram_id: str
    success_url: Optional[str] = None
    cancel_url: Optional[str] = None

class CheckoutResponse(BaseModel):
    checkout_url: str
    session_id: str

# Balance schemas
class BalanceResponse(BaseModel):
    credits: int
    total_purchased: int
    total_spent: int
    low_balance_warning: bool = False

    @validator('low_balance_warning', pre=True, always=True)
    def check_low_balance(cls, v, values):
        return values.get('credits', 0) <= 5

# Statistics schemas
class UserStats(BaseModel):
    total_messages: int
    total_tokens_spent: int
    avg_tokens_per_message: float
    days_active: int
    favorite_language: Optional[str] = None
