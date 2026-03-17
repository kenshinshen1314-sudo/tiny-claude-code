"""
SMS notification adapter.
Supports Twilio and AWS SNS.
"""
import re
from typing import Optional, Dict, Any, List
from .base import (
    BaseNotificationAdapter, 
    NotificationResult, 
    ProviderType
)


class SMSAdapter(BaseNotificationAdapter):
    """SMS notification adapter supporting multiple providers."""
    
    # SMS character limits
    SINGLE_SMS_LIMIT = 160
    CONCATENATED_LIMIT = 153  # Per segment when concatenated
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider = config.get("provider", ProviderType.TWILIO.value)
        self.provider_name = self.provider
        self.sender_id = config.get("sender_id", "NOTIFY")
        
        # Initialize the appropriate provider client
        if self.provider == ProviderType.TWILIO.value:
            self._init_twilio()
        elif self.provider == ProviderType.AWS_SNS.value:
            self._init_aws_sns()
        else:
            raise ValueError(f"Unsupported SMS provider: {self.provider}")
    
    def _init_twilio(self):
        """Initialize Twilio client."""
        # In production, would use: from twilio.rest import Client
        self._client = None
        self.account_sid = self.config.get("twilio_account_sid", "")
        self.auth_token = self.config.get("twilio_auth_token", "")
    
    def _init_aws_sns(self):
        """Initialize AWS SNS client."""
        # In production, would use: import boto3
        self._client = None
        self.region = self.config.get("aws_region", "us-east-1")
    
    async def send(
        self,
        recipient: str,
        subject: Optional[str],  # Not used for SMS, but included for interface compatibility
        body: str,
        html: Optional[str] = None,  # Not used for SMS
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> NotificationResult:
        """Send an SMS notification."""
        # Validate recipient first
        if not await self.validate_recipient(recipient):
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=f"Invalid phone number: {recipient}",
                error_code="INVALID_RECIPIENT"
            )
        
        # Handle message length
        segments = self._calculate_segments(body)
        
        try:
            if self.provider == ProviderType.TWILIO.value:
                return await self._send_via_twilio(recipient, body, segments, data)
            elif self.provider == ProviderType.AWS_SNS.value:
                return await self._send_via_sns(recipient, body, segments, data)
        except Exception as e:
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=str(e),
                error_code="SEND_ERROR"
            )
    
    def _calculate_segments(self, message: str) -> int:
        """Calculate number of SMS segments needed."""
        if len(message) <= self.SINGLE_SMS_LIMIT:
            return 1
        # Concatenated SMS uses 153 chars per segment
        return (len(message) + self.CONCATENATED_LIMIT - 1) // self.CONCATENATED_LIMIT
    
    def _truncate_message(self, message: str, max_length: Optional[int] = None) -> str:
        """Truncate message to fit within SMS limits."""
        if max_length is None:
            max_length = self.SINGLE_SMS_LIMIT * 10  # Allow up to 10 segments
        
        if len(message) > max_length:
            return message[:max_length - 3] + "..."
        return message
    
    async def _send_via_twilio(
        self,
        recipient: str,
        body: str,
        segments: int,
        data: Optional[Dict[str, Any]]
    ) -> NotificationResult:
        """Send SMS via Twilio."""
        # In production:
        # message = self._client.messages.create(
        #     body=body,
        #     from_=self.sender_id,
        #     to=recipient
        # )
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"twilio_{recipient}_{hash(body)}",
            metadata={
                "provider": "twilio",
                "to": recipient,
                "segments": segments,
                "char_count": len(body)
            }
        )
    
    async def _send_via_sns(
        self,
        recipient: str,
        body: str,
        segments: int,
        data: Optional[Dict[str, Any]]
    ) -> NotificationResult:
        """Send SMS via AWS SNS."""
        # In production:
        # client = boto3.client('sns', region_name=self.region)
        # response = client.publish(
        #     PhoneNumber=recipient,
        #     Message=body,
        #     MessageAttributes={
        #         'AWS.SNS.SMS.SMSType': 'Transactional'
        #     }
        # )
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"sns_{recipient}_{hash(body)}",
            metadata={
                "provider": "aws_sns",
                "to": recipient,
                "segments": segments
            }
        )
    
    async def validate_recipient(self, recipient: str) -> bool:
        """Validate phone number format (E.164 format)."""
        # E.164 format: +[country code][number]
        pattern = r'^\+[1-9]\d{1,14}$'
        
        # First, normalize the number by removing common formatting
        normalized = re.sub(r'[\s\-\(\)]', '', recipient)
        
        return bool(re.match(pattern, normalized))
    
    async def get_status(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Get SMS delivery status."""
        # In production, would call provider's API
        return {
            "external_id": external_id,
            "status": "delivered",
            "timestamp": None
        }
    
    async def cancel(self, external_id: str) -> bool:
        """Cancel a scheduled SMS."""
        # Twilio supports message cancellation
        # In production:
        # self._client.messages(external_id.replace('twilio_', '')).delete()
        return False


class SMSTemplateRenderer:
    """Render SMS templates with variables."""
    
    def __init__(self):
        self.max_length = 160
    
    def render(
        self,
        template: str,
        variables: Dict[str, Any]
    ) -> str:
        """Render an SMS template."""
        # Simple template rendering
        result = template
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        
        # Truncate if necessary
        if len(result) > self.max_length * 10:
            result = result[:self.max_length * 10 - 3] + "..."
        
        return result
    
    def should_use_concatenation(self, message: str) -> bool:
        """Check if message should be sent as concatenated SMS."""
        return len(message) > self.SINGLE_SMS_LIMIT
