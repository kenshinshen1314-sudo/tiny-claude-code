"""
Database models for the notification system.

This module contains all database models with optimized indexes,
proper foreign key constraints, and relationships.
"""
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, 
    ForeignKey, JSON, Index, Enum, Float, CheckConstraint,
    UniqueConstraint, ForeignKeyConstraint, Table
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


class User(Base):
    """User model with authentication and profile data."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=False, unique=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    phone = Column(String(20), nullable=True, unique=True)
    password_hash = Column(String(255), nullable=False)
    
    # Profile
    full_name = Column(String(255), nullable=True)
    timezone = Column(String(50), default="UTC")
    locale = Column(String(10), default="en")
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    role = Column(String(20), default="user", nullable=False)  # admin, moderator, user
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    preferences = relationship("NotificationPreference", back_populates="user", cascade="all, delete-orphan")
    device_tokens = relationship("DeviceToken", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_user_username_email", "username", "email"),
        CheckConstraint("role IN ('admin', 'moderator', 'user', 'guest')", name="check_user_role"),
    )


class Notification(Base):
    """Main notification table with optimized indexes."""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Notification details
    type = Column(Enum(NotificationType), nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    data = Column(JSON, default={})  # Additional data like action_url, image_url
    
    # Status tracking
    status = Column(Enum(NotificationStatus), default=NotificationStatus.PENDING, nullable=False, index=True)
    scheduled_at = Column(DateTime, nullable=True, index=True)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    read_at = Column(DateTime, nullable=True)
    
    # Metadata
    priority = Column(Integer, default=0, nullable=False)  # Higher = more urgent (-10 to 10)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notifications")
    logs = relationship("NotificationLog", back_populates="notification", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_notification_user_status", "user_id", "status"),
        Index("idx_notification_user_type", "user_id", "type"),
        Index("idx_notification_scheduled", "scheduled_at", "status"),
        Index("idx_notification_created", "created_at", "status"),
        Index("idx_notification_priority", "priority", "created_at"),
        CheckConstraint("priority >= -10 AND priority <= 10", name="check_priority_range"),
        CheckConstraint("retry_count >= 0 AND retry_count <= max_retries", name="check_retry_count"),
    )


class NotificationPreference(Base):
    """User notification preferences with unique constraint."""
    __tablename__ = "notification_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Preference settings
    channel = Column(Enum(NotificationChannel), nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False, index=True)
    enabled = Column(Boolean, default=True, nullable=False)
    frequency = Column(Enum(FrequencyType), default=FrequencyType.IMMEDIATE, nullable=False)
    
    # Quiet hours
    quiet_hours_start = Column(Integer, nullable=True)  # 0-23 hour
    quiet_hours_end = Column(Integer, nullable=True)  # 0-23 hour
    quiet_hours_timezone = Column(String(50), default="UTC")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="preferences")

    __table_args__ = (
        UniqueConstraint("user_id", "channel", "notification_type", name="uq_preference_user_channel_type"),
        Index("idx_preference_user_type", "user_id", "notification_type"),
        Index("idx_preference_enabled", "user_id", "enabled"),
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
    is_active = Column(Boolean, default=True, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_template_type_channel", "type", "channel"),
        Index("idx_template_active", "is_active", "type"),
    )


class NotificationLog(Base):
    """Delivery logs for notifications with comprehensive tracking."""
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Delivery details
    channel = Column(Enum(NotificationChannel), nullable=False)
    provider = Column(String(50), nullable=False)  # e.g., sendgrid, twilio, fcm
    provider_status = Column(String(50), nullable=True)  # Provider's status code
    external_id = Column(String(255), nullable=True, index=True)  # Provider's message ID
    status = Column(String(50), nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)
    
    # Retry tracking
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=3, nullable=False)
    next_retry_at = Column(DateTime, nullable=True)
    
    # Timing
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)
    read_at = Column(DateTime, nullable=True)
    
    # Additional data
    extra_data = Column(JSON, default={})

    # Relationships
    notification = relationship("Notification", back_populates="logs")

    __table_args__ = (
        Index("idx_log_notification_created", "notification_id", "created_at"),
        Index("idx_log_provider_status", "provider", "status"),
        Index("idx_log_external_id", "external_id"),
    )


class DeviceToken(Base):
    """Push notification device tokens with platform support."""
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Token details
    token = Column(String(512), nullable=False, unique=True, index=True)
    platform = Column(String(20), nullable=False)  # ios, android, web
    device_name = Column(String(100), nullable=True)
    device_model = Column(String(100), nullable=True)
    app_version = Column(String(20), nullable=True)
    os_version = Column(String(20), nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)
    last_used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="device_tokens")

    __table_args__ = (
        Index("idx_device_user_platform", "user_id", "platform"),
        Index("idx_device_user_active", "user_id", "is_active"),
        Index("idx_device_platform_active", "platform", "is_active"),
        CheckConstraint("platform IN ('ios', 'android', 'web', 'desktop')", name="check_platform"),
    )


class NotificationStats(Base):
    """Aggregated notification statistics for analytics."""
    __tablename__ = "notification_stats"

    id = Column(Integer, primary_key=True, index=True)
    
    # Stats dimensions
    date = Column(DateTime, nullable=False, index=True)
    channel = Column(Enum(NotificationChannel), nullable=False)
    notification_type = Column(Enum(NotificationType), nullable=False)
    
    # Counts
    total_created = Column(Integer, default=0, nullable=False)
    total_sent = Column(Integer, default=0, nullable=False)
    total_delivered = Column(Integer, default=0, nullable=False)
    total_failed = Column(Integer, default=0, nullable=False)
    total_cancelled = Column(Integer, default=0, nullable=False)
    total_opened = Column(Integer, default=0, nullable=False)  # For email/push
    total_clicked = Column(Integer, default=0, nullable=False)
    
    # Timing (in seconds)
    avg_delivery_time = Column(Float, nullable=True)
    min_delivery_time = Column(Float, nullable=True)
    max_delivery_time = Column(Float, nullable=True)
    
    # Error tracking
    error_rate = Column(Float, default=0.0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_stats_date_channel_type", "date", "channel", "notification_type", unique=True),
        Index("idx_stats_date_type", "date", "notification_type"),
    )


class ScheduledNotification(Base):
    """Scheduled notifications for batch sending."""
    __tablename__ = "scheduled_notifications"

    id = Column(Integer, primary_key=True, index=True)
    notification_id = Column(Integer, ForeignKey("notifications.id", ondelete="CASCADE"), nullable=False)
    
    # Schedule details
    scheduled_at = Column(DateTime, nullable=False, index=True)
    timezone = Column(String(50), default="UTC")
    
    # Recurrence
    recurrence = Column(String(50), nullable=True)  # daily, weekly, monthly
    recurrence_rule = Column(JSON, nullable=True)  # RRULE format
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    sent_count = Column(Integer, default=0)
    max_send_count = Column(Integer, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_sent_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_scheduled_active", "is_active", "scheduled_at"),
        Index("idx_scheduled_recurrence", "recurrence", "is_active"),
    )


class NotificationGroup(Base):
    """Groups for batch notifications."""
    __tablename__ = "notification_groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    
    # Filter criteria
    user_filter = Column(JSON, nullable=True)  # Filter criteria for users
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_group_active", "is_active"),
    )


# Association table for notification groups and users
notification_group_members = Table(
    'notification_group_members',
    Base.metadata,
    Column('group_id', Integer, ForeignKey('notification_groups.id', ondelete='CASCADE'), primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('added_at', DateTime, default=datetime.utcnow, nullable=False),
    Index("idx_group_member", "group_id", "user_id", unique=True)
)


# Migration helper function
def get_create_tables_sql() -> List[str]:
    """
    Get SQL statements for creating all tables.
    
    Returns:
        List of CREATE TABLE SQL statements
    """
    # This would generate SQL for all tables above
    # Placeholder for migration scripts
    return [
        "-- Run: python -m sqlalchemy.ext.automap to generate models",
        "-- Or use: alembic revision --autogenerate -m 'Initial migration'"
    ]


def optimize_existing_tables(connection):
    """
    Optimize existing database tables by adding missing indexes.
    
    Args:
        connection: Database connection
        
    This function adds indexes to existing tables without migrations.
    """
    indexes_to_add = [
        # Notifications
        "CREATE INDEX IF NOT EXISTS idx_notif_user_priority ON notifications(user_id, priority DESC)",
        "CREATE INDEX IF NOT EXISTS idx_notif_type_status ON notifications(type, status)",
        
        # Logs
        "CREATE INDEX IF NOT EXISTS idx_log_created_status ON notification_logs(created_at, status)",
        
        # Stats
        "CREATE INDEX IF NOT EXISTS idx_stats_error_rate ON notification_stats(error_rate)",
    ]
    
    for sql in indexes_to_add:
        try:
            connection.execute(sql)
        except Exception as e:
            logger.warning(f"Could not create index: {e}")
