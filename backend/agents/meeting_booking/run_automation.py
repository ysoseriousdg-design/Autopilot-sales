import asyncio
import logging
import os
import sys
import uuid
import json
from datetime import datetime
from typing import List, Dict, Optional

# Add backend to sys.path
# Script is in backend/agents/meeting_booking/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from agents.meeting_booking.agent import MeetingBookingAgent
from config import settings
from core.email_sender import EmailSender, SendResult

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("meeting_booking_automation")

async def run_automation():
    """
    Runner script for Meeting Booking Automation.
    Processes incoming interactions and generates autonomous responses.
    """
    logger.info("Starting Meeting Booking Automation...")
    
    # 1. Initialize Agent
    logger.info(f"Using Gemini Model: {settings.gemini_model}")
    if not settings.gemini_api_key:
        logger.error("GEMINI_API_KEY not found in settings!")
    
    agent = MeetingBookingAgent(
        gemini_api_key=settings.gemini_api_key,
        gemini_model=settings.gemini_model,
        calcom_api_key=settings.calcom_api_key
    )

    campaign_id = "11111111-1111-1111-1111-111111111111"
    org_id = "00000000-0000-0000-0000-000000000000"

    # 2. Knowledge Base Context (RAG source)
    kb_context = """
    Autopilot Sales Product Information:
    - Service: Autonomous AI agents for the entire sales funnel.
    - Capabilities: Lead discovery (Apollo/LinkedIn), enrichment, personalized outreach, and meeting booking.
    - Pricing Tiers:
        * Automated Tier: $99/mo, includes 500 outreach credits.
        * Scale Tier: $249/mo, includes 2,500 outreach credits.
    - Performance Fee: Optional 5% commission on closed deals for high-volume clients.
    - Setup: "Set-it-and-forget-it" configuration, ready in 24-48 hours.
    - Models: Uses Gemini 1.5 Flash for cost-efficiency and high performance.
    """

    # 3. Availability for Booking
    availability = [
        "2026-06-28T10:00:00",
        "2026-06-28T14:00:00",
        "2026-06-29T09:00:00",
        "2026-06-29T11:00:00",
        "2026-06-29T15:30:00"
    ]

    # 4. Fetch leads for Campaign #1
    sql_leads = f"SELECT id, first_name, last_name, status FROM leads WHERE campaign_id = '{campaign_id}'"
    leads_raw = agent._execute_db_query(sql_leads)
    
    if not leads_raw:
        logger.warning(f"No leads found for campaign {campaign_id}")
        return

    logger.info(f"Checking for interactions from {len(leads_raw)} leads...")

    # 5. Process each lead
    for lead in leads_raw:
        lead_id = lead['id']
        lead_name = f"{lead['first_name']} {lead['last_name']}"
        
        # Find unprocessed interactions for this lead
        # We define "unprocessed" as interactions that occurred AFTER the last outgoing log entry
        sql_interactions = f"SELECT * FROM interactions WHERE lead_id = '{lead_id}' ORDER BY received_at DESC"
        interactions = agent._execute_db_query(sql_interactions)
        
        if not interactions:
            continue
            
        for interaction in interactions:
            # Check if already handled
            sql_check = f"SELECT id FROM outreach_logs WHERE lead_id = '{lead_id}' AND sent_at > '{interaction['received_at']}'"
            handled = agent._execute_db_query(sql_check)
            
            if handled:
                logger.debug(f"Interaction {interaction['id']} for {lead_name} already handled. Skipping.")
                continue
                
            logger.info(f"Found new interaction from {lead_name}: {interaction['content'][:50]}...")
            
            # 6. Call Agent to process interaction
            # This method classifies, logs to interactions table (updates sentiment), and returns action/response
            result = await agent.process_interaction(
                lead_id=lead_id,
                org_id=org_id,
                message_content=interaction['content'],
                knowledge_base_context=kb_context,
                availability=availability
            )
            
            logger.info(f"Agent determined intent: {result['intent']} -> action: {result['action']}")
            
            # 7. Send response via email AND log to outreach_logs
            # FIXED: Actually send the email via SendGrid before logging.
            # Only logs "sent" for confirmed 2xx responses.
            if result['response']:
                # Initialize email sender
                api_key = os.getenv("SENDGRID_API_KEY", settings.sendgrid_api_key or "")
                from_email = os.getenv("FROM_EMAIL", getattr(settings, 'from_email', 'hello@autopilotsales.ai'))
                email_sender = EmailSender(api_key=api_key, from_email=from_email)

                subject = f"Re: Quick question re: {lead['first_name']}"

                # Actually send the email
                send_result = email_sender.send(
                    to_email=interaction.get('from_email', lead.get('email', '')),
                    subject=subject,
                    body=result['response'],
                )

                # Log to outreach_logs with CORRECT status
                log_id = str(uuid.uuid4())
                safe_response = result['response'].replace("'", "''")
                status = "sent" if send_result.success else "failed"
                msg_id_val = f"'{send_result.message_id}'" if send_result.message_id else "NULL"

                sql_log = (
                    f"INSERT INTO outreach_logs (id, lead_id, campaign_id, channel, subject, content, status, message_id, sent_at) "
                    f"VALUES ('{log_id}', '{lead_id}', '{campaign_id}', 'email', '{subject}', "
                    f"'{safe_response}', '{status}', {msg_id_val}, datetime('now'))"
                )
                agent._execute_db_query(sql_log)
                logger.info(f"Response {status} and logged to outreach_logs for {lead_name}"
                           f" (attempts={send_result.attempts})")

            # Sleep to avoid quota limits (RPM limit seems to be very low)
            logger.info("Sleeping for 15 seconds to avoid quota limits...")
            await asyncio.sleep(15)
            
            # 8. Handle Booking Action (if any)
            # If the agent actually booked something in its logic (future implementation)
            # Currently process_interaction drive status to 'replied' or 'rejected'.
            # We'll stick to the current agent's behavior which is sufficient for the task.

    logger.info("Meeting Booking Automation run complete.")

if __name__ == "__main__":
    asyncio.run(run_automation())
