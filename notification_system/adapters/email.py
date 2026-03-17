"""
Email notification adapter.
Supports SendGrid and AWS SES.
"""
import re
from typing import Optional, Dict, Any
from .base import (
    BaseNotificationAdapter, 
    NotificationResult, 
    ProviderType
)


class EmailAdapter(BaseNotificationAdapter):
    """Email notification adapter supporting multiple providers."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider = config.get("provider", ProviderType.SENDGRID.value)
        self.provider_name = self.provider
        self.from_email = config.get("from_email", "noreply@example.com")
        self.from_name = config.get("from_name", "Notification System")
        
        # Initialize the appropriate provider client
        if self.provider == ProviderType.SENDGRID.value:
            self._init_sendgrid()
        elif self.provider == ProviderType.AWS_SES.value:
            self._init_aws_ses()
        else:
            raise ValueError(f"Unsupported email provider: {self.provider}")
    
    def _init_sendgrid(self):
        """Initialize SendGrid client."""
        # In production, would use: from sendgrid import SendGridAPIClient
        self._client = None
        self.api_key = self.config.get("sendgrid_api_key", "")
    
    def _init_aws_ses(self):
        """Initialize AWS SES client."""
        # In production, would use: import boto3
        self._client = None
        self.region = self.config.get("aws_region", "us-east-1")
    
    async def send(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        html: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> NotificationResult:
        """Send an email notification."""
        # Validate recipient first
        if not await self.validate_recipient(recipient):
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=f"Invalid email address: {recipient}",
                error_code="INVALID_RECIPIENT"
            )
        
        try:
            if self.provider == ProviderType.SENDGRID.value:
                return await self._send_via_sendgrid(recipient, subject, body, html, data)
            elif self.provider == ProviderType.AWS_SES.value:
                return await self._send_via_ses(recipient, subject, body, html, data)
        except Exception as e:
            return NotificationResult(
                success=False,
                provider=self.provider_name,
                error_message=str(e),
                error_code="SEND_ERROR"
            )
    
    async def _send_via_sendgrid(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        html: Optional[str],
        data: Optional[Dict[str, Any]]
    ) -> NotificationResult:
        """Send email via SendGrid."""
        # Mock implementation - in production would call SendGrid API
        # message = Mail(
        #     from_email=Email(self.from_email, self.from_name),
        #     to_emails=recipient,
        #     subject=subject or "Notification",
        #     html_content=html or body
        # )
        # response = self._client.send(message)
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"sg_{recipient}_{hash(subject or '')}",
            metadata={"provider": "sendgrid", "to": recipient}
        )
    
    async def _send_via_ses(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        html: Optional[str],
        data: Optional[Dict[str, Any]]
    ) -> NotificationResult:
        """Send email via AWS SES."""
        # Mock implementation - in production would use boto3
        # client = boto3.client('ses', region_name=self.region)
        # response = client.send_email(
        #     Source=self.from_email,
        #     Destination={'ToAddresses': [recipient]},
        #     Message={
        #         'Subject': {'Data': subject or "Notification"},
        #         'Body': {
        #             'Html': {'Data': html or body},
        #             'Text': {'Data': body}
        #         }
        #     }
        # )
        
        # Simulated successful response
        return NotificationResult(
            success=True,
            provider=self.provider_name,
            external_id=f"ses_{recipient}_{hash(subject or '')}",
            metadata={"provider": "aws_ses", "to": recipient}
        )
    
    async def validate_recipient(self, recipient: str) -> bool:
        """Validate email address format."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, recipient))
    
    async def get_status(self, external_id: str) -> Optional[Dict[str, Any]]:
        """Get email delivery status."""
        # In production, would call provider's API
        return {
            "external_id": external_id,
            "status": "delivered",
            "timestamp": None
        }


class EmailTemplateRenderer:
    """Render email templates with variables."""
    
    def __init__(self):
        self.template_pattern = re.compile(r'\{\{(\w+)\}\}')
    
    def render(
        self,
        template: str,
        variables: Dict[str, Any]
    ) -> tuple[str, str]:
        """
        Render an email template.
        
        Returns:
            Tuple of (subject, body)
        """
        # Simple template rendering
        # In production, would use a proper templating library (Jinja2, etc.)
        
        # Handle subject line
        subject = variables.pop("subject", "Notification")
        
        # Replace variables in template
        body = template
        for key, value in variables.items():
            body = body.replace(f"{{{{{key}}}}}", str(value))
        
        return subject, body
    
    def render_html(
        self,
        template: str,
        variables: Dict[str, Any]
    ) -> str:
        """Render HTML email template."""
        # In production, would use Jinja2 or similar
        return self.render(template, variables)[1]
