from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ReplyIntent(BaseModel):
    """Classification of a prospect's reply."""
    intent: str = Field(description="One of: Interested, Question, Not Interested, OOO, Other")
    reasoning: str
    confidence: float

class BookingProposal(BaseModel):
    """Response containing meeting time proposals or a booking link."""
    response: str
    proposed_slots: List[datetime] = Field(default_factory=list)

class MeetingDetails(BaseModel):
    """Details of a scheduled meeting."""
    status: str = "scheduled"
    meeting_link: Optional[str] = None
    scheduled_at: datetime
    id: Optional[str] = None
