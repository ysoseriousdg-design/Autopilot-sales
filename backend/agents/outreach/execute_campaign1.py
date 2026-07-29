"""
Campaign #1 Outreach Execution - Phase 1

Executes personalized email outreach for all 19 qualified leads
in Campaign 'Autopilot Sales - GTM Campaign #1'.

For each lead:
1. Generate a personalized email
2. SEND via SendGrid FIRST (with retry + response checking)
3. ONLY THEN log to outreach_logs and update lead status

FIXED (2026-07-28): Now uses the shared EmailSender. DB writes ONLY
happen after a confirmed 2xx response from SendGrid.
"""

import asyncio
import json
import os
import sys
import uuid
from datetime import datetime

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure env
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ.setdefault("OPENAI_API_KEY", "")

# Try loading .env
env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(env_path):
    with open(env_path) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

# Use the shared, audited email sender
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.email_sender import EmailSender


def run_sql(sql: str):
    """Execute SQL via team-db CLI."""
    import subprocess
    try:
        result = subprocess.check_output(["team-db", sql], stderr=subprocess.STDOUT, timeout=30)
        decoded = result.decode("utf-8").strip()
        if decoded:
            return json.loads(decoded)
        return None
    except Exception as e:
        print(f"  [DB Error] {e}")
        return None


def get_qualified_leads(campaign_id: str) -> list:
    """Fetch all qualified leads for the campaign."""
    rows = run_sql(
        f"SELECT id, first_name, last_name, email, company_name, job_title, "
        f"company_industry, website, linkedin_url, icp_match_score, icp_reasoning "
        f"FROM leads WHERE campaign_id = '{campaign_id}' AND status = 'qualified'"
    )
    return rows if rows else []


def log_outreach(lead_id: str, campaign_id: str, subject: str, body: str,
                 channel: str = "email", status: str = "sent",
                 message_id: str = None) -> bool:
    """Log an outreach message in the outreach_logs table — ONLY call after confirmed send."""
    log_id = str(uuid.uuid4())
    msg_id = message_id or f"msg_{uuid.uuid4().hex[:12]}"
    now = datetime.utcnow().isoformat()

    safe_body = body.replace("'", "''")
    safe_subject = (subject or "").replace("'", "''")

    sql = (
        f"INSERT INTO outreach_logs (id, lead_id, campaign_id, channel, subject, "
        f"content, status, sent_at, message_id) VALUES ("
        f"'{log_id}', '{lead_id}', '{campaign_id}', '{channel}', "
        f"'{safe_subject}', '{safe_body}', '{status}', '{now}', '{msg_id}')"
    )
    result = run_sql(sql)
    return result is not None


def update_lead_status(lead_id: str, status: str = "contacted") -> bool:
    """Update a lead's status."""
    now = datetime.utcnow().isoformat()
    sql = f"UPDATE leads SET status = '{status}', updated_at = '{now}' WHERE id = '{lead_id}'"
    result = run_sql(sql)
    return result is not None


def generate_email(lead: dict) -> dict:
    """Generate a personalized email for a lead (mock mode)."""
    first = lead.get("first_name", "")
    last = lead.get("last_name", "")
    company = lead.get("company_name", "")
    title = lead.get("job_title", "")
    industry = lead.get("company_industry") or "technology"

    hook = f"I came across {company} and the work you're doing as {title}"
    if "Founder" in title or "CEO" in title:
        hook = f"I've been following {company}'s growth in the {industry} space"
    elif "Growth" in title:
        hook = f"Noticed how {company} is scaling in {industry} - impressive stuff"

    subject = f"Quick question re: {company}"

    body = (
        f"Hi {first},\n\n"
        f"{hook}. It's clear you're building something meaningful.\n\n"
        f"We help agencies and service providers automate their prospecting "
        f"so teams can focus on closing, not cold outreach. "
        f"Given your role as {title}, I thought this might be relevant.\n\n"
        f"Open to a quick 10-minute call to exchange ideas?\n\n"
        f"Best,\n"
        f"Alex\n"
        f"Autopilot Sales"
    )

    return {"subject": subject, "body": body}


async def execute_outreach():
    """Execute Phase 1 outreach for all qualified leads."""
    CAMPAIGN_ID = "11111111-1111-1111-1111-111111111111"

    print("=" * 70)
    print("AUTOPILOT SALES - CAMPAIGN #1 OUTREACH EXECUTION")
    print("Phase 1: Personalized Email Outreach")
    print("=" * 70)

    # Initialize shared email sender
    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("FROM_EMAIL", "hello@autopilotsales.ai")
    email_sender = EmailSender(api_key=api_key, from_email=from_email)

    # Step 1: Fetch leads
    print(f"\n📡 Fetching qualified leads...")
    leads = get_qualified_leads(CAMPAIGN_ID)
    print(f"   Found {len(leads)} qualified leads")

    if not leads:
        print("   No leads to process. Exiting.")
        return

    # Step 2: Process each lead
    results = {"success": 0, "failed": 0, "skipped": 0}
    for i, lead in enumerate(leads, 1):
        lead_id = lead.get("id", "")
        email = lead.get("email", "")
        name = f"{lead.get('first_name', '')} {lead.get('last_name', '')}"
        company = lead.get("company_name", "")

        print(f"\n  [{i}/{len(leads)}] {name} - {company} ({email})")

        if not email:
            print(f"    ⚠️  No email address. Skipping.")
            results["skipped"] += 1
            continue

        try:
            # Generate personalized email
            msg = generate_email(lead)

            # SEND FIRST via the shared EmailSender
            print(f"    📤 Sending to {email}...")
            send_result = email_sender.send(
                to_email=email,
                subject=msg["subject"],
                body=msg["body"],
            )

            if send_result.success:
                # ONLY NOW log to DB and update lead status
                logged = log_outreach(
                    lead_id=lead_id,
                    campaign_id=CAMPAIGN_ID,
                    subject=msg["subject"],
                    body=msg["body"],
                    status="sent",
                    message_id=send_result.message_id,
                )

                if logged:
                    updated = update_lead_status(lead_id, "contacted")
                    if updated:
                        print(f"    ✅ Sent & logged (attempts={send_result.attempts}). Status → contacted")
                        results["success"] += 1
                    else:
                        print(f"    ⚠️  Sent but status update failed")
                        results["failed"] += 1
                else:
                    print(f"    ⚠️  Sent but log failed")
                    results["failed"] += 1

            elif send_result.is_mock:
                print(f"    ⚠️  Mock mode — skipping (no real send)")
                results["skipped"] += 1
            else:
                print(f"    ❌ Send failed: {send_result.error}")
                # Log the failure (not as "sent"!)
                log_outreach(
                    lead_id=lead_id,
                    campaign_id=CAMPAIGN_ID,
                    subject=msg["subject"],
                    body=msg["body"],
                    status="failed",
                    message_id=send_result.message_id or "failed",
                )
                results["failed"] += 1

        except Exception as e:
            print(f"    ❌ Error: {e}")
            results["failed"] += 1

    # Step 3: Summary
    print(f"\n{'=' * 70}")
    print(f"OUTREACH EXECUTION COMPLETE")
    print(f"{'=' * 70}")
    print(f"   Total leads processed: {len(leads)}")
    print(f"   Successfully contacted: {results['success']}")
    print(f"   Failed: {results['failed']}")
    print(f"   Skipped (no email / mock): {results['skipped']}")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    asyncio.run(execute_outreach())
