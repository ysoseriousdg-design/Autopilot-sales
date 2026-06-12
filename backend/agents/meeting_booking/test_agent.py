import asyncio
import logging
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from backend.agents.meeting_booking import MeetingBookingAgent

# Configure logging
logging.basicConfig(level=logging.INFO)

async def test_agent_flow():
    # Mock Gemini client
    mock_model = MagicMock()
    
    # Setup mock responses
    # 1. Classification: Interested
    mock_response_interested = MagicMock()
    mock_response_interested.text = '{"intent": "Interested", "reasoning": "Prospect wants to learn more", "confidence": 0.95}'
    
    # 2. Proposal
    mock_response_proposal = MagicMock()
    mock_response_proposal.text = '{"response": "I have time on Wednesday at 2pm. Does that work?", "proposed_slots": ["2023-10-25T14:00:00"]}'
    
    # 3. Question
    mock_response_question = MagicMock()
    mock_response_question.text = '{"intent": "Question", "reasoning": "Asks about pricing", "confidence": 0.9}'
    
    mock_response_answer = MagicMock()
    mock_response_answer.text = '{"response": "Our pricing starts at $99/mo for the automated tier. Does that clarify things?"}'

    # Create agent with mock
    agent = MeetingBookingAgent(gemini_api_key="mock-key")
    agent.model = mock_model
    
    # Test case 1: Interested prospect
    print("\n--- Test Case 1: Interested Prospect ---")
    mock_model.generate_content.side_effect = [mock_response_interested, mock_response_proposal]
    result = await agent.process_interaction(
        lead_id="lead-123",
        org_id="org-456",
        message_content="Sounds interesting, I'd like to learn more.",
        availability=["2023-10-25T14:00:00", "2023-10-26T10:00:00"]
    )
    print(f"Result: {result}")
    
    # Test case 2: Question about pricing
    print("\n--- Test Case 2: Question about Pricing ---")
    mock_model.generate_content.side_effect = [mock_response_question, mock_response_answer]
    result = await agent.process_interaction(
        lead_id="lead-789",
        org_id="org-456",
        message_content="How much does this cost?",
        knowledge_base_context="Pricing: Automated tier is $99/mo. Scale tier is $249/mo."
    )
    print(f"Result: {result}")

    # Test case 3: Booking a meeting
    print("\n--- Test Case 3: Finalizing a Booking ---")
    meeting = await agent.book_meeting("prospect@example.com", datetime.fromisoformat("2023-10-25T14:00:00"))
    print(f"Meeting Details: {meeting}")
    await agent.create_meeting_record("lead-123", "org-456", meeting)

if __name__ == "__main__":
    asyncio.run(test_agent_flow())
