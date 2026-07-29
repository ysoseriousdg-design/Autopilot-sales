import asyncio
import logging
import sys
import os
import subprocess
import json

# Add root and parent to sys.path to handle 'backend.' imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from agents.outreach import OutreachAgent
from agents.lead_discovery.models import LeadData, CompanyInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_sql(sql: str):
    try:
        # Use team-db CLI to interact with the shared database
        result = subprocess.check_output(["team-db", sql], stderr=subprocess.STDOUT)
        return json.loads(result.decode("utf-8"))
    except subprocess.CalledProcessError as e:
        logger.error(f"Error executing SQL: {e.output.decode('utf-8')}")
        return None
    except json.JSONDecodeError:
        # If it's not JSON, might be a raw string or empty
        return result.decode("utf-8")

async def execute_campaign():
    """
    Executes the first-touch outreach for all qualified leads in Campaign #1.
    """
    # 1. Initialize OutreachAgent
    # Pulls configuration (SendGrid, OpenAI) from .env
    agent = OutreachAgent()
    
    # Target campaign ID for GTM Campaign #1
    campaign_id = "11111111-1111-1111-1111-111111111111"
    
    # 2. Get qualified leads for this campaign
    logger.info(f"Fetching qualified leads for campaign {campaign_id}...")
    leads_raw = run_sql(f"SELECT * FROM leads WHERE status = 'qualified' AND campaign_id = '{campaign_id}'")
    
    if not leads_raw:
        logger.info("No qualified leads found with status='qualified'.")
        return

    if not isinstance(leads_raw, list):
        logger.error(f"Unexpected result from team-db: {leads_raw}")
        return

    logger.info(f"Found {len(leads_raw)} qualified leads. Starting outreach pipeline...")

    # Define the company offer for this campaign
    company_offer = "autonomous AI agents that handle the entire sales funnel—from finding prospects to booking meetings—requiring zero manual effort."

    success_count = 0
    failure_count = 0
    mock_count = 0

    for lead_dict in leads_raw:
        # Construct LeadData object from DB row
        try:
            lead = LeadData(
                id=lead_dict['id'],
                first_name=lead_dict['first_name'],
                last_name=lead_dict['last_name'],
                email=lead_dict['email'],
                linkedin_url=lead_dict.get('linkedin_url'),
                company=CompanyInfo(
                    name=lead_dict['company_name'],
                    website=lead_dict.get('website'),
                    industry=lead_dict.get('company_industry'),
                    size_range=lead_dict.get('company_size_range')
                ),
                job_title=lead_dict['job_title'],
                source=lead_dict['source'],
                icp_match_score=lead_dict.get('icp_match_score'),
                status=lead_dict['status']
            )
            
            logger.info(f">>> Processing {lead.first_name} {lead.last_name} at {lead.company.name} ({lead.email})")
            
            # Run the outreach pipeline (FIXED: sender.py now uses EmailSender
            # with proper response checking — only DB-writes on 2xx):
            # 1. Research the lead/company
            # 2. Generate a personalized email
            # 3. Send the email via SendGrid (with retry)
            # 4. Log the send in outreach_logs ONLY on confirmed 2xx
            # 5. Update lead status to 'contacted' ONLY on confirmed 2xx
            result = await agent.run_outreach_pipeline(
                lead=lead,
                campaign_id=campaign_id,
                company_offer=company_offer,
                send_now=True
            )
            
            status = result.get("status", "unknown")
            if status == "sent":
                logger.info(f"Successfully sent to {lead.email}")
                success_count += 1
            elif status == "mock":
                logger.info(f"Mock mode — skipped {lead.email}")
                mock_count += 1
            else:
                logger.warning(f"Outreach for {lead.email} returned status: {status}")
                failure_count += 1
                
        except Exception as e:
            logger.error(f"Critical error processing {lead_dict.get('email', 'unknown')}: {str(e)}")
            failure_count += 1

        # Small delay to respect rate limits and allow DB sync
        await asyncio.sleep(1)

    logger.info("==========================================")
    logger.info(f"Outreach Execution Complete.")
    logger.info(f"Total Processed: {len(leads_raw)}")
    logger.info(f"Successful Sends: {success_count}")
    logger.info(f"Mock/Skipped: {mock_count}")
    logger.info(f"Failures: {failure_count}")
    logger.info("==========================================")

if __name__ == "__main__":
    asyncio.run(execute_campaign())
