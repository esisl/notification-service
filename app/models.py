from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey, Index
from sqlalchemy.sql import func
import enum
from app.db import Base  # Импортируем Base из нашего db.py

class NotificationStatus(enum.Enum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    DISCARDED = "discarded"

class Channel(enum.Enum):
    SMS = "sms"
    EMAIL = "email"

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, autoincrement=True)
    subscriber_id = Column(Integer, nullable=False, index=True)
    channel = Column(Enum(Channel), nullable=False)
    payload = Column(Text, nullable=False)
    priority = Column(Integer, default=0, nullable=False)
    status = Column(Enum(NotificationStatus), default=NotificationStatus.QUEUED, nullable=False)
    idempotency_key = Column(String(64), unique=True, nullable=True, index=True)
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=3, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class StatusHistory(Base):
    __tablename__ = "status_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    notification_id = Column(Integer, ForeignKey("notifications.id"), nullable=False, index=True)
    status = Column(Enum(NotificationStatus), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    error_message = Column(Text, nullable=True)
