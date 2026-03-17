"""
Base notification adapter interface.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from enum import Enum


class ProviderType(str, Enum):
    """Notification provider types."""
    SENDGRID = "sendgrid"
    AWS_SES = "aws_ses"
    TWILIO = "twilio"
    AWS_SNS = "aws_sns"
    FCM = "fcm"
    APNS = "apns"


@dataclass
class NotificationResult:
    """Result of a notification send attempt."""
    success: bool
    provider: str
    external_id: Optional[str] = None
    error_message: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class BatchResult:
    """Result of a batch notification send."""
    total: int
    successful: int
    failed: int
    results: List[NotificationResult]
    errors: List[str]


class BaseNotificationAdapter(ABC):
    """Base class for notification adapters."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provider_name = "base"
    
    @abstractmethod
    async def send(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        html: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> NotificationResult:
        """
        Send a single notification.
        
        Args:
            recipient: Email address, phone number, or device token
            subject: Subject line (for email)
            body: Notification body
            html: HTML version (for email)
            data: Additional data like images, links, etc.
            
        Returns:
            NotificationResult with delivery status
        """
        pass
    
    async def send_batch(
        self,
        recipients: List[str],
        subject: Optional[str],
        body: str,
        html: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> BatchResult:
        """Send to multiple recipients."""
        results = []
        errors = []
        
        for recipient in recipients:
            result = await self.send(recipient, subject, body, html, data, **kwargs)
            results.append(result)
            if not result.success:
                errors.append(f"{recipient}: {result.error_message}")
        
        successful = sum(1 for r in results if r.success)
        return BatchResult(
            total=len(recipients),
            successful=successful,
            failed=len(recipients) - successful,
            results=results,
            errors=errors
        )
    
    @abstractmethod
    async def validate_recipient(self, recipient: str) -> bool:
        """Validate recipient format."""
        pass
    
    async def get_status(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Get delivery status from provider."""
        return None
    
    async def cancel(self, external_id: str) -> bool:
        """Cancel a scheduled notification."""
        return False
