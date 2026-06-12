"""
Outreach Agent - Message Delivery Module

Handles sending messages via multiple channels:
- Email via SendGrid API
- LinkedIn messages (mock for now)
- Tracks delivery status and updates lead status
"""

import logging
import uuid
from typing import Optional, List
from datetime import datetime

from .models import MessageContent, OutreachLogEntry

logger = logging.getLogger(__name__)


class MessageDeliveryService:
    """
    Delivers outreach messages via email (SendGrid) and LinkedIn.
    Handles logging, error handling, and status updates.
    """

    def __init__(self, sendgrid_api_key: Optional[str] = None, from_email: str = "hello@autopilotsales.ai"):
        self.sendgrid_api_key = sendgrid_api_key
        self.from_email = from_email
        self._sendgrid_client = None

    @property
    def sendgrid_client(self):
        """Lazy-initialize SendGrid client."""
        if self._sendgrid_client is None and self.sendgrid_api_key:
            try:
                import sendgrid
                self._sendgrid_client = sendgrid.SendGridAPIClient(api_key=self.sendgrid_api_key)
            except ImportError:
                logger.warning("sendgrid package not installed. Using mock sender.")
            except Exception as e:
                logger.error(f"Failed to initialize SendGrid: {e}")
        return self._sendgrid_client

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        lead_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
    ) -> OutreachLogEntry:
        """
        Send an email via SendGrid and log the result.
        
        Args:
            to_email: Recipient email address
            subject: Email subject line
            body: Email body content (plain text or HTML)
            lead_id: UUID of the lead (for logging)
            campaign_id: UUID of the campaign (for logging)
            
        Returns:
            OutreachLogEntry with delivery status
        """
        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="email",
            content=body,
            subject=subject,
            status="sent",
            sent_at=datetime.utcnow(),
        )

        if self.sendgrid_client:
            try:
                from sendgrid.helpers.mail import Mail, Email, To, Content

                message = Mail(
                    from_email=Email(self.from_email),
                    to_emails=To(to_email),
                    subject=subject,
                    plain_text_content=Content("text/plain", body),
                )
                response = self.sendgrid_client.send(message)

                message_id = response.headers.get("X-Message-Id")
                log_entry.message_id = message_id
                log_entry.status = "sent" if response.status_code in (200, 201, 202) else "failed"

                logger.info(f"Email sent to {to_email}: status={log_entry.status}, msg_id={message_id}")

            except Exception as e:
                logger.error(f"SendGrid delivery failed for {to_email}: {e}")
                log_entry.status = "failed"
                log_entry.error_message = str(e)
        else:
            # Mock sending in development
            log_entry.message_id = f"mock_{uuid.uuid4().hex[:12]}"
            log_entry.status = "sent"
            logger.info(f"[MOCK] Email sent to {to_email}: subject='{subject}'")

        return log_entry

    async def send_linkedin_message(
        self,
        profile_url: str,
        message: str,
        lead_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
    ) -> OutreachLogEntry:
        """
        Send a LinkedIn message (mock for development).
        
        In production, this would use Playwright automation or LinkedIn API.
        """
        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="linkedin",
            content=message,
            status="sent",
            sent_at=datetime.utcnow(),
        )

        # Mock LinkedIn message sending
        log_entry.message_id = f"li_mock_{uuid.uuid4().hex[:12]}"
        log_entry.status = "sent"
        logger.info(f"[MOCK] LinkedIn message sent to {profile_url}")

        return log_entry

    async def send_connection_request(
        self,
        profile_url: str,
        note: str,
        lead_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
    ) -> OutreachLogEntry:
        """
        Send a LinkedIn connection request with a personalized note.
        Limited to ~300 characters for the note.
        """
        # Truncate note to LinkedIn's 300-char limit for connection requests
        truncated_note = note[:297] + "..." if len(note) > 300 else note

        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="linkedin",
            content=truncated_note,
            status="sent",
            sent_at=datetime.utcnow(),
        )

        log_entry.message_id = f"li_conn_mock_{uuid.uuid4().hex[:12]}"
        logger.info(f"[MOCK] LinkedIn connection request sent to {profile_url}")
        return log_entry

    @staticmethod
    async def log_outreach(entry: OutreachLogEntry) -> None:
        """
        Log an outreach activity. In production this writes to the database.
        
        For now, logs to the application logger.
        
        TODO: When database integration is ready, insert into outreach_logs table
        and update lead status to 'contacted'.
        """
        logger.info(
            f"OUTREACH LOG: [{entry.channel}] lead={entry.lead_id[:8] if entry.lead_id else '?'}... "
            f"status={entry.status} msg_id={entry.message_id}"
        )