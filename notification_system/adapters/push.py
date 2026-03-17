"""
Push notification adapter.
Supports Firebase Cloud Messaging (FCM) and Apple Push Notification Service (APNS).
"""
from typing import Optional, Dict, Any, List
from .base import (
    BaseNotificationAdapter, 
    NotificationResult, 
    ProviderType
)


class PushAdapter(BaseNotificationAdapter):
    """Push notification adapter supporting multiple providers."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider = config.get("provider", ProviderType.FCM.value)
        self.provider_name = self.provider
        
        # Initialize the appropriate provider client
        if self.provider == ProviderType.FCM.value:
            self._init_fcm()
        elif self.provider == ProviderType.APNS.value:
            self._init_apns()
        else:
            raise ValueError(f"Unsupported push provider: {self.provider}")
    
    def _init_fcm(self):
        """Initialize Firebase Cloud Messaging."""
        # In production, would use:
        # import firebase_admin
        # from firebase_admin import messaging
        self._client = None
        self.credentials_path = self.config.get("fcm_credentials_path")
    
    def _init_apns(self):
        """Initialize Apple Push Notification Service."""
        # In production, would use:
        # from apns2 import client, payload
        self._client = None
        self.bundle_id = self.config.get("apns_bundle_id", "com.example.app")
        self.team_id = self.config.get("apns_team_id")
    
    async def send(
        self,
        recipient: str,  # Device token
        subject: Optional[str],  # Notification title
        body: str,
        html: Optional[str] = None,  # Not used for push
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> NotificationResult:
        """Send a push notification."""
        # Validate token first
        if not await self.validate_recipient(recipient):
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=f"Invalid device token: {recipient}",
                error_code="INVALID_TOKEN"
            )
        
        # Build notification payload
        notification = {
            "title": subject or "Notification",
            "body": body,
        }
        
        # Add additional data
        custom_data = data or {}
        
        try:
            if self.provider == ProviderType.FCM.value:
                return await self._send_via_fcm(recipient, notification, custom_data)
            elif self.provider == ProviderType.APNS.value:
                return await self._send_via_apns(recipient, notification, custom_data, **kwargs)
        except Exception as e:
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=str(e),
                error_code="SEND_ERROR"
            )
    
    def _build_fcm_payload(
        self,
        notification: Dict[str, str],
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build FCM message payload."""
        return {
            "notification": notification,
            "data": data,
            "android": {
                "priority": "high",
                "notification": {
                    "channel_id": "default"
                }
            },
            "apns": {
                "payload": {
                    "aps": {
                        "sound": "default"
                    }
                }
            }
        }
    
    async def _send_via_fcm(
        self,
        token: str,
        notification: Dict[str, str],
        data: Dict[str, Any]
    ) -> NotificationResult:
        """Send push notification via FCM."""
        # In production:
        # message = messaging.Message(
        #     notification=messaging.Notification(
        #         title=notification["title"],
        #         body=notification["body"]
        #     ),
        #     token=token,
        #     data=data
        # )
        # response = messaging.send(message)
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"fcm_{token[:20]}",
            metadata={
                "provider": "fcm",
                "token": token[:20] + "...",
                "notification": notification
            }
        )
    
    def _build_apns_payload(
        self,
        notification: Dict[str, str],
        data: Dict[str, Any],
        **kwargs
    ) -> Dict[str, Any]:
        """Build APNs payload."""
        aps = {
            "alert": {
                "title": notification["title"],
                "body": notification["body"]
            },
            "sound": "default",
            "badge": kwargs.get("badge", 1)
        }
        
        if kwargs.get("thread_id"):
            aps["thread-id"] = kwargs["thread_id"]
        
        return {
            "aps": aps,
            "data": data
        }
    
    async def _send_via_apns(
        self,
        token: str,
        notification: Dict[str, str],
        data: Dict[str, Any],
        **kwargs
    ) -> NotificationResult:
        """Send push notification via APNs."""
        # In production:
        # payload = payload.Payload(
        #     custom=data,
        #     alert=notification["body"],
        #     badge=kwargs.get("badge", 1),
        #     sound="default"
        # )
        # client = APNsClient(self.bundle_id, self.team_id)
        # client.send(token, payload)
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"apns_{token[:20]}",
            metadata={
                "provider": "apns",
                "token": token[:20] + "...",
                "notification": notification
            }
        )
    
    async def validate_recipient(self, recipient: str) -> bool:
        """Validate device token format."""
        # Basic token validation - in reality depends on provider
        # FCM tokens are typically longer (152+ chars)
        # APNs tokens are 64 chars (hex)
        if not recipient:
            return False
        
        # FCM token: alphanumeric, often quite long
        if len(recipient) < 32:
            return False
        
        return True
    
    async def send_batch(
        self,
        tokens: List[str],
        subject: Optional[str],
        body: str,
        html: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> "BatchResult":
        """Send to multiple device tokens."""
        from .base import BatchResult
        
        results = []
        errors = []
        
        # For push notifications, use multicast for efficiency
        if self.provider == ProviderType.FCM.value:
            return await self._send_multicast_fcm(tokens, subject, body, data)
        
        # Fall back to individual sends for APNs or other providers
        for token in tokens:
            result = await self.send(token, subject, body, None, data, **kwargs)
            results.append(result)
            if not result.success:
                errors.append(f"{token[:20]}: {result.error_message}")
        
        successful = sum(1 for r in results if r.success)
        return BatchResult(
            total=len(tokens),
            successful=successful,
            failed=len(tokens) - successful,
            results=results,
            errors=errors
        )
    
    async def _send_multicast_fcm(
        self,
        tokens: List[str],
        title: Optional[str],
        body: str,
        data: Optional[Dict[str, Any]]
    ) -> "BatchResult":
        """Send to multiple tokens using FCM multicast."""
        from .base import BatchResult
        
        # In production:
        # message = messaging.MulticastMessage(
        #     tokens=tokens,
        #     notification=messaging.Notification(title=title, body=body),
        #     data=data
        # )
        # response = messaging.send_multicast(message)
        
        # Simulated response
        results = [
            NotificationResult(
                success=True,
                provider=self.provider_name,
                external_id=f"fcm_{token[:20]}",
                metadata={"provider": "fcm"}
            )
            for token in tokens
        ]
        
        return BatchResult(
            total=len(tokens),
            successful=len(tokens),
            failed=0,
            results=results,
            errors=[]
        )


class PushNotificationBuilder:
    """Builder for push notification payloads."""
    
    def __init__(self):
        self._title: Optional[str] = None
        self._body: Optional[str] = None
        self._data: Dict[str, Any] = {}
        self._badge: Optional[int] = None
        self._sound: str = "default"
        self._thread_id: Optional[str] = None
        self._image_url: Optional[str] = None
    
    def set_title(self, title: str) -> "PushNotificationBuilder":
        self._title = title
        return self
    
    def set_body(self, body: str) -> "PushNotificationBuilder":
        self._body = body
        return self
    
    def set_data(self, data: Dict[str, Any]) -> "PushNotificationBuilder":
        self._data = data
        return self
    
    def add_data(self, key: str, value: Any) -> "PushNotificationBuilder":
        self._data[key] = value
        return self
    
    def set_badge(self, badge: int) -> "PushNotificationBuilder":
        self._badge = badge
        return self
    
    def set_sound(self, sound: str) -> "PushNotificationBuilder":
        self._sound = sound
        return self
    
    def set_thread_id(self, thread_id: str) -> "PushNotificationBuilder":
        self._thread_id = thread_id
        return self
    
    def set_image(self, url: str) -> "PushNotificationBuilder":
        self._image_url = url
        return self
    
    def build(self) -> tuple[Dict[str, str], Dict[str, Any]]:
        notification = {
            "title": self._title or "Notification",
            "body": self._body or ""
        }
        
        if self._image_url:
            notification["image"] = self._image_url
        
        return notification, self._data
