"""
Shared Email Sender Utility
============================
Provides a single, audited path for sending email via SendGrid with:
- Proper response status checking (only 2xx = success)
- Retry logic (3 attempts, exponential backoff: 1s, 2s, 4s)
- Structured result so callers never write "sent" to DB without confirmation

Usage:
    from core.email_sender import EmailSender, SendResult

    sender = EmailSender(api_key=..., from_email="hello@autopilotsales.ai")
    result = sender.send(to_email, subject, body)

    if result.success:
        # ONLY NOW write to outreach_logs as "sent"
        ...
    else:
        # Log failure, do NOT write "sent" to DB
        ...
"""

import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SendResult:
    """Structured result from an email send attempt."""
    success: bool
    message_id: Optional[str] = None
    status_code: Optional[int] = None
    error: Optional[str] = None
    attempts: int = 0
    is_mock: bool = False


class EmailSender:
    """
    Send emails via SendGrid with retry logic.

    Key principle: never return success=True unless the API confirmed delivery
    with a 2xx status code. Callers MUST check result.success before writing
    "sent" to any database.
    """

    MAX_RETRIES = 3
    BASE_DELAY = 1.0  # seconds, doubles each retry

    def __init__(self, api_key: Optional[str] = None, from_email: str = "hello@autopilotsales.ai"):
        self.api_key = api_key
        self.from_email = from_email
        self._client = None
        self._client_init_attempted = False

    def _init_client(self) -> bool:
        """Lazy-init the SendGrid client. Returns True if ready."""
        if self._client_init_attempted:
            return self._client is not None

        self._client_init_attempted = True

        if not self.api_key or "your_sendgrid" in self.api_key:
            logger.warning("No valid SendGrid API key configured. Will use mock mode.")
            return False

        try:
            import sendgrid
            self._client = sendgrid.SendGridAPIClient(api_key=self.api_key)
            return True
        except ImportError:
            logger.warning("sendgrid package not installed. Will use mock mode.")
            return False
        except Exception as e:
            logger.error(f"Failed to initialize SendGrid client: {e}")
            return False

    def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        mock_ok: bool = False,
    ) -> SendResult:
        """
        Send an email via SendGrid with retry logic.

        Args:
            to_email: Recipient address
            subject: Email subject
            body: Plain-text email body
            mock_ok: If True, mock mode returns success=True. If False (default),
                     mock mode returns success=False with is_mock=True.

        Returns:
            SendResult — only trust result.success for DB writes.
        """
        if not self._init_client():
            # No real SendGrid client available — mock mode
            mock_id = f"mock_{uuid.uuid4().hex[:12]}"
            if mock_ok:
                logger.info(f"[MOCK-OK] Would send to {to_email}: '{subject}'")
                return SendResult(
                    success=True,
                    message_id=mock_id,
                    is_mock=True,
                    attempts=0,
                )
            else:
                logger.info(f"[MOCK] Skipping send to {to_email}: '{subject}'")
                return SendResult(
                    success=False,
                    message_id=mock_id,
                    error="No SendGrid API key configured",
                    is_mock=True,
                    attempts=0,
                )

        # Real SendGrid send with retry
        from sendgrid.helpers.mail import Mail, Email, To, Content

        message = Mail(
            from_email=Email(self.from_email),
            to_emails=To(to_email),
            subject=subject,
            plain_text_content=Content("text/plain", body),
        )

        last_error = None

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = self._client.send(message)
                status_code = response.status_code
                msg_id = response.headers.get("X-Message-Id", f"sg_{uuid.uuid4().hex[:12]}")

                if 200 <= status_code < 300:
                    logger.info(f"✅ Email sent to {to_email} (status={status_code}, attempt={attempt})")
                    return SendResult(
                        success=True,
                        message_id=msg_id,
                        status_code=status_code,
                        attempts=attempt,
                    )
                elif status_code in (429, 500, 502, 503, 504):
                    # Transient failure — retryable
                    last_error = f"Transient SendGrid error: HTTP {status_code}"
                    logger.warning(
                        f"SendGrid transient error {status_code} for {to_email} "
                        f"(attempt {attempt}/{self.MAX_RETRIES})"
                    )
                else:
                    # Permanent failure — do NOT retry (4xx except 429)
                    logger.error(
                        f"SendGrid permanent error {status_code} for {to_email}: "
                        f"not retrying"
                    )
                    return SendResult(
                        success=False,
                        message_id=msg_id,
                        status_code=status_code,
                        error=f"Permanent SendGrid error: HTTP {status_code}",
                        attempts=attempt,
                    )

            except Exception as e:
                last_error = str(e)
                logger.warning(
                    f"SendGrid exception for {to_email} "
                    f"(attempt {attempt}/{self.MAX_RETRIES}): {e}"
                )

            # Exponential backoff before retry
            if attempt < self.MAX_RETRIES:
                delay = self.BASE_DELAY * (2 ** (attempt - 1))
                logger.info(f"Retrying in {delay:.1f}s...")
                time.sleep(delay)

        # All retries exhausted
        logger.error(f"❌ Failed to send to {to_email} after {self.MAX_RETRIES} attempts: {last_error}")
        return SendResult(
            success=False,
            message_id=None,
            status_code=None,
            error=last_error or "All retry attempts failed",
            attempts=self.MAX_RETRIES,
        )


# ---------------------------------------------------------------------------
# Convenience: create from env vars
# ---------------------------------------------------------------------------

def create_sender_from_env() -> EmailSender:
    """Create an EmailSender from environment variables."""
    import os

    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("FROM_EMAIL", "hello@autopilotsales.ai")
    return EmailSender(api_key=api_key, from_email=from_email)
