"""
Dashboard API - Lead Routes

Endpoints for lead listing, filtering, and management.
"""

from fastapi import APIRouter, Query
from typing import Optional

router = APIRouter(prefix="/api/leads", tags=["leads"])


MOCK_LEADS = [
    {
        "id": "lead-001",
        "first_name": "Sarah",
        "last_name": "Chen",
        "email": "sarah@growthlabs.io",
        "company_name": "GrowthLabs.io",
        "job_title": "Head of Growth",
        "industry": "Marketing & Advertising",
        "source": "apollo",
        "status": "contacted",
        "icp_match_score": 95,
        "created_at": "2026-06-02T10:30:00Z",
        "campaign_id": "camp-001",
        "research_summary": "GrowthLabs provides performance marketing services. Recent LinkedIn post about scaling challenges.",
    },
    {
        "id": "lead-002",
        "first_name": "Marcus",
        "last_name": "Williams",
        "email": "marcus@seofirm.co",
        "company_name": "SEO Firm Co",
        "job_title": "CEO",
        "industry": "Search Engine Optimization",
        "source": "apollo",
        "status": "rejected",
        "icp_match_score": 65,
        "created_at": "2026-06-02T11:00:00Z",
        "campaign_id": "camp-001",
        "research_summary": "Premium SEO consulting for enterprise clients.",
    },
    {
        "id": "lead-003",
        "first_name": "Elena",
        "last_name": "Rodriguez",
        "email": "elena@devshop.com",
        "company_name": "DevShop Studios",
        "job_title": "VP of Sales",
        "industry": "Software Development",
        "source": "apollo",
        "status": "replied",
        "icp_match_score": 100,
        "created_at": "2026-06-03T09:00:00Z",
        "campaign_id": "camp-001",
        "research_summary": "Custom software development shop. VP interested in pipeline automation.",
    },
    {
        "id": "lead-004",
        "first_name": "James",
        "last_name": "Thompson",
        "email": "james@consultancy.pro",
        "company_name": "Thompson Consulting",
        "job_title": "Founder",
        "industry": "Management Consulting",
        "source": "linkedin",
        "status": "booked",
        "icp_match_score": 90,
        "created_at": "2026-06-03T14:00:00Z",
        "campaign_id": "camp-001",
        "research_summary": "Boutique consulting firm. Meeting booked for June 15.",
    },
    {
        "id": "lead-005",
        "first_name": "Priya",
        "last_name": "Patel",
        "email": "priya@rankwave.com",
        "company_name": "RankWave Agency",
        "job_title": "Head of Sales",
        "industry": "Marketing & Advertising",
        "source": "directory",
        "status": "qualified",
        "icp_match_score": 88,
        "created_at": "2026-06-04T16:00:00Z",
        "campaign_id": "camp-001",
        "research_summary": "Fast-growing SEO agency. Recently expanded to UK market.",
    },
    {
        "id": "lead-006",
        "first_name": "David",
        "last_name": "Kim",
        "email": "david@toprank.io",
        "company_name": "TopRank Digital",
        "job_title": "Growth Marketing Director",
        "industry": "Digital Marketing",
        "source": "apollo",
        "status": "discovered",
        "icp_match_score": 82,
        "created_at": "2026-06-06T08:00:00Z",
        "campaign_id": "camp-002",
        "research_summary": "Full-service digital marketing agency. Targeting B2B SaaS clients.",
    },
    {
        "id": "lead-007",
        "first_name": "Anna",
        "last_name": "Bergström",
        "email": "anna@nordicconsult.se",
        "company_name": "Nordic Consult AB",
        "job_title": "CEO",
        "industry": "Management Consulting",
        "source": "linkedin",
        "status": "discovered",
        "icp_match_score": 75,
        "created_at": "2026-06-06T10:00:00Z",
        "campaign_id": "camp-002",
        "research_summary": "Stockholm-based management consulting firm. Focus on digital transformation.",
    },
]


@router.get("")
async def list_leads(
    status: Optional[str] = Query(None, description="Filter by lead status"),
    campaign_id: Optional[str] = Query(None, description="Filter by campaign"),
    limit: int = Query(50, description="Max results"),
    offset: int = Query(0, description="Pagination offset"),
):
    """List leads with optional filters."""
    filtered = MOCK_LEADS

    if status:
        filtered = [l for l in filtered if l["status"] == status]
    if campaign_id:
        filtered = [l for l in filtered if l["campaign_id"] == campaign_id]

    total = len(filtered)
    page = filtered[offset:offset + limit]

    return {
        "total": total,
        "leads": page,
        "limit": limit,
        "offset": offset,
    }


@router.get("/{lead_id}")
async def get_lead(lead_id: str):
    """Get detailed information about a specific lead."""
    lead = next((l for l in MOCK_LEADS if l["id"] == lead_id), None)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    return {
        **lead,
        "message_history": [
            {
                "channel": "email",
                "subject": "Quick question re: GrowthLabs.io",
                "sent_at": "2026-06-03T10:00:00Z",
                "status": "sent",
            },
        ],
        "interactions": [
            {
                "content": "Thanks for reaching out! I'd be interested in learning more.",
                "sentiment": "positive",
                "received_at": "2026-06-03T14:30:00Z",
            },
        ] if lead["status"] in ("replied", "booked") else [],
    }


@router.post("/{lead_id}/approve")
async def approve_lead(lead_id: str):
    """Manually approve a lead for outreach."""
    return {
        "id": lead_id,
        "status": "approved",
        "message": "Lead approved for outreach. Message will be generated shortly.",
    }