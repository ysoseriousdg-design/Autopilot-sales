"""
Test script for the Personalized Outreach Agent.

Tests the full pipeline:
1. Deep research on leads
2. Message generation (email + LinkedIn)
3. Delivery logging
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from backend.agents.outreach import OutreachAgent
from backend.agents.lead_discovery.models import LeadData, CompanyInfo
from backend.agents.outreach.models import ResearchFindings


async def test_outreach_pipeline():
    """Test the full outreach pipeline with mock data."""
    print("=" * 60)
    print("Personalized Outreach Agent - Pipeline Test")
    print("=" * 60)

    # Initialize agent (no API keys = uses mock mode)
    agent = OutreachAgent()

    # Create a test lead (qualified prospect)
    lead = LeadData(
        first_name="Sarah",
        last_name="Chen",
        email="sarah@growthlabs.io",
        linkedin_url="https://linkedin.com/in/sarahchen",
        company=CompanyInfo(
            name="GrowthLabs.io",
            website="https://growthlabs.io",
            industry="Marketing & Advertising",
            size_range="50-200",
            description="GrowthLabs is a performance marketing agency specializing in SEO and paid acquisition.",
        ),
        job_title="Head of Growth",
        source="apollo",
        status="qualified",
        icp_match_score=85,
    )

    campaign_id = "test-campaign-001"

    # Run the full pipeline (generate only, don't send)
    print(f"\n📋 Lead: {lead.first_name} {lead.last_name} - {lead.job_title} @ {lead.company.name}")
    print(f"📧 Email: {lead.email}")
    print(f"🔗 LinkedIn: {lead.linkedin_url}")

    # Phase 1: Research
    print(f"\n🔍 Phase 1: Deep Research...")
    research = await agent.research_lead(lead)
    print(f"   Research Summary: {research.research_summary}")
    print(f"   Pain Points: {research.pain_points}")
    print(f"   Recent News: {research.recent_news}")

    # Phase 2: Generate Email
    print(f"\n📝 Phase 2: Message Generation...")
    print(f"\n--- Email Message ---")
    email_msg = await agent.generate_message(lead, research, channel="email")
    print(f"   Subject: {email_msg.subject}")
    print(f"   Body:\n{email_msg.body}")

    # Phase 2b: Generate LinkedIn message
    print(f"\n--- LinkedIn Message ---")
    li_msg = await agent.generate_message(lead, research, channel="linkedin")
    print(f"   Body: {li_msg.body}")

    # Phase 3: Mock Delivery
    print(f"\n📤 Phase 3: Delivery...")
    print(f"   [MOCK] Email would be sent to: {lead.email}")
    print(f"   [MOCK] LinkedIn message would be sent to: {lead.linkedin_url}")

    # Run full pipeline (generate only)
    print(f"\n{'='*60}")
    print(f"🚀 Running full outreach pipeline (generate-only mode)...")
    result = await agent.run_outreach_pipeline(
        lead=lead,
        campaign_id=campaign_id,
        send_now=False,
    )
    
    print(f"\n📊 Pipeline Result:")
    print(f"   Research Summary: {result['research'].research_summary[:80]}...")
    print(f"   Email Subject: {result['email_message'].subject}")
    print(f"   Email Body: {result['email_message'].body[:100]}...")
    print(f"   Status: {result['status']}")

    # Test sequence generation
    print(f"\n📋 Generating multi-touch sequence (4 steps)...")
    seq_results = await agent.run_sequence_pipeline(
        lead=lead,
        campaign_id=campaign_id,
        send_now=False,
    )
    for sr in seq_results:
        print(f"   Step {sr['step']}: [{sr['channel']}] Day {sr['delay_days']} - "
              f"Subject: \"{sr['message'].subject or 'N/A'}\"")

    print(f"\n{'='*60}")
    print("✅ Outreach Agent pipeline test completed successfully!")
    print(f"{'='*60}")


if __name__ == "__main__":
    asyncio.run(test_outreach_pipeline())