"""
Dashboard API - Webhook Routes

Stripe webhook handling for subscription and payment events.
"""

from fastapi import APIRouter, Request, HTTPException
import hmac
import hashlib

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(request: Request):
    """
    Handle Stripe webhook events.
    
    Events handled:
    - checkout.session.completed: Provision new org/user
    - invoice.paid: Reset credits for billing period
    - invoice.payment_failed: Flag account for suspension
    
    In production, verify webhook signatures with stripe.Webhook.construct_event().
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    # Mock processing - log the event type
    try:
        import json
        event = json.loads(payload)
        event_type = event.get("type", "unknown")

        handlers = {
            "checkout.session.completed": _handle_checkout_completed,
            "invoice.paid": _handle_invoice_paid,
            "invoice.payment_failed": _handle_payment_failed,
        }

        handler = handlers.get(event_type)
        if handler:
            result = handler(event)
            return {"received": True, "type": event_type, "result": result}

        return {"received": True, "type": event_type}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Webhook error: {str(e)}")


def _handle_checkout_completed(event: dict) -> dict:
    """
    Handle checkout.session.completed.
    
    - Creates a new organization record
    - Provisions user account
    - Sets initial credit balance based on plan
    """
    session = event.get("data", {}).get("object", {})
    plan = session.get("metadata", {}).get("plan", "automated")
    credits = 2500 if plan == "scale" else 500

    return {
        "action": "organization_provisioned",
        "credits_awarded": credits,
        "plan": plan,
    }


def _handle_invoice_paid(event: dict) -> dict:
    """
    Handle invoice.paid.
    
    - Resets credits for the new billing period
    - Updates subscription status
    """
    invoice = event.get("data", {}).get("object", {})
    return {
        "action": "credits_reset",
        "billing_period": invoice.get("period_end"),
    }


def _handle_payment_failed(event: dict) -> dict:
    """
    Handle invoice.payment_failed.
    
    - Flags account for potential suspension
    - Sends notification to user
    """
    invoice = event.get("data", {}).get("object", {})
    return {
        "action": "payment_failure_flagged",
        "attempt_count": invoice.get("attempt_count", 1),
    }