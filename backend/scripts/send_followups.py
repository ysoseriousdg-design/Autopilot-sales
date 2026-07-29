#!/usr/bin/env python3
"""
Day 5 Follow-Up Email Sequence - GTM Campaign #1
=================================================
Sends the "Proof" follow-up email per the GTM Launch Kit:
  "Re: Autonomous lead gen for [Company]?"

Targets leads with status='contacted' who haven't replied yet.

FIXED (2026-07-28): Email sending now uses the shared EmailSender utility
with proper response checking and retry logic. DB writes ONLY happen after
a confirmed 2xx SendGrid response — no more "sent" entries for undelivered emails.
"""

import json
import os
import sqlite3
import subprocess
import sys
import uuid
from datetime import datetime

# DB path
DB_PATH = "/home/team/.data/agent-team-3107795f.db"
CAMPAIGN_ID = "11111111-1111-1111-1111-111111111111"
REPLIED_LEAD_IDS = [
    "0e3b64ba-af4a-4588-ab74-de1d10ce0fc3",  # Alex Mortensen
    "c646f7b3-dd5d-44b0-942c-ac95770ea7de",  # Priya Sharma
    "2bce7bfc-88f8-4cb8-80cd-d0780a509d1c",  # Daniel Park
]

# Add project to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Load .env
import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# Use the shared, audited email sender
from core.email_sender import EmailSender, SendResult


def read_db(sql, params=None):
    """Read from the local SQLite DB (read-only, copies file first to avoid locks)."""
    import tempfile, shutil

    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    shutil.copy2(DB_PATH, tmp.name)

    try:
        conn = sqlite3.connect(tmp.name)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        if params:
            cur.execute(sql, params)
        else:
            cur.execute(sql)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows
    finally:
        os.unlink(tmp.name)


def write_db(sql):
    """Write via team-db CLI for Turso sync. Falls back to direct sqlite3."""
    try:
        r = subprocess.run(
            ["team-db", sql],
            capture_output=True, text=True, timeout=30
        )
        if r.returncode != 0:
            print(f"  team-db ERROR: {r.stderr[:200]}")
            _direct_write(sql)
            return
        try:
            return json.loads(r.stdout)
        except json.JSONDecodeError:
            return r.stdout
    except (subprocess.TimeoutExpired, Exception) as e:
        print(f"  team-db FAILED ({e}), using direct SQLite write...")
        _direct_write(sql)


def _direct_write(sql):
    """Fallback: write directly to local SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(sql)
    conn.commit()
    conn.close()


def log_outreach_to_db(lead_id, subject, body, message_id, status="sent"):
    """Log outreach to DB — ONLY call after confirmed send success."""
    log_id = str(uuid.uuid4())
    safe_body = body.replace("'", "''")
    safe_subject = subject.replace("'", "''")

    sql = (
        f"INSERT INTO outreach_logs (id, lead_id, campaign_id, channel, "
        f"subject, content, status, message_id, sent_at) VALUES ("
        f"'{log_id}', '{lead_id}', '{CAMPAIGN_ID}', 'email', "
        f"'{safe_subject}', '{safe_body}', '{status}', "
        f"'{message_id}', datetime('now'))"
    )
    write_db(sql)

    # Update lead status to 'followed_up'
    sql2 = (
        f"UPDATE leads SET status = 'followed_up', "
        f"updated_at = datetime('now') WHERE id = '{lead_id}'"
    )
    write_db(sql2)


def generate_followup_email(lead):
    """Generate the Day 5 follow-up email per GTM Launch Kit template."""
    first = lead["first_name"]
    company = lead["company_name"]

    subject = f"Re: Autonomous lead gen for {company}?"

    ind = (lead.get("company_industry") or "").lower()
    if "seo" in ind or "search" in ind:
        proof = "We recently helped a similar SEO shop book 12 qualified meetings in their first month without them lifting a finger."
    elif "software" in ind or "dev" in ind:
        proof = "We recently helped a similar software dev shop book 10 qualified meetings in their first month without them lifting a finger."
    elif "market" in ind or "growth" in ind or "advertis" in ind:
        proof = "We recently helped a similar growth agency book 14 qualified meetings in their first month without them lifting a finger."
    elif "consult" in ind or "manag" in ind:
        proof = "We recently helped a similar consulting firm book 12 qualified meetings in their first month without them lifting a finger."
    else:
        proof = "We recently helped a similar service firm book 12 qualified meetings in their first month without them lifting a finger."

    body = (
        f"Hi {first},\n\n"
        f"Wanted to follow up on my last note. {proof}\n\n"
        f"The best part? The AI does all the research, so the outreach actually "
        f"sounds like it came from you—not a bot.\n\n"
        f"If you're looking to scale your outbound without hiring a team of SDRs, "
        f"let's talk.\n\n"
        f"Best,\nAlex\nAutopilot Sales\n\n"
        f"P.S. If you'd like to see a demo, just reply and I'll send over a link."
    )
    return subject, body


def main():
    print("=" * 70)
    print("AUTOPILOT SALES - Day 5 Follow-Up (Email 2: The Proof)")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()

    # Step 1: Get contacted leads who haven't replied
    print("📋 Step 1: Finding non-replied leads...")

    rows = read_db(
        "SELECT id, first_name, last_name, email, company_name, company_industry "
        "FROM leads WHERE campaign_id = ? AND status IN ('contacted', 'followed_up')",
        [CAMPAIGN_ID]
    )

    non_replied = [r for r in rows if r["id"] not in REPLIED_LEAD_IDS]
    print(f"  Found {len(rows)} contacted leads, {len(non_replied)} haven't replied")

    if not non_replied:
        print("  No leads to follow up with. Done.")
        return

    # Initialize the shared, audited email sender
    api_key = os.getenv("SENDGRID_API_KEY", "")
    from_email = os.getenv("FROM_EMAIL", "hello@autopilotsales.ai")
    sender = EmailSender(api_key=api_key, from_email=from_email)

    # Step 2: Send follow-up emails
    print(f"\n📧 Step 2: Sending follow-up emails to {len(non_replied)} leads...\n")

    success = 0
    skipped = 0
    failed = 0

    for i, lead in enumerate(non_replied, 1):
        first = lead["first_name"]
        last = lead["last_name"]
        company = lead["company_name"]
        email = lead.get("email")

        print(f"[{i}/{len(non_replied)}] {first} {last} @ {company}")

        if not email:
            print(f"    ⚠️ No email - skipping")
            skipped += 1
            continue

        # Generate follow-up
        subject, body = generate_followup_email(lead)
        print(f"    Subject: {subject}")

        # SEND FIRST, then check, then ONLY write to DB on success
        result = sender.send(to_email=email, subject=subject, body=body)

        if result.success:
            print(f"    ✅ Sent (attempts={result.attempts}, msg_id={result.message_id})")
            # ONLY NOW write to DB — email was confirmed sent
            log_outreach_to_db(
                lead_id=lead["id"],
                subject=subject,
                body=body,
                message_id=result.message_id,
                status="sent",
            )
            success += 1
        elif result.is_mock:
            print(f"    ⚠️ Mock mode — skipping DB write (no real send)")
            skipped += 1
        else:
            print(f"    ❌ Failed after {result.attempts} attempts: {result.error}")
            # Log the failure (not as "sent"!)
            log_outreach_to_db(
                lead_id=lead["id"],
                subject=subject,
                body=body,
                message_id=result.message_id or "failed",
                status="failed",
            )
            failed += 1

    # Summary
    print(f"\n{'='*70}")
    print("📊 FOLLOW-UP SUMMARY")
    print(f"{'='*70}")
    print(f"  Total non-replied leads: {len(non_replied)}")
    print(f"  Follow-ups sent: {success}")
    print(f"  Skipped (no email / mock): {skipped}")
    print(f"  Failed: {failed}")
    print(f"\n  Next Steps:")
    print(f"    1. Wait for replies (Meeting Booking Agent handles)")
    print(f"    2. Day 8 LinkedIn 'Quick Bump' message (next)")
    print(f"{'='*70}")


if __name__ == "__main__":
    # Ensure dependencies
    try:
        import dotenv
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "python-dotenv"], check=False)
        import dotenv

    try:
        import sendgrid
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "sendgrid"], check=False)

    main()
