"""
Database models for the notification system.
"""
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, 
    ForeignKey, JSON, Index, Enum, Float
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class NotificationType(PyEnum):
    """Types of notifications."""
    ALERT = "alert"
    MARKETING = "marketing"
    SECURITY = "security"
    TRANSACTIONAL = "transactional"
    SYSTEM = "system"


class NotificationChannel(PyEnum):
    """Notification delivery channels."""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class NotificationStatus(PyEnum):
    """Status of notification delivery."""
    PENDING = "pending"
    SCHEDULED = "scheduled"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FrequencyType(PyEnum):
    """Frequency options for notifications."""
    IMMEDIATE = "immediate"
    DAILY_DIGEST = "daily_digest"
    WEEKLY_DIGEST = "weekly_digest"
    OFF = "off"


class Notification(Base):
    """Main notification table."""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Notification details
    type = Column(Enum(NotificationType), nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    data = Column(JSON, default={})  # Additional data like action_url, image_url
    
    # Status tracking
    status = Column(Enum(NotificationStatus), default=NotificationStatus.PENDING, index=True)
    scheduled_at = Column(DateTime, nullable=True, index=True)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    
    # Metadata
    priority = Column(Integer, default=0)  # Higher = more urgent
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    logs = relationship("NotificationLog", back_populates="notification", cascade="all, delete-orphan")
    preferences = relationship("NotificationPreference", back_populates="notification")

    __table_args__ = (
        Index("idx_notification_user_status", "user_id", "status"),
        Index("idx_notification_scheduled", "scheduled_at", "status"),
    )


class NotificationPreference(Base):
    """User notification preferences."""
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Preference settings
    channel = Column(Enum(NotificationChannel), nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False, index=True)
    enabled = Column(Boolean, default=True)
    frequency = Column(Enum(FrequencyType), default=FrequencyType.IMMEDIATE)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notification = relationship("Notification", back_populates="preferences")

    __table_args__ = (
        Index("idx_preference_user_type_channel", "user_id", "notification_type", "channel", unique=True),
    )


class NotificationTemplate(Base):
    """Templates for notifications."""
    __tablename__ = "notification_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    
    # Template content
    type = Column(Enum(NotificationType), nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), nullable=False, index=True)
    subject = Column(String(255), nullable=True)  # For email
    title_template = Column(String(255), nullable=True)  # For SMS/Push
    body_template = Column(Text, nullable=False)
    html_template = Column(Text, nullable=True)  # For email
    variables = Column(JSON, default={})  # Available template variables
    
    # Metadata
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class NotificationLog(Base):
    """Delivery logs for notifications."""
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    notification_id = Column(Integer, ForeignKey("notifications.id"), nullable=False, index=True)
    
    # Delivery details
    channel = Column(Enum(NotificationChannel), nullable=False)
    provider = Column(String(50), nullable=False)  # e.g., sendgrid, twilio, fcm
    external_id = Column(String(255), nullable=True)  # Provider's message ID
    status = Column(String(50), nullable=False)
    error_message = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)
    
    # Retry tracking
    attempts = Column(Integer, default=0)
    max_attempts = Column(Integer, default=3)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    # Relationships
    notification = relationship("Notification", back_populates="logs")


class DeviceToken(Base):
    """Push notification device tokens."""
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Token details
    token = Column(String(512), nullable=False, unique=True, index=True)
    platform = Column(String(20), nullable=False)  # ios, android, web
    device_name = Column(String(100), nullable=True)
    app_version = Column(String(20), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_device_user_platform", "user_id", "platform"),
    )


class NotificationStats(Base):
    """Aggregated notification statistics."""
    __tablename__ = "notification_stats"

    id = Column(Integer, primary_key=True, index=True)
    
    # Stats dimensions
    date = Column(DateTime, nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False)
    
    # Counts
    total_sent = Column(Integer, default=0)
    total_delivered = Column(Integer, default=0)
    total_failed = Column(Integer, default=0)
    total_opened = Column(Integer, default=0)  # For email/push
    total_clicked = Column(Integer, default=0)
    
    # Timing
    avg_delivery_time = Column(Float, nullable=True)  # In seconds
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("idx_stats_date_channel_type", "date", "channel", "notification_type"),
    )


# Placeholder for users table (would be imported from main app)
class User(Base):
    """Placeholder User model - would be imported from auth module."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(20), nullable=True)
    timezone = Column(String(50), default="UTC")
