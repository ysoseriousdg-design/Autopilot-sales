"""
Outreach Agent - Message Generation Module

Uses LLMs (or mock) to generate personalized outreach messages following
a structured template: Hook → Bridge → CTA.

Supports both email and LinkedIn message formats.
"""

import logging
import json
from typing import Optional, List

from .models import ResearchFindings, MessageContent, OutreachStep
from backend.agents.lead_discovery.models import LeadData

logger = logging.getLogger(__name__)


class MessageGenerator:
    """
    Generates personalized outreach messages using LLM prompt engineering.
    
    Follows the structure defined in outreach_spec.md:
    1. Personalized Hook: Reference research findings
    2. The Bridge: Connect hook to value proposition
    3. The Ask: Low-friction CTA
    """

    SYSTEM_PROMPT = """You are a world-class B2B sales copywriter specializing in high-ticket outreach.
Your messages are curious, helpful, and non-salesy. You write like a peer, not a vendor.

CRITICAL RULES:
- Keep email body under 150 words
- Never sound like a template
- Use natural, conversational language
- Reference specific details from the research
- End with a low-friction CTA (e.g., "Open to a quick exchange of ideas?")
- No bold/italic formatting in plain text, use natural emphasis"""

    def __init__(self, openai_client=None, gemini_client=None):
        self.openai_client = openai_client
        self.gemini_client = gemini_client

    async def generate_email(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
        tone: str = "Curious, helpful, non-salesy",
    ) -> MessageContent:
        """
        Generate a personalized email for a lead.
        
        Args:
            lead: The lead to message
            research: Research findings for personalization
            company_offer: What we offer (e.g., "automated lead generation")
            tone: Desired tone for the message
            
        Returns:
            MessageContent with subject and body
        """
        if self.openai_client or self.gemini_client:
            return await self._llm_generate(lead, research, company_offer, tone, "email")
        return self._mock_generate(lead, research, company_offer, "email")

    async def generate_linkedin_message(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
    ) -> MessageContent:
        """
        Generate a personalized LinkedIn message (connection request note).
        Limited to 300 characters for connection requests.
        """
        if self.openai_client or self.gemini_client:
            return await self._llm_generate(lead, research, company_offer, "Professional, concise", "linkedin")
        return self._mock_generate(lead, research, company_offer, "linkedin")

    async def generate_sequence(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
        steps: List[OutreachStep],
    ) -> List[MessageContent]:
        """
        Generate a multi-touch sequence of messages.
        
        Steps define what to send and when (day 1, day 2, etc.).
        """
        messages = []
        for step in steps:
            if step.channel == "email":
                msg = await self.generate_email(lead, research, company_offer)
            else:
                msg = await self.generate_linkedin_message(lead, research, company_offer)
            msg.channel = step.channel
            messages.append(msg)
        return messages

    async def _llm_generate(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
        tone: str,
        channel: str,
    ) -> MessageContent:
        """Generate message using LLM."""
        # Build the structured prompt from the spec
        prompt = self._build_prompt(lead, research, company_offer, tone, channel)
        
        try:
            if self.gemini_client:
                response = self.gemini_client.generate_content(
                    [self.SYSTEM_PROMPT, prompt],
                    generation_config={
                        "temperature": 0.7,
                        "response_mime_type": "application/json",
                    },
                )
                result = json.loads(response.text)
                return MessageContent(
                    subject=result.get("subject", ""),
                    body=result.get("body", ""),
                    channel=channel,
                )
            elif self.openai_client:
                response = self.openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": self.SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    response_format={"type": "json_object"},
                )
                result = json.loads(response.choices[0].message.content)
                return MessageContent(
                    subject=result.get("subject", ""),
                    body=result.get("body", ""),
                    channel=channel,
                )
        except Exception as e:
            logger.error(f"LLM generation failed: {e}, falling back to mock")
        
        return self._mock_generate(lead, research, company_offer, channel)

    def _build_prompt(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
        tone: str,
        channel: str,
    ) -> str:
        """Build the structured prompt following the spec's prompt template."""
        prompt = f"""Generate a personalized outreach {channel} for:

NAME: {lead.first_name} {lead.last_name}
TITLE: {lead.job_title}
COMPANY: {lead.company.name}
INDUSTRY: {lead.company.industry or 'Technology'}
RESEARCH: {research.research_summary}

YOUR OFFER: We provide {company_offer}.
TONE: {tone}

Return JSON with:
- "subject": A compelling subject line (for email) or "" (for LinkedIn)
- "body": The full message body following this structure:
  1. Personalized Hook: Reference the research
  2. The Bridge: Connect the hook to our value proposition
  3. The Ask: Low-friction CTA

Keep the body under 150 words for email, under 300 characters for LinkedIn."""
        return prompt

    def _mock_generate(
        self,
        lead: LeadData,
        research: ResearchFindings,
        company_offer: str,
        channel: str,
    ) -> MessageContent:
        """Mock message generation for development."""
        first_name = lead.first_name
        company = lead.company.name
        hook = f"I came across {company}'s work in the {lead.company.industry or 'tech'} space"
        
        if research.recent_news:
            hook = f"Noticed {research.recent_news.lower()}"
        elif research.recent_achievement:
            hook = f"Saw you recently {research.recent_achievement.lower()}"

        if channel == "linkedin":
            body = (
                f"Hi {first_name}, {hook} - "
                f"curious how you're handling lead generation as you scale. "
                f"Open to a quick chat?"
            )
            return MessageContent(body=body, channel="linkedin")

        # Email format
        subject = f"Quick question re: {lead.company.name}"
        body = (
            f"Hi {first_name},\n\n"
            f"{hook}. It's impressive what you're building.\n\n"
            f"We help companies like {company} automate their prospecting "
            f"so teams can focus on closing, not cold outreach. "
            f"Given your role as {lead.job_title}, I thought this might resonate.\n\n"
            f"Open to a 10-min call to exchange ideas?\n\n"
            f"Best,\n"
            f"Autopilot Sales Team"
        )
        return MessageContent(subject=subject, body=body, channel="email")