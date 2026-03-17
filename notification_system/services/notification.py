"""
Main notification service.
Orchestrates sending notifications across different channels.
"""
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from ..models import (
    Notification, NotificationType, NotificationChannel,
    NotificationStatus, NotificationPreference, FrequencyType,
    NotificationLog, DeviceToken, User
)
from ..adapters.base import NotificationResult, BatchResult
from ..adapters.factory import NotificationAdapterFactory


@dataclass
class SendOptions:
    """Options for sending notifications."""
    scheduled_at: Optional[datetime] = None
    priority: int = 0
    metadata: Optional[Dict[str, Any]] = None
    retry_count: int = 3
    retry_delay: int = 60  # seconds


class NotificationService:
    """Main notification service."""
    
    def __init__(
        self,
        adapter_configs: Optional[Dict[str, Dict[str, Any]]] = None,
        db_session=None  # Would be SQLAlchemy session
    ):
        self.adapters = NotificationAdapterFactory.create_all(adapter_configs)
        self.db = db_session
        
        # Default retry configuration
        self.max_retries = 3
        self.retry_delays = [60, 300, 900]  # 1min, 5min, 15min
    
    async def send(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        body: str,
        channels: Optional[List[NotificationChannel]] = None,
        data: Optional[Dict[str, Any]] = None,
        options: Optional[SendOptions] = None
    ) -> Dict[str, NotificationResult]:
        """
        Send a notification to a user across specified channels.
        
        Args:
            user_id: The user to notify
            notification_type: Type of notification
            title: Notification title
            body: Notification body
            channels: List of channels to use (default: all enabled)
            data: Additional data (links, images, etc.)
            options: Send options (scheduling, priority, etc.)
            
        Returns:
            Dictionary of channel -> result
        """
        options = options or SendOptions()
        
        # Get user preferences
        preferences = await self._get_user_preferences(user_id, notification_type)
        
        # Determine which channels to use
        if channels is None:
            channels = self._determine_channels(preferences, notification_type)
        
        results = {}
        
        for channel in channels:
            # Check if channel is enabled for this notification type
            pref = self._get_channel_preference(preferences, channel)
            if pref and not pref.enabled:
                continue
            
            # Get recipient based on channel
            recipient = await self._get_recipient(user_id, channel)
            if not recipient:
                results[channel] = NotificationResult(
                    success=False,
                    provider=channel.value,
                    error_message=f"No {channel.value} address for user"
                )
                continue
            
            # Send via adapter
            result = await self._send_via_channel(
                channel, recipient, title, body, data, options
            )
            results[channel] = result
            
            # Log the result
            await self._log_notification(
                user_id, channel, notification_type, title, body, result
            )
        
        return results
    
    async def send_batch(
        self,
        notifications: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> Dict[str, Any]:
        """
        Send multiple notifications in batches.
        
        Args:
            notifications: List of notification data
            batch_size: Number of notifications per batch
            
        Returns:
            Batch result summary
        """
        results = {
            "total": len(notifications),
            "successful": 0,
            "failed": 0,
            "by_channel": {}
        }
        
        for i in range(0, len(notifications), batch_size):
            batch = notifications[i:i + batch_size]
            
            # Process batch
            tasks = [
                self.send(
                    user_id=n["user_id"],
                    notification_type=n["type"],
                    title=n["title"],
                    body=n["body"],
                    data=n.get("data"),
                    channels=n.get("channels")
                )
                for n in batch
            ]
            
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in batch_results:
                if isinstance(result, Exception):
                    results["failed"] += 1
                else:
                    for channel, channel_result in result.items():
                        if channel_result.success:
                            results["successful"] += 1
                        else:
                            results["failed"] += 1
                        
                        results["by_channel"][channel] = (
                            results["by_channel"].get(channel, 0) + 
                            (1 if channel_result.success else 0)
                        )
        
        return results
    
    async def schedule(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        body: str,
        scheduled_at: datetime,
        channels: Optional[List[NotificationChannel]] = None,
        data: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Schedule a notification for future delivery.
        
        Args:
            user_id: The user to notify
            notification_type: Type of notification
            title: Notification title
            body: Notification body
            scheduled_at: When to send the notification
            channels: Channels to use
            data: Additional data
            
        Returns:
            Notification ID
        """
        # Create pending notification record
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            channel=channels[0] if channels else NotificationChannel.EMAIL,
            title=title,
            body=body,
            data=data or {},
            status=NotificationStatus.SCHEDULED,
            scheduled_at=scheduled_at,
            created_at=datetime.utcnow()
        )
        
        # In production, would save to database:
        # self.db.add(notification)
        # self.db.commit()
        
        return notification.id
    
    async def cancel(self, notification_id: int) -> bool:
        """Cancel a scheduled notification."""
        # In production, would update database:
        # notification = self.db.query(Notification).get(notification_id)
        # if notification and notification.status == NotificationStatus.SCHEDULED:
        #     notification.status = NotificationStatus.CANCELLED
        #     self.db.commit()
        #     return True
        return True
    
    async def retry_failed(self, notification_id: int) -> NotificationResult:
        """Retry a failed notification."""
        # Would fetch notification and attempt resend
        return NotificationResult(
            success=True,
            provider="retry",
            metadata={"notification_id": notification_id}
        )
    
    # Private methods
    
    async def _send_via_channel(
        self,
        channel: NotificationChannel,
        recipient: str,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]],
        options: SendOptions
    ) -> NotificationResult:
        """Send notification via specific channel adapter."""
        adapter = self.adapters.get(channel.value)
        
        if not adapter:
            return NotificationResult(
                success=False,
                provider=channel.value,
                error_message=f"No adapter for channel: {channel.value}"
            )
        
        # For scheduled notifications, just create record
        if options.scheduled_at and options.scheduled_at > datetime.utcnow():
            return NotificationResult(
                success=True,
                provider=channel.value,
                metadata={"scheduled": True}
            )
        
        # Send immediately
        try:
            return await adapter.send(
                recipient=recipient,
                subject=title,
                body=body,
                data=data
            )
        except Exception as e:
            return NotificationResult(
                success=False,
                provider=channel.value,
                error_message=str(e),
                error_code="SEND_ERROR"
            )
    
    async def _get_user_preferences(
        self,
        user_id: int,
        notification_type: NotificationType
    ) -> List[NotificationPreference]:
        """Get user notification preferences."""
        # In production, would query database:
        # return self.db.query(NotificationPreference).filter(
        #     NotificationPreference.user_id == user_id
        # ).all()
        
        # Return default preferences
        return [
            NotificationPreference(
                user_id=user_id,
                channel=NotificationChannel.EMAIL,
                notification_type=notification_type,
                enabled=True,
                frequency=FrequencyType.IMMEDIATE
            ),
            NotificationPreference(
                user_id=user_id,
                channel=NotificationChannel.SMS,
                notification_type=notification_type,
                enabled=False,
                frequency=FrequencyType.OFF
            ),
            NotificationPreference(
                user_id=user_id,
                channel=NotificationChannel.PUSH,
                notification_type=notification_type,
                enabled=True,
                frequency=FrequencyType.IMMEDIATE
            )
        ]
    
    def _determine_channels(
        self,
        preferences: List[NotificationPreference],
        notification_type: NotificationType
    ) -> List[NotificationChannel]:
        """Determine which channels to use based on preferences."""
        channels = []
        
        for pref in preferences:
            if pref.enabled and pref.frequency != FrequencyType.OFF:
                channels.append(pref.channel)
        
        return channels
    
    def _get_channel_preference(
        self,
        preferences: List[NotificationPreference],
        channel: NotificationChannel
    ) -> Optional[NotificationPreference]:
        """Get preference for specific channel."""
        for pref in preferences:
            if pref.channel == channel:
                return pref
        return None
    
    async def _get_recipient(
        self,
        user_id: int,
        channel: NotificationChannel
    ) -> Optional[str]:
        """Get recipient address for channel."""
        # In production, would query user and device tokens
        # For email
        if channel == NotificationChannel.EMAIL:
            # return self.db.query(User).get(user_id).email
            return f"user{user_id}@example.com"
        
        # For SMS
        elif channel == NotificationChannel.SMS:
            # return self.db.query(User).get(user_id).phone
            return None
        
        # For push - return device token
        elif channel == NotificationChannel.PUSH:
            # tokens = self.db.query(DeviceToken).filter(
            #     DeviceToken.user_id == user_id,
            #     DeviceToken.is_active == True
            # ).all()
            # return tokens[0].token if tokens else None
            return None
        
        return None
    
    async def _log_notification(
        self,
        user_id: int,
        channel: NotificationChannel,
        notification_type: NotificationType,
        title: str,
        body: str,
        result: NotificationResult
    ) -> None:
        """Log notification delivery result."""
        log = NotificationLog(
            notification_id=0,  # Would be actual ID
            channel=channel,
            provider=result.provider,
            external_id=result.external_id,
            status="sent" if result.success else "failed",
            error_message=result.error_message,
            error_code=result.error_code,
            attempts=1
        )
        
        # In production, would save to database
        # self.db.add(log)
        # self.db.commit()
