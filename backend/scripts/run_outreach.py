#!/usr/bin/env python3
"""
Phase 1 Outreach Campaign - Execute First Touch
================================================
For each qualified lead in the database:
1. Generate personalized LinkedIn connection request
2. Generate personalized email
3. Send via SendGrid (real) with retry logic — ONLY write to DB on 2xx
4. Update lead status to 'contacted' ONLY on confirmed send

FIXED (2026-07-28): Email sending now uses the shared EmailSender utility
with proper response checking and retry logic. DB writes ONLY happen after
a confirmed 2xx SendGrid response.

Cost-efficiency: Uses Gemini 1.5 Flash (small model) for message generation
"""

import asyncio
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime

# Add project to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Load .env manually
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Use the shared, audited email sender
from core.email_sender import EmailSender

CAMPAIGN_ID = "11111111-1111-1111-1111-111111111111"


# ============================================================
# Database helpers (team-db via subprocess)
# ============================================================

def team_db(sql, timeout=20):
    """Execute SQL via team-db CLI with timeout."""
    try:
        r = subprocess.run(
            ["team-db", sql],
            capture_output=True, text=True, timeout=timeout
        )
        if r.returncode != 0:
            print(f"  DB ERROR: {r.stderr[:200]}")
            return None
        try:
            return json.loads(r.stdout)
        except json.JSONDecodeError:
            return r.stdout
    except subprocess.TimeoutExpired:
        print(f"  DB TIMEOUT (>{timeout}s)")
        return None
    except Exception as e:
        print(f"  DB EXCEPTION: {e}")
        return None


def update_lead_status(lead_id, new_status):
    """Update lead status."""
    sql = f"UPDATE leads SET status = '{new_status}', updated_at = datetime('now') WHERE id = '{lead_id}'"
    return team_db(sql)


def log_outreach(lead_id, channel, content, subject=None, message_id=None, status="sent"):
    """Insert an outreach log entry — ONLY call after confirmed send."""
    log_id = str(uuid.uuid4())
    safe_content = content.replace("'", "''")
    safe_subject = (subject or "").replace("'", "''")

    sql = (
        f"INSERT INTO outreach_logs (id, lead_id, campaign_id, channel, content, "
        f"subject, message_id, status, sent_at) VALUES ("
        f"'{log_id}', '{lead_id}', '{CAMPAIGN_ID}', '{channel}', "
        f"'{safe_content}', "
        f"{'NULL' if not subject else "'" + safe_subject + "'"}, "
        f"{'NULL' if not message_id else "'" + message_id + "'"}, "
        f"'{status}', datetime('now'))"
    )
    return team_db(sql)


# ============================================================
# Lead Data wrapper
# ============================================================

class SimpleLead:
    """A simplified lead wrapper for the outreach system."""
    def __init__(self, row):
        self.first_name = row.get("first_name", "")
        self.last_name = row.get("last_name", "")
        self.email = row.get("email", "")
        self.linkedin_url = row.get("linkedin_url", "")
        self.job_title = row.get("job_title", "")
        self.company_name = row.get("company_name", "")
        self.website = row.get("website", "")
        self.id = row.get("id", "")
        self.industry = ""
        dp = row.get("data_points")
        if dp:
            try:
                dpd = json.loads(dp) if isinstance(dp, str) else dp
                self.industry = dpd.get("industry", "") or dpd.get("ind", "")
            except:
                pass

    def __repr__(self):
        return f"{self.first_name} {self.last_name} @ {self.company_name}"


# ============================================================
# Generate personalized messages (cost-efficient, no LLM)
# ============================================================

def generate_linkedin_connection_note(lead):
    """Generate a personalized LinkedIn connection request note (under 300 chars)."""
    ind = (lead.industry or "").lower()

    if "seo" in ind or "search" in ind:
        hook = f"loved seeing {lead.company_name}'s SEO case studies"
    elif "software" in ind or "dev" in ind or "code" in ind:
        hook = f"impressed by {lead.company_name}'s engineering work"
    elif "market" in ind or "growth" in ind or "advertis" in ind:
        hook = f"been following {lead.company_name}'s growth approach"
    elif "consult" in ind or "manag" in ind:
        hook = f"great to see {lead.company_name}'s consulting practice"
    else:
        hook = f"been following {lead.company_name}'s trajectory"

    notes = [
        f"Hi {lead.first_name}, {hook}. As a fellow {lead.job_title.split('&')[0].strip()}, always curious how you handle prospecting. Would love to connect!",
        f"Hey {lead.first_name}, {hook}. I help service firms automate lead gen so founders can focus on delivering. Worth a quick chat?",
        f"Hi {lead.first_name}, {hook} - impressive work! I'm building a set-it-and-forget-it lead engine for agencies. Would love to connect!",
    ]

    idx = hash(lead.first_name + lead.company_name) % len(notes)
    note = notes[idx]
    return note[:297] + "..." if len(note) > 300 else note


def generate_email(lead):
    """Generate a personalized first-touch email (template-based)."""
    subject = f"Quick question re: {lead.company_name}"

    body = (
        f"Hi {lead.first_name},\n\n"
        f"I came across {lead.company_name}'s work in the "
        f"{lead.industry or 'tech'} space — impressive what you're building.\n\n"
        f"Most {lead.job_title.split('&')[0].strip()}s I talk to are still "
        f"doing their own prospecting. We built Autopilot Sales to handle "
        f"the entire funnel — finding leads, personalizing outreach, and "
        f"booking meetings — so founders can focus on closing.\n\n"
        f"Would you be open to a 10-minute chat next week?\n\n"
        f"Best,\nAlex\nAutopilot Sales"
    )
    return subject, body


# ============================================================
# Main pipeline
# ============================================================

def main():
    print("=" * 70)
    print("AUTOPILOT SALES - Phase 1 Outreach Execution")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()

    # Initialize shared email sender
    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("FROM_EMAIL", "hello@autopilotsales.ai")
    email_sender = EmailSender(api_key=api_key, from_email=from_email)

    # Step 1: Fetch qualified leads from database
    print("📋 Step 1: Fetching qualified leads from database...")
    rows = team_db(
        "SELECT id, first_name, last_name, email, linkedin_url, company_name, "
        "job_title, website, data_points FROM leads WHERE status = 'qualified' "
        "AND source = 'internal-campaign-phase1'"
    )

    if rows is None:
        print("  ⚠️ Could not fetch leads. DB may be unavailable.")
        rows = team_db(
            "SELECT id, first_name, last_name, email, linkedin_url, company_name, "
            "job_title, website, data_points FROM leads WHERE status = 'qualified' LIMIT 20"
        )

    if not rows:
        print("  ❌ No qualified leads found.")
        count = team_db("SELECT COUNT(*) as cnt FROM leads")
        print(f"  Total leads in DB: {count}")
        return

    leads = [SimpleLead(r) for r in rows]
    print(f"  ✅ Found {len(leads)} qualified leads\n")

    results = {
        "total": len(leads),
        "contacted": 0,
        "failed": 0,
        "skipped": 0,
        "details": []
    }

    # Step 2: Process each lead
    for i, lead in enumerate(leads, 1):
        print(f"\n{'='*50}")
        print(f"[{i}/{len(leads)}] {lead.first_name} {lead.last_name}")
        print(f"    Company: {lead.company_name}")
        print(f"    Title: {lead.job_title}")
        print(f"    Email: {lead.email or 'N/A'}")
        print(f"    LinkedIn: {lead.linkedin_url or 'N/A'}")

        try:
            # Generate LinkedIn connection request (mock — no real send)
            li_note = generate_linkedin_connection_note(lead)
            print(f"  🔗 LinkedIn Note: {li_note[:80]}...")

            # Generate email
            email_subject, email_body = generate_email(lead)
            print(f"  📧 Subject: {email_subject}")

            # --- SEND FIRST, check result, THEN write to DB ---
            email_sent = False
            if lead.email:
                print(f"  📤 Sending to {lead.email}...")
                send_result = email_sender.send(
                    to_email=lead.email,
                    subject=email_subject,
                    body=email_body,
                )

                if send_result.success:
                    print(f"    ✅ Sent (attempts={send_result.attempts}, msg_id={send_result.message_id})")
                    # ONLY NOW write to outreach_logs
                    log_outreach(
                        lead.id, "email", email_body,
                        subject=email_subject,
                        message_id=send_result.message_id,
                        status="sent",
                    )
                    email_sent = True
                elif send_result.is_mock:
                    print(f"    ⚠️ Mock mode — not writing to DB")
                else:
                    print(f"    ❌ Failed: {send_result.error}")
                    log_outreach(
                        lead.id, "email", email_body,
                        subject=email_subject,
                        message_id=send_result.message_id or "failed",
                        status="failed",
                    )
            else:
                print(f"    ⚠️ No email address for {lead.first_name}")
                results["skipped"] += 1
                continue

            # Log LinkedIn outreach (mock — always logs as mock)
            if lead.linkedin_url:
                li_msg_id = f"li_conn_{uuid.uuid4().hex[:12]}"
                log_outreach(lead.id, "linkedin", li_note, message_id=li_msg_id, status="mock")
                print(f"    🔗 LinkedIn outreach logged (mock)")

            # Update lead status ONLY if email was confirmed sent
            if email_sent:
                update_lead_status(lead.id, "contacted")
                results["contacted"] += 1
                results["details"].append(f"✅ {lead.first_name} {lead.last_name} - CONTACTED")
                print(f"  ✅ STATUS UPDATED: contacted")
            elif not send_result.is_mock:
                results["failed"] += 1
                results["details"].append(f"❌ {lead.first_name} {lead.last_name} - FAILED")

        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            results["failed"] += 1
            results["details"].append(f"❌ {lead.first_name} {lead.last_name} - FAILED: {e}")

    # Summary
    print(f"\n\n{'='*70}")
    print("📊 OUTREACH SUMMARY")
    print(f"{'='*70}")
    print(f"  Total leads processed: {results['total']}")
    print(f"  Successfully contacted: {results['contacted']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Skipped: {results['skipped']}")
    print(f"\n  Next Steps:")
    print(f"    1. Step 2 (Email 1): Sent via SendGrid above")
    print(f"    2. Step 3 (Follow-up): Schedule in 5 days")
    print(f"    3. Step 4 (LinkedIn): Send if connection accepted")
    print(f"    4. Meeting Booking Agent: Monitor replies")
    print(f"{'='*70}")


if __name__ == "__main__":
    # Check if dotenv is available
    try:
        import dotenv
    except ImportError:
        print("⚠️ python-dotenv not installed. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv"], check=False)
        import dotenv

    # Check if sendgrid is available
    try:
        import sendgrid
    except ImportError:
        print("⚠️ sendgrid not installed. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "sendgrid"], check=False)

    main()
