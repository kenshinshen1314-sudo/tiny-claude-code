"""
User preferences service.
Manages user notification preferences.
"""
from datetime import datetime
from typing import List, Dict, Any, Optional

from ..models import (
    NotificationPreference, NotificationChannel,
    NotificationType, FrequencyType, User
)


class PreferenceService:
    """Service for managing user notification preferences."""
    
    def __init__(self, db_session=None):
        self.db = db_session
    
    async def get_preferences(
        self,
        user_id: int
    ) -> Dict[str, Dict[str, Any]]:
        """
        Get all notification preferences for a user.
        
        Returns:
            Dictionary of notification_type -> channel -> preference
        """
        # In production, would query database:
        # prefs = self.db.query(NotificationPreference).filter(
        #     NotificationPreference.user_id == user_id
        # ).all()
        
        # Mock data
        prefs = [
            NotificationPreference(
                id=1,
                user_id=user_id,
                channel=NotificationChannel.EMAIL,
                notification_type=NotificationType.ALERT,
                enabled=True,
                frequency=FrequencyType.IMMEDIATE,
                created_at=datetime.utcnow()
            ),
            NotificationPreference(
                id=2,
                user_id=user_id,
                channel=NotificationChannel.EMAIL,
                notification_type=NotificationType.MARKETING,
                enabled=True,
                frequency=FrequencyType.DAILY_DIGEST,
                created_at=datetime.utcnow()
            ),
            NotificationPreference(
                id=3,
                user_id=user_id,
                channel=NotificationChannel.PUSH,
                notification_type=NotificationType.ALERT,
                enabled=True,
                frequency=FrequencyType.IMMEDIATE,
                created_at=datetime.utcnow()
            )
        ]
        
        # Organize by type and channel
        result = {}
        for pref in prefs:
            type_key = pref.notification_type.value
            channel_key = pref.channel.value
            
            if type_key not in result:
                result[type_key] = {}
            
            result[type_key][channel_key] = {
                "enabled": pref.enabled,
                "frequency": pref.frequency.value
            }
        
        return result
    
    async def update_preference(
        self,
        user_id: int,
        notification_type: NotificationType,
        channel: NotificationChannel,
        enabled: bool,
        frequency: FrequencyType = FrequencyType.IMMEDIATE
    ) -> NotificationPreference:
        """
        Update a specific notification preference.
        
        Args:
            user_id: The user
            notification_type: Type of notification
            channel: Notification channel
            enabled: Whether notifications are enabled
            frequency: Delivery frequency
            
        Returns:
            Updated preference
        """
        # In production:
        # pref = self.db.query(NotificationPreference).filter(
        #     NotificationPreference.user_id == user_id,
        #     NotificationPreference.notification_type == notification_type,
        #     NotificationPreference.channel == channel
        # ).first()
        #
        # if pref:
        #     pref.enabled = enabled
        #     pref.frequency = frequency
        #     pref.updated_at = datetime.utcnow()
        # else:
        #     pref = NotificationPreference(
        #         user_id=user_id,
        #         notification_type=notification_type,
        #         channel=channel,
        #         enabled=enabled,
        #         frequency=frequency
        #     )
        #     self.db.add(pref)
        #
        # self.db.commit()
        
        # Mock response
        return NotificationPreference(
            user_id=user_id,
            notification_type=notification_type,
            channel=channel,
            enabled=enabled,
            frequency=frequency,
            updated_at=datetime.utcnow()
        )
    
    async def update_bulk(
        self,
        user_id: int,
        preferences: Dict[str, Dict[str, Dict[str, Any]]]
    ) -> List[NotificationPreference]:
        """
        Update multiple preferences at once.
        
        Args:
            user_id: The user
            preferences: Nested dict of type -> channel -> settings
            
        Returns:
            List of updated preferences
        """
        updated = []
        
        for type_str, channels in preferences.items():
            notification_type = NotificationType(type_str)
            
            for channel_str, settings in channels.items():
                channel = NotificationChannel(channel_str)
                
                pref = await self.update_preference(
                    user_id=user_id,
                    notification_type=notification_type,
                    channel=channel,
                    enabled=settings.get("enabled", True),
                    frequency=FrequencyType(
                        settings.get("frequency", "immediate")
                    )
                )
                updated.append(pref)
        
        return updated
    
    async def enable_all_channels(
        self,
        user_id: int,
        notification_type: Optional[NotificationType] = None
    ) -> None:
        """Enable all channels for a notification type."""
        # In production, would update database
        
        channels = [NotificationChannel.EMAIL, NotificationChannel.SMS, NotificationChannel.PUSH]
        
        for channel in channels:
            await self.update_preference(
                user_id=user_id,
                notification_type=notification_type or NotificationType.ALERT,
                channel=channel,
                enabled=True,
                frequency=FrequencyType.IMMEDIATE
            )
    
    async def disable_all(
        self,
        user_id: int,
        notification_type: Optional[NotificationType] = None
    ) -> None:
        """Disable all notifications for a user."""
        # In production, would update database
        
        for channel in [NotificationChannel.EMAIL, NotificationChannel.SMS, NotificationChannel.PUSH]:
            await self.update_preference(
                user_id=user_id,
                notification_type=notification_type or NotificationType.ALERT,
                channel=channel,
                enabled=False,
                frequency=FrequencyType.OFF
            )
    
    async def can_send(
        self,
        user_id: int,
        notification_type: NotificationType,
        channel: NotificationChannel
    ) -> bool:
        """
        Check if a notification can be sent based on preferences.
        
        Considers:
        - Is the channel enabled for this notification type?
        - Is it within quiet hours?
        - Is the frequency setting respected?
        """
        # In production, would query database and check settings
        
        # Simplified check - in production would check frequency timing
        prefs = await self.get_preferences(user_id)
        
        type_prefs = prefs.get(notification_type.value, {})
        channel_prefs = type_prefs.get(channel.value, {})
        
        return channel_prefs.get("enabled", True)
    
    async def get_unsubscribe_url(self, user_id: int) -> str:
        """Generate unsubscribe URL for user."""
        # In production, would generate a signed URL
        return f"https://example.com/unsubscribe/{user_id}"
    
    async def unsubscribe_all(self, user_id: int) -> None:
        """Unsubscribe user from all notifications."""
        await self.disable_all(user_id)
