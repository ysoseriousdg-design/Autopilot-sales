"""
Dashboard API - Campaign Routes

CRUD endpoints for campaign management.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])

# In-memory mock store (will be replaced with DB queries)
MOCK_CAMPAIGNS = []


@router.get("")
async def list_campaigns():
    """List all campaigns for the organization."""
    return {
        "campaigns": [
            {
                "id": "camp-001",
                "name": "SEO Agency Outreach - Q3",
                "description": "Targeting top SEO agencies in the US and UK",
                "status": "active",
                "icp_details": {
                    "industries": ["Search Engine Optimization", "Marketing & Advertising"],
                    "company_size_min": 10,
                    "company_size_max": 200,
                    "job_titles": ["CEO", "Founder", "Head of Growth"],
                    "locations": ["United States", "United Kingdom"],
                },
                "stats": {
                    "leads_found": 47,
                    "qualified": 32,
                    "contacted": 28,
                    "replied": 8,
                    "meetings": 3,
                },
                "created_at": "2026-06-01T00:00:00Z",
                "updated_at": "2026-06-07T00:00:00Z",
            },
            {
                "id": "camp-002",
                "name": "SaaS Consulting Firms - Europe",
                "description": "Expanding into European SaaS consultants",
                "status": "draft",
                "icp_details": {
                    "industries": ["Software Development", "IT Consulting"],
                    "company_size_min": 50,
                    "company_size_max": 500,
                    "job_titles": ["VP of Sales", "Head of Partnerships"],
                    "locations": ["Germany", "France", "Netherlands"],
                },
                "stats": {
                    "leads_found": 0,
                    "qualified": 0,
                    "contacted": 0,
                    "replied": 0,
                    "meetings": 0,
                },
                "created_at": "2026-06-05T00:00:00Z",
                "updated_at": "2026-06-05T00:00:00Z",
            },
        ]
    }


@router.post("")
async def create_campaign(campaign: dict):
    """Create a new campaign."""
    return {
        "id": "camp-new",
        **campaign,
        "status": "draft",
        "created_at": datetime.utcnow().isoformat(),
        "message": "Campaign created successfully",
    }


@router.patch("/{campaign_id}")
async def update_campaign(campaign_id: str, updates: dict):
    """Update campaign settings (pause, modify ICP, etc.)."""
    return {
        "id": campaign_id,
        **updates,
        "updated_at": datetime.utcnow().isoformat(),
        "message": "Campaign updated successfully",
    }


@router.get("/{campaign_id}")
async def get_campaign(campaign_id: str):
    """Get detailed campaign information."""
    return {
        "id": campaign_id,
        "name": "SEO Agency Outreach - Q3",
        "status": "active",
        "description": "Targeting top SEO agencies in the US and UK",
        "icp_details": {
            "industries": ["Search Engine Optimization", "Marketing & Advertising"],
        },
        "base_template": "Hi {{first_name}}, I noticed {{company_name}}...",
        "created_at": "2026-06-01T00:00:00Z",
    }