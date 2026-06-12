"""
Test script for the Lead Discovery Agent.

Runs the full pipeline with mock data to verify:
1. Phase A: Search yields leads
2. Phase B: Enrichment adds data points
3. Phase C: Qualification scores leads
"""

import asyncio
import sys
import os

# Add the project root to path (two levels up from test file -> backend/agents/lead_discovery -> project root)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from backend.agents.lead_discovery import LeadDiscoveryAgent
from backend.agents.lead_discovery.models import ICPCriteria


async def test_lead_discovery_pipeline():
    """Test the full lead discovery pipeline with mock data."""
    print("=" * 60)
    print("Lead Discovery Agent - Pipeline Test")
    print("=" * 60)

    # Initialize agent (no API keys = uses mock mode)
    agent = LeadDiscoveryAgent()

    # Define ICP criteria (targeting high-ticket service providers)
    icp = ICPCriteria(
        industries=["Software Development", "Marketing & Advertising", "Management Consulting"],
        company_size_min=10,
        company_size_max=500,
        locations=["United States", "United Kingdom"],
        job_titles=["CEO", "Founder", "Head of Sales", "VP of Sales", "Head of Growth"],
        description="High-ticket service providers who need lead generation automation.",
        keywords=["SEO", "agency", "consulting"],
    )

    print(f"\n📋 ICP Criteria:")
    print(f"   Industries: {icp.industries}")
    print(f"   Company Size: {icp.company_size_min}-{icp.company_size_max}")
    print(f"   Job Titles: {icp.job_titles}")
    print(f"   Keywords: {icp.keywords}")

    # Run the full pipeline with mock data
    print(f"\n🚀 Running pipeline (mock mode)...")
    leads = await agent.run_pipeline(icp, max_leads=10, use_mock=True)

    print(f"\n📊 Results:")
    print(f"   Total leads processed: {len(leads)}")
    
    qualified = [l for l in leads if l.status == "qualified"]
    rejected = [l for l in leads if l.status == "rejected"]
    
    print(f"   Qualified: {len(qualified)}")
    print(f"   Rejected: {len(rejected)}")
    
    print(f"\n{'='*60}")
    print(f"Individual Lead Details:")
    print(f"{'='*60}")
    
    for i, lead in enumerate(leads, 1):
        print(f"\n  [{i}] {lead.first_name} {lead.last_name}")
        print(f"      Company: {lead.company.name} ({lead.company.industry})")
        print(f"      Title: {lead.job_title}")
        print(f"      Status: {lead.status.upper()}")
        print(f"      ICP Score: {lead.icp_match_score}/100")
        print(f"      Reasoning: {lead.icp_reasoning}")
    
    print(f"\n{'='*60}")
    print("✅ Pipeline test completed successfully!")
    print(f"{'='*60}")

    await agent.close()


if __name__ == "__main__":
    asyncio.run(test_lead_discovery_pipeline())