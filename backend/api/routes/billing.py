"""
Dashboard API - Billing Routes

Endpoints for Stripe Checkout, subscription management, and credit usage.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/billing", tags=["billing"])


class CheckoutRequest(BaseModel):
    """Request to create a Stripe Checkout session."""
    price_id: str
    success_url: str = "http://localhost:5173/dashboard?session_id={CHECKOUT_SESSION_ID}"
    cancel_url: str = "http://localhost:5173/billing"


@router.post("/create-checkout-session")
async def create_checkout_session(req: CheckoutRequest):
    """
    Create a Stripe Checkout session for subscription signup.
    
    In production, this creates a Stripe Checkout Session and returns the URL.
    """
    # Mock: return simulated checkout URL
    return {
        "url": f"https://checkout.stripe.com/pay/cs_test_mock_{req.price_id}",
        "session_id": f"cs_test_mock_{req.price_id}",
    }


@router.get("/usage")
async def get_usage():
    """Get current month's credit usage and limits."""
    return {
        "plan": {
            "name": "Scale",
            "price": 249,
            "interval": "month",
        },
        "credits": {
            "total": 2500,
            "used": 725,
            "remaining": 1775,
            "reset_date": "2026-07-01T00:00:00Z",
            "percentage_used": 29.0,
        },
        "usage_breakdown": [
            {"category": "Lead Discovery", "credits": 245, "percentage": 33.8},
            {"category": "Outreach Sent", "credits": 480, "percentage": 66.2},
        ],
        "cost_metrics": {
            "cost_per_lead": 0.40,
            "cost_per_meeting": 14.58,
            "monthly_spend": 249.00,
        },
    }


@router.post("/portal")
async def create_portal_session():
    """
    Generate a Stripe Customer Portal link for subscription management.
    
    In production, this creates a Stripe Billing Portal session.
    """
    return {
        "url": "https://billing.stripe.com/p/session/mock_portal_session",
    }


@router.post("/top-up")
async def buy_more_credits(amount: int = 500):
    """Purchase additional credits via Stripe Payment Intent."""
    price_per_credit = 0.50  # $0.50 per additional credit
    total = amount * price_per_credit

    return {
        "credits": amount,
        "total": total,
        "currency": "usd",
        "payment_url": f"https://checkout.stripe.com/pay/topup_mock_{amount}",
    }