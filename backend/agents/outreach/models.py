"""
Outreach Agent - Pydantic Data Models

Defines the data structures for research findings, message templates,
and outreach logs.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from uuid import UUID


class ResearchFindings(BaseModel):
    """Findings from deep research on a lead."""
    company_value_prop: Optional[str] = Field(None, description="Company's value proposition")
    company_target_audience: Optional[str] = Field(None, description="Who the company serves")
    recent_news: Optional[str] = Field(None, description="Recent company milestones or news")
    recent_achievement: Optional[str] = Field(None, description="Prospect's recent professional achievement")
    shared_interest: Optional[str] = Field(None, description="Shared professional background or interest")
    pain_points: List[str] = Field(default_factory=list, description="Potential pain points identified")
    research_summary: str = Field(default="", description="One-paragraph summary of all findings")


class MessageContent(BaseModel):
    """A generated outreach message."""
    subject: Optional[str] = Field(None, description="Email subject line")
    body: str = Field(..., description="Message body")
    channel: str = Field("email", description="Channel: 'email' or 'linkedin'")
    personalization_vars: Dict[str, str] = Field(default_factory=dict)


class OutreachStep(BaseModel):
    """A step in a multi-touch sequence."""
    step_number: int
    channel: str  # 'email' or 'linkedin'
    delay_days: int  # Days after previous step
    subject_template: Optional[str] = None
    body_template: str
    description: str = ""


class OutreachSequence(BaseModel):
    """A multi-touch outreach sequence."""
    steps: List[OutreachStep] = Field(default_factory=list)
    campaign_id: Optional[str] = None


class OutreachLogEntry(BaseModel):
    """Entry for the outreach_logs table."""
    lead_id: str
    campaign_id: str
    channel: str
    content: str
    subject: Optional[str] = None
    message_id: Optional[str] = None
    status: str = "sent"  # 'sent', 'failed', 'bounced', 'opened', 'clicked', 'replied'
    error_message: Optional[str] = None
    sent_at: Optional[datetime] = None