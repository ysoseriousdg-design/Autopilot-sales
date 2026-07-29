"""
Outreach Agent - Message Delivery Module

Handles sending messages via multiple channels:
- Email via SendGrid API (uses shared EmailSender with retry + response checking)
- LinkedIn messages (mock for now)
- Tracks delivery status and updates lead status in the shared database

FIXED (2026-07-28): Email sending now uses the shared EmailSender utility.
DB writes ONLY happen after confirmed 2xx SendGrid response. Mock sends
are logged as "mock" (not "sent") so they don't inflate delivery stats.
"""

import logging
import uuid
import subprocess
import json
from typing import Optional, List
from datetime import datetime

from .models import MessageContent, OutreachLogEntry

# Import the shared, audited email sender
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from core.email_sender import EmailSender, SendResult

logger = logging.getLogger(__name__)


class MessageDeliveryService:
    """
    Delivers outreach messages via email (SendGrid) and LinkedIn.
    Handles logging, error handling, and status updates using team-db.

    KEY PRINCIPLE: status is set to "sent" ONLY after a confirmed 2xx
    response from SendGrid. Mock sends are logged as "mock".
    """

    def __init__(self, sendgrid_api_key: Optional[str] = None, from_email: str = "hello@autopilotsales.ai"):
        self.from_email = from_email
        self.email_sender = EmailSender(
            api_key=sendgrid_api_key,
            from_email=from_email,
        )

    def _execute_db_query(self, sql: str):
        """Execute a SQL query using the team-db CLI."""
        try:
            result = subprocess.run(["team-db", sql], capture_output=True, text=True, check=True)
            if result.stdout.strip():
                return json.loads(result.stdout)
            return None
        except subprocess.CalledProcessError as e:
            logger.error(f"team-db error: {e.stderr}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error executing DB query: {e}")
            return None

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

        FIXED: Sends first, checks the result, then writes to DB.
        Only writes "sent" status for confirmed 2xx responses.

        Args:
            to_email: Recipient email address
            subject: Email subject line
            body: Email body content (plain text or HTML)
            lead_id: UUID of the lead (for logging)
            campaign_id: UUID of the campaign (for logging)

        Returns:
            OutreachLogEntry with delivery status
        """
        # Initialize log entry (status will be set after send)
        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="email",
            content=body,
            subject=subject,
            status="pending",
            sent_at=datetime.utcnow(),
        )

        # SEND FIRST via shared EmailSender
        result: SendResult = self.email_sender.send(
            to_email=to_email,
            subject=subject,
            body=body,
        )

        # Set status based on actual result
        if result.success:
            if result.is_mock:
                log_entry.status = "mock"
                log_entry.message_id = result.message_id
                logger.info(f"[MOCK] Email to {to_email}: '{subject}'")
            else:
                log_entry.status = "sent"
                log_entry.message_id = result.message_id
                logger.info(f"Email sent to {to_email}: msg_id={result.message_id}, attempts={result.attempts}")
        else:
            if result.is_mock:
                log_entry.status = "mock_skipped"
                log_entry.message_id = result.message_id
                log_entry.error_message = "No SendGrid API key configured"
            else:
                log_entry.status = "failed"
                log_entry.message_id = result.message_id
                log_entry.error_message = result.error
                logger.error(f"Email failed to {to_email}: {result.error}")

        # Log to database (with correct status)
        await self.log_outreach(log_entry)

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
        Logs as "mock" since we're not actually sending.
        """
        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="linkedin",
            content=message,
            status="mock",
            sent_at=datetime.utcnow(),
        )

        log_entry.message_id = f"li_mock_{uuid.uuid4().hex[:12]}"
        logger.info(f"[MOCK] LinkedIn message sent to {profile_url}")

        await self.log_outreach(log_entry)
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
        Logs as "mock" since we're not actually sending.
        """
        truncated_note = note[:297] + "..." if len(note) > 300 else note

        log_entry = OutreachLogEntry(
            lead_id=lead_id or "",
            campaign_id=campaign_id or "",
            channel="linkedin",
            content=truncated_note,
            status="mock",
            sent_at=datetime.utcnow(),
        )

        log_entry.message_id = f"li_conn_mock_{uuid.uuid4().hex[:12]}"
        logger.info(f"[MOCK] LinkedIn connection request sent to {profile_url}")

        await self.log_outreach(log_entry)
        return log_entry

    async def log_outreach(self, entry: OutreachLogEntry) -> None:
        """
        Log an outreach activity to the database and update lead status.

        Only updates lead to 'contacted' if status is 'sent' (real, confirmed send).
        Mock and failed entries do NOT update lead status.
        """
        # 1. Insert into outreach_logs
        log_id = str(uuid.uuid4())
        safe_content = entry.content.replace("'", "''")
        safe_subject = entry.subject.replace("'", "''") if entry.subject else "NULL"
        subject_val = f"'{safe_subject}'" if entry.subject else "NULL"
        msg_id_val = f"'{entry.message_id}'" if entry.message_id else "NULL"
        err_msg_val = f"'{entry.error_message.replace(chr(39), chr(39)+chr(39))}'" if entry.error_message else "NULL"

        sql_log = (
            f"INSERT INTO outreach_logs (id, lead_id, campaign_id, channel, subject, content, status, error_message, sent_at, message_id) "
            f"VALUES ('{log_id}', '{entry.lead_id}', '{entry.campaign_id}', '{entry.channel}', {subject_val}, "
            f"'{safe_content}', '{entry.status}', {err_msg_val}, datetime('now'), {msg_id_val})"
        )

        self._execute_db_query(sql_log)
        logger.info(f"Logged outreach activity {log_id} (status={entry.status}).")

        # 2. Update lead status to 'contacted' ONLY if it was a real, confirmed send
        if entry.status == "sent" and entry.lead_id:
            sql_lead = f"UPDATE leads SET status = 'contacted', updated_at = datetime('now') WHERE id = '{entry.lead_id}'"
            self._execute_db_query(sql_lead)
            logger.info(f"Updated lead {entry.lead_id} status to 'contacted'.")
