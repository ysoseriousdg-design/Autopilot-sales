import logging
import json
import subprocess
import uuid
from typing import Dict, Optional, List
from datetime import datetime
import google.generativeai as genai
from .models import ReplyIntent, BookingProposal, MeetingDetails

logger = logging.getLogger(__name__)

class MeetingBookingAgent:
    """
    Autonomous agent for handling replies and booking meetings.
    
    Implements the Meeting Booking Agent Specification:
    1. Reply Classification (LLM)
    2. Knowledge Base RAG (LLM + Context)
    3. Calendar Integration (Cal.com API mock)
    4. Database Logging (team-db CLI)
    """

    SYSTEM_PROMPT = """You are a world-class sales assistant for Autopilot Sales. 
Your goal is to be helpful, professional, and drive towards booking a meeting when interest is shown.
You communicate in a peer-to-peer, conversational tone. No fluff, no typical sales jargon."""

    def __init__(self, gemini_api_key: str, gemini_model: str = "gemini-1.5-flash", calcom_api_key: Optional[str] = None):
        genai.configure(api_key=gemini_api_key)
        self.model = genai.GenerativeModel(gemini_model)
        self.calcom_api_key = calcom_api_key

    def _execute_db_query(self, sql: str):
        """Execute a SQL query using the team-db CLI."""
        try:
            result = subprocess.run(["team-db", sql], capture_output=True, text=True, check=True)
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            logger.error(f"team-db error: {e.stderr}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error executing DB query: {e}")
            raise

    async def classify_reply(self, message_content: str) -> ReplyIntent:
        """
        Classify the sentiment and intent of a prospect's reply.
        """
        prompt = f"""Classify the intent of this prospect's reply:
        
        Reply:
        "{message_content}"
        
        Intent Categories:
        - Interested: Wants to learn more, book a meeting, or positive feedback.
        - Question: Asks a specific question about product, pricing, or company.
        - Not Interested: Declines or asks to be removed.
        - OOO: Out of office automated reply.
        - Other: Anything else.
        
        Return JSON with:
        - "intent": The category name
        - "reasoning": Brief explanation
        - "confidence": Float 0-1
        """
        
        try:
            response = self.model.generate_content(
                [self.SYSTEM_PROMPT, prompt],
                generation_config={"response_mime_type": "application/json"}
            )
            result = json.loads(response.text)
            return ReplyIntent(**result)
        except Exception as e:
            logger.error(f"Error classifying reply: {e}")
            return ReplyIntent(intent="Other", reasoning=f"Error: {str(e)}", confidence=0.0)

    async def handle_question(self, message_content: str, knowledge_base_context: str) -> str:
        """
        Generate an answer to a prospect's question using retrieved context (RAG).
        """
        prompt = f"""A prospect has asked a question. Answer it using the provided context.
        
        Context:
        {knowledge_base_context}
        
        Question:
        {message_content}
        
        Instructions:
        - Be concise and helpful.
        - Use ONLY the provided context if possible.
        - If the context doesn't have the answer, say you'll check with the team and get back to them.
        - End with a light call to action (e.g. "Does that clarify things for you?").
        
        Return JSON with:
        - "response": The email body.
        """
        
        try:
            response = self.model.generate_content(
                [self.SYSTEM_PROMPT, prompt],
                generation_config={"response_mime_type": "application/json"}
            )
            result = json.loads(response.text)
            return result.get("response", "")
        except Exception as e:
            logger.error(f"Error handling question: {e}")
            return "I've received your question and will check with the team to get you an accurate answer shortly."

    async def propose_meetings(self, availability: List[str]) -> BookingProposal:
        """
        Propose meeting slots based on availability.
        """
        availability_str = "\n".join(availability)
        prompt = f"""Propose 2-3 meeting times from the availability below.
        
        Availability:
        {availability_str}
        
        Instructions:
        - Be conversational and professional.
        - Mention the times clearly in the response body.
        - Choose 2-3 specific slots from the provided availability list.
        
        Return JSON with:
        - "response": The email body proposing times.
        - "proposed_slots": List of strings in ISO format (must be from the availability list).
        """
        
        try:
            response = self.model.generate_content(
                [self.SYSTEM_PROMPT, prompt],
                generation_config={"response_mime_type": "application/json"}
            )
            result = json.loads(response.text)
            
            slots = []
            for s in result.get("proposed_slots", []):
                try:
                    slots.append(datetime.fromisoformat(s))
                except ValueError:
                    continue
                    
            return BookingProposal(
                response=result.get("response", ""),
                proposed_slots=slots
            )
        except Exception as e:
            logger.error(f"Error proposing meetings: {e}")
            return BookingProposal(response="I'd love to chat. Do you have a preferred time this week?", proposed_slots=[])

    async def book_meeting(self, lead_email: str, start_time: datetime) -> MeetingDetails:
        """
        Finalize a booking (API integration placeholder).
        """
        logger.info(f"Booking meeting for {lead_email} at {start_time}")
        
        # Mocking successful booking
        return MeetingDetails(
            status="scheduled",
            meeting_link=f"https://cal.com/autopilot-sales/meeting-{lead_email.split('@')[0]}",
            scheduled_at=start_time
        )

    async def process_interaction(self, lead_id: str, org_id: str, message_content: str, knowledge_base_context: Optional[str] = None, availability: Optional[List[str]] = None) -> Dict:
        """
        High-level method to process an incoming message and decide on the action.
        """
        classification = await self.classify_reply(message_content)
        
        # Log interaction to DB
        await self.log_interaction(lead_id, message_content, classification.intent)
        
        result = {
            "intent": classification.intent,
            "confidence": classification.confidence,
            "response": None,
            "action": None
        }
        
        if classification.intent == "Interested":
            if availability:
                proposal = await self.propose_meetings(availability)
                result["response"] = proposal.response
                result["action"] = "propose_slots"
            else:
                result["response"] = "That's great! Here's my booking link to find a time that works: https://cal.com/autopilot-sales"
                result["action"] = "send_link"
            
            # Update status to replied
            await self.update_lead_status(lead_id, "replied")
                
        elif classification.intent == "Question":
            if knowledge_base_context:
                answer = await self.handle_question(message_content, knowledge_base_context)
                result["response"] = answer
                result["action"] = "answer_question"
            else:
                result["response"] = "That's a great question. Let me check the details and get back to you in a moment."
                result["action"] = "forward_to_human"
            await self.update_lead_status(lead_id, "replied")
                
        elif classification.intent == "Not Interested":
            result["response"] = "Thanks for letting me know. I've updated our records."
            result["action"] = "reject_lead"
            await self.update_lead_status(lead_id, "rejected")
            
        elif classification.intent == "OOO":
            result["action"] = "wait_and_followup"
            
        else:
            result["action"] = "manual_review"
            
        return result

    async def log_interaction(self, lead_id: str, content: str, sentiment: str):
        """
        Log an incoming prospect reply to the interactions table.
        """
        interaction_id = str(uuid.uuid4())
        # Escape single quotes in content
        safe_content = content.replace("'", "''")
        sql = f"INSERT INTO interactions (id, lead_id, content, sentiment, received_at) VALUES ('{interaction_id}', '{lead_id}', '{safe_content}', '{sentiment}', datetime('now'))"
        self._execute_db_query(sql)
        logger.info(f"Logged interaction {interaction_id} for lead {lead_id}")

    async def update_lead_status(self, lead_id: str, status: str):
        """
        Update the lead's status in the leads table.
        """
        sql = f"UPDATE leads SET status = '{status}', updated_at = datetime('now') WHERE id = '{lead_id}'"
        self._execute_db_query(sql)
        logger.info(f"Updated lead {lead_id} status to {status}")

    async def create_meeting_record(self, lead_id: str, org_id: str, meeting_details: MeetingDetails):
        """
        Create a new meeting record in the meetings table.
        """
        meeting_id = str(uuid.uuid4())
        scheduled_at = meeting_details.scheduled_at.isoformat()
        sql = f"INSERT INTO meetings (id, lead_id, org_id, scheduled_at, meeting_link, status, created_at) VALUES ('{meeting_id}', '{lead_id}', '{org_id}', '{scheduled_at}', '{meeting_details.meeting_link}', '{meeting_details.status}', datetime('now'))"
        self._execute_db_query(sql)
        logger.info(f"Created meeting record {meeting_id} for lead {lead_id}")
