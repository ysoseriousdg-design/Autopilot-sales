"""
Dashboard API - Analytics Routes

Endpoints for funnel metrics, daily stats, and performance data.
"""

from fastapi import APIRouter
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/funnel")
async def get_funnel():
    """Get funnel conversion data for the chart."""
    return {
        "stages": [
            {"name": "Discovered", "count": 245, "color": "#3B82F6"},
            {"name": "Qualified", "count": 168, "color": "#8B5CF6"},
            {"name": "Contacted", "count": 142, "color": "#EC4899"},
            {"name": "Replied", "count": 38, "color": "#F59E0B"},
            {"name": "Booked", "count": 12, "color": "#10B981"},
        ],
        "conversion_rates": {
            "discovery_to_qualified": "68.6%",
            "qualified_to_contacted": "84.5%",
            "contacted_to_replied": "26.8%",
            "replied_to_booked": "31.6%",
        },
    }


@router.get("/daily-stats")
async def get_daily_stats():
    """Get daily volume data for time-series charts."""
    days = 14
    base = datetime.utcnow()
    discovery_data = []
    outreach_data = []

    for i in range(days - 1, -1, -1):
        day = base - timedelta(days=i)
        date_str = day.strftime("%Y-%m-%d")
        discovery_data.append({
            "date": date_str,
            "leads_discovered": 8 + (i % 7) * 3,
            "qualified": 5 + (i % 5) * 2,
        })
        outreach_data.append({
            "date": date_str,
            "emails_sent": 12 + (i % 4) * 5,
            "linkedin_sent": 3 + (i % 3) * 2,
            "replies": i % 3,
        })

    return {
        "discovery": discovery_data,
        "outreach": outreach_data,
    }


@router.get("/overview")
async def get_overview():
    """Get high-level overview metrics for the dashboard."""
    return {
        "total_leads_found": 245,
        "total_qualified": 168,
        "messages_sent": 725,
        "total_replies": 38,
        "meetings_booked": 12,
        "active_campaigns": 2,
        "credits_used": 725,
        "credits_limit": 2500,
        "current_plan": "Scale",
        "weekly_change": {
            "leads_found": 12.5,
            "messages_sent": 8.3,
            "replies": -2.1,
            "meetings": 25.0,
        },
    }

@router.get("/heatmap")
async def get_heatmap():
    """Get reply engagement heatmap data."""
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    hours = list(range(8, 19))  # 8 AM to 6 PM
    data = []

    for day_idx, day in enumerate(days):
        for hour in hours:
            # More activity mid-week during business hours
            if day_idx < 5 and 9 <= hour <= 16:
                value = 3 + (day_idx * hour) % 5
            else:
                value = 0
            data.append({"day": day, "hour": f"{hour}:00", "value": value})

    return {"data": data, "days": days, "hours": [f"{h}:00" for h in hours]}