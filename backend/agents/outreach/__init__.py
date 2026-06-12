"""
Personalized Outreach Agent - Main Orchestrator

Autonomous agent for researching, generating, and delivering personalized
outreach messages. Implements the full workflow:

1. Deep research on each lead (website, LinkedIn, news)
2. LLM-powered message generation (Hook → Bridge → CTA)
3. Multi-channel delivery (Email via SendGrid, LinkedIn)
4. Logging to outreach_logs table
5. Status updates (lead → 'contacted')
"""

import logging
from typing import Optional, List
from datetime import datetime, timedelta

from .models import (
    ResearchFindings,
    MessageContent,
    OutreachStep,
    OutreachLogEntry,
    OutreachSequence,
)
from .research import LeadResearchEngine
from .message_generator import MessageGenerator
from .sender import MessageDeliveryService

logger = logging.getLogger(__name__)


class OutreachAgent:
    """
    Autonomous agent for personalized sales outreach.
    
    Orchestrates the complete pipeline:
    1. Research phase: Deep-dive on company, LinkedIn, news
    2. Message generation: LLM-powered personalized content
    3. Delivery: SendGrid email + LinkedIn
    4. Logging: Records all activity
    """

    # Default multi-touch sequence from the spec
    DEFAULT_SEQUENCE = OutreachSequence(
        steps=[
            OutreachStep(
                step_number=1,
                channel="linkedin",
                delay_days=0,
                description="LinkedIn connection request with personalized note",
                body_template="",
            ),
            OutreachStep(
                step_number=2,
                channel="email",
                delay_days=1,
                description="First personalized email",
                subject_template="Quick question re: {{company_name}}",
                body_template="",
            ),
            OutreachStep(
                step_number=3,
                channel="email",
                delay_days=5,
                description="Follow-up email with value add",
                subject_template="Quick follow-up, {{first_name}}",
                body_template="",
            ),
            OutreachStep(
                step_number=4,
                channel="linkedin",
                delay_days=8,
                description="LinkedIn message if connection accepted",
                body_template="",
            ),
        ]
    )

    def __init__(
        self,
        sendgrid_api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        from_email: str = "hello@autopilotsales.ai",
    ):
        self.research_engine = LeadResearchEngine()
        self.message_generator = MessageGenerator(
            openai_client=self._init_openai(openai_api_key),
            gemini_client=self._init_gemini(gemini_api_key),
        )
        self.delivery_service = MessageDeliveryService(
            sendgrid_api_key=sendgrid_api_key,
            from_email=from_email,
        )
        self.name = "Personalized Outreach Agent"

    def _init_openai(self, api_key: Optional[str]):
        """Lazy-init OpenAI client."""
        if not api_key:
            return None
        try:
            from openai import OpenAI
            return OpenAI(api_key=api_key)
        except ImportError:
            logger.warning("openai package not installed")
            return None

    def _init_gemini(self, api_key: Optional[str]):
        """Lazy-init Gemini client."""
        if not api_key:
            return None
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            return genai.GenerativeModel("gemini-2.0-flash")
        except ImportError:
            logger.warning("google-generativeai not installed")
            return None

    # ============================================================
    # Phase 1: Research
    # ============================================================

    async def research_lead(self, lead) -> ResearchFindings:
        """
        Perform deep research on a single lead.
        
        Args:
            lead: LeadData object for the prospect
            
        Returns:
            ResearchFindings with company, LinkedIn, and news data
        """
        return await self.research_engine.research(lead)

    # ============================================================
    # Phase 2: Message Generation
    # ============================================================

    async def generate_message(self, lead, research: ResearchFindings,
                               company_offer: str = "automated lead generation for high-ticket agencies",
                               channel: str = "email") -> MessageContent:
        """
        Generate a personalized outreach message for a lead.
        
        Args:
            lead: Lead data with contact info
            research: Research findings for personalization
            company_offer: Description of our service
            channel: 'email' or 'linkedin'
            
        Returns:
            MessageContent with subject (if email) and body
        """
        if channel == "linkedin":
            return await self.message_generator.generate_linkedin_message(
                lead, research, company_offer
            )
        return await self.message_generator.generate_email(
            lead, research, company_offer
        )

    async def generate_sequence(
        self,
        lead,
        research: ResearchFindings,
        company_offer: str = "automated lead generation",
        custom_steps: Optional[List[OutreachStep]] = None,
    ) -> List[MessageContent]:
        """
        Generate a complete multi-touch outreach sequence.
        
        Args:
            lead: Lead to generate messages for
            research: Research findings
            company_offer: Our value proposition
            custom_steps: Custom sequence steps (uses default if None)
            
        Returns:
            List of MessageContent objects for each step
        """
        steps = custom_steps or self.DEFAULT_SEQUENCE.steps
        return await self.message_generator.generate_sequence(
            lead, research, company_offer, steps
        )

    # ============================================================
    # Phase 3: Delivery
    # ============================================================

    async def send_email(self, to_email: str, subject: str, body: str,
                         lead_id: Optional[str] = None,
                         campaign_id: Optional[str] = None) -> OutreachLogEntry:
        """
        Send a personalized email via SendGrid.
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body: Email body content
            lead_id: Lead UUID for logging
            campaign_id: Campaign UUID for logging
            
        Returns:
            OutreachLogEntry with delivery status
        """
        return await self.delivery_service.send_email(
            to_email=to_email,
            subject=subject,
            body=body,
            lead_id=lead_id,
            campaign_id=campaign_id,
        )

    async def send_linkedin_message(self, profile_url: str, message: str,
                                    lead_id: Optional[str] = None,
                                    campaign_id: Optional[str] = None) -> OutreachLogEntry:
        """
        Send a LinkedIn message to the prospect.
        
        Args:
            profile_url: LinkedIn profile URL
            message: Message content
            lead_id: Lead UUID for logging
            campaign_id: Campaign UUID for logging
            
        Returns:
            OutreachLogEntry with delivery status
        """
        return await self.delivery_service.send_linkedin_message(
            profile_url=profile_url,
            message=message,
            lead_id=lead_id,
            campaign_id=campaign_id,
        )

    # ============================================================
    # Full Pipeline
    # ============================================================

    async def run_outreach_pipeline(
        self,
        lead,
        campaign_id: str = "",
        company_offer: str = "automated lead generation for high-ticket agencies",
        send_now: bool = True,
    ) -> dict:
        """
        Run the full outreach pipeline for a single qualified lead.
        
        Steps:
        1. Deep research the lead
        2. Generate personalized message
        3. Send via email
        4. Log outreach and update status
        
        Args:
            lead: LeadData for a qualified lead
            campaign_id: Campaign UUID
            company_offer: Our service description
            send_now: If True, send immediately. If False, only generate.
            
        Returns:
            Dict with research findings, messages, and delivery results
        """
        logger.info(f"Running outreach pipeline for {lead.first_name} {lead.last_name}")

        # Phase 1: Research
        research = await self.research_engine.research(lead)
        logger.info(f"Research complete: {research.research_summary[:100]}...")

        # Phase 2: Generate email message
        email_msg = await self.message_generator.generate_email(
            lead, research, company_offer
        )
        logger.info(f"Email generated: subject='{email_msg.subject}'")

        # Phase 3: Send (if requested)
        delivery_result = None
        if send_now and lead.email:
            delivery_result = await self.delivery_service.send_email(
                to_email=lead.email,
                subject=email_msg.subject or "",
                body=email_msg.body,
                lead_id=campaign_id,  # In production, use actual lead UUID
                campaign_id=campaign_id,
            )
            logger.info(
                f"Delivery: {delivery_result.status} "
                f"(msg_id={delivery_result.message_id})"
            )

        return {
            "lead": lead,
            "research": research,
            "email_message": email_msg,
            "delivery": delivery_result,
            "status": delivery_result.status if delivery_result else "generated_only",
        }

    async def run_sequence_pipeline(
        self,
        lead,
        campaign_id: str = "",
        company_offer: str = "automated lead generation",
        send_now: bool = True,
    ) -> List[dict]:
        """
        Run the full multi-touch sequence for a lead.
        
        Generates all steps of the sequence. If send_now is True,
        sends the first message (Day 1). Subsequent messages need
        to be triggered by a scheduler.
        """
        logger.info(f"Running sequence pipeline for {lead.first_name} {lead.last_name}")

        # Phase 1: Research (once for the whole sequence)
        research = await self.research_engine.research(lead)

        # Phase 2: Generate all sequence messages
        messages = await self.message_generator.generate_sequence(
            lead, research, company_offer, self.DEFAULT_SEQUENCE.steps
        )

        results = []
        for i, (step, msg) in enumerate(zip(self.DEFAULT_SEQUENCE.steps, messages)):
            result = {
                "step": step.step_number,
                "channel": step.channel,
                "delay_days": step.delay_days,
                "message": msg,
                "delivery": None,
            }

            if send_now and i == 0:
                # Only send the first message (Day 0/1)
                if step.channel == "email" and lead.email:
                    delivery = await self.delivery_service.send_email(
                        to_email=lead.email,
                        subject=msg.subject or "",
                        body=msg.body,
                        lead_id=campaign_id,
                        campaign_id=campaign_id,
                    )
                elif step.channel == "linkedin" and lead.linkedin_url:
                    if step.step_number == 1:
                        delivery = await self.delivery_service.send_connection_request(
                            profile_url=lead.linkedin_url,
                            note=msg.body,
                            lead_id=campaign_id,
                            campaign_id=campaign_id,
                        )
                    else:
                        delivery = await self.delivery_service.send_linkedin_message(
                            profile_url=lead.linkedin_url,
                            message=msg.body,
                            lead_id=campaign_id,
                            campaign_id=campaign_id,
                        )
                else:
                    delivery = OutreachLogEntry(
                        lead_id=campaign_id,
                        campaign_id=campaign_id,
                        channel=step.channel,
                        content=msg.body,
                        status="skipped",
                        error_message=f"No {step.channel} contact info available",
                    )
                result["delivery"] = delivery

            results.append(result)

        return results