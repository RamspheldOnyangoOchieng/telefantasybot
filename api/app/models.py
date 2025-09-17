from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

Base = declarative_base()

class UserStatus(str, enum.Enum):
    ACTIVE = "active"
    BANNED = "banned"
    SUSPENDED = "suspended"

class PurchaseStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    language_code = Column(String, default="en")
    
    # Account status
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE)
    
    # Token management
    credits = Column(Integer, default=10)  # Default free tokens
    total_credits_purchased = Column(Integer, default=0)
    total_credits_spent = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_active = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    messages = relationship("Message", back_populates="user")
    purchases = relationship("Purchase", back_populates="user")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Message content
    user_message = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=1)
    
    # Metadata
    language = Column(String, nullable=True)
    model_used = Column(String, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="messages")

class Purchase(Base):
    __tablename__ = "purchases"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Stripe data
    stripe_payment_intent_id = Column(String, unique=True, nullable=False)
    stripe_checkout_session_id = Column(String, unique=True, nullable=True)
    
    # Purchase details
    credits_purchased = Column(Integer, nullable=False)
    amount_cents = Column(Integer, nullable=False)  # Price in cents
    currency = Column(String, default="usd")
    status = Column(Enum(PurchaseStatus), default=PurchaseStatus.PENDING)
    
    # Metadata
    product_name = Column(String, nullable=True)  # e.g., "50 Token Pack"
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="purchases")

class TokenPack(Base):
    __tablename__ = "token_packs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Pack details
    name = Column(String, nullable=False)  # e.g., "Starter Pack"
    credits = Column(Integer, nullable=False)  # Number of tokens
    price_cents = Column(Integer, nullable=False)  # Price in cents
    currency = Column(String, default="usd")
    
    # Stripe product data
    stripe_price_id = Column(String, unique=True, nullable=False)
    stripe_product_id = Column(String, unique=True, nullable=False)
    
    # Status
    active = Column(Boolean, default=True)
    
    # Display
    description = Column(String, nullable=True)
    display_order = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
