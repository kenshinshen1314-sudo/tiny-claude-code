"""
Adapter factory for creating notification adapters.
"""
from typing import Dict, Any, Optional
from .base import BaseNotificationAdapter, ProviderType
from .email import EmailAdapter
from .sms import SMSAdapter
from .push import PushAdapter


class NotificationAdapterFactory:
    """Factory for creating notification adapters."""
    
    # Provider configurations
    ADAPTER_CLASSES = {
        ProviderType.SENDGRID.value: EmailAdapter,
        ProviderType.AWS_SES.value: EmailAdapter,
        ProviderType.TWILIO.value: SMSAdapter,
        ProviderType.AWS_SNS.value: SMSAdapter,
        ProviderType.FCM.value: PushAdapter,
        ProviderType.APNS.value: PushAdapter,
    }
    
    # Default configurations
    DEFAULT_CONFIG = {
        "email": {
            "provider": ProviderType.SENDGRID.value,
            "from_email": "noreply@example.com",
            "from_name": "Notification System"
        },
        "sms": {
            "provider": ProviderType.TWILIO.value,
            "sender_id": "NOTIFY"
        },
        "push": {
            "provider": ProviderType.FCM.value
        }
    }
    
    @classmethod
    def create(
        cls,
        channel: str,
        config: Optional[Dict[str, Any]] = None
    ) -> BaseNotificationAdapter:
        """
        Create a notification adapter for the specified channel.
        
        Args:
            channel: The notification channel (email, sms, push)
            config: Provider-specific configuration
            
        Returns:
            Configured notification adapter
        """
        # Merge provided config with defaults
        adapter_config = {**cls.DEFAULT_CONFIG.get(channel, {}), **(config or {})}
        
        # Get the adapter class
        provider = adapter_config.get("provider")
        adapter_class = cls.ADAPTER_CLASSES.get(provider)
        
        if not adapter_class:
            raise ValueError(f"No adapter found for provider: {provider}")
        
        return adapter_class(adapter_config)
    
    @classmethod
    def create_all(
        cls,
        configs: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> Dict[str, BaseNotificationAdapter]:
        """
        Create all notification adapters.
        
        Args:
            configs: Optional configurations for each channel
            
        Returns:
            Dictionary of channel -> adapter
        """
        configs = configs or {}
        adapters = {}
        
        for channel in ["email", "sms", "push"]:
            try:
                adapters[channel] = cls.create(channel, configs.get(channel))
            except Exception as e:
                print(f"Warning: Failed to create {channel} adapter: {e}")
        
        return adapters
    
    @classmethod
    def get_available_providers(cls) -> Dict[str, list]:
        """Get list of available providers for each channel."""
        providers = {
            "email": [ProviderType.SENDGRID.value, ProviderType.AWS_SES.value],
            "sms": [ProviderType.TWILIO.value, ProviderType.AWS_SNS.value],
            "push": [ProviderType.FCM.value, ProviderType.APNS.value]
        }
        return providers
