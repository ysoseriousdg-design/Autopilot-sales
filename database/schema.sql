-- Autopilot Sales Production Database Schema (PostgreSQL/Supabase)
-- =================================================================
-- Version: 1.1.0
-- Changes from v1.0:
--   - Added icp_match_score and icp_reasoning to leads table (Lead Discovery Agent)
-- =================================================================

-- 1. Organizations (Clients)
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    website TEXT,
    industry TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    stripe_customer_id TEXT,
    subscription_tier TEXT DEFAULT 'automated' -- 'automated', 'scale'
);

-- 2. Users (Staff)
CREATE TABLE profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id),
    org_id UUID REFERENCES organizations(id),
    full_name TEXT,
    email TEXT UNIQUE NOT NULL,
    role TEXT DEFAULT 'member', -- 'admin', 'member'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Campaigns
CREATE TABLE campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations(id) NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    icp_details JSONB, -- Stores target criteria (industries, titles, etc.)
    base_template TEXT, -- The core messaging framework
    status TEXT DEFAULT 'draft', -- 'draft', 'active', 'paused', 'completed'
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 4. Leads
CREATE TABLE leads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID REFERENCES campaigns(id) NOT NULL,
    first_name TEXT,
    last_name TEXT,
    email TEXT,
    linkedin_url TEXT,
    company_name TEXT,
    job_title TEXT,
    website TEXT,
    source TEXT, -- 'apollo', 'linkedin', 'directory', etc.
    status TEXT DEFAULT 'discovered', -- 'discovered', 'enriched', 'researched', 'qualified', 'rejected', 'contacted', 'replied', 'booked'
    data_points JSONB, -- Enriched data (company size, recent news, etc.)
    personalized_intro TEXT,
    -- Lead Discovery Agent fields (added v1.1)
    icp_match_score INTEGER, -- Gemini qualification score (0-100)
    icp_reasoning TEXT, -- LLM reasoning for the match score
    external_id TEXT, -- External ID from Apollo, etc.
    company_industry TEXT, -- Denormalized for fast querying
    company_size_range TEXT, -- e.g., '50-200'
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. Outreach Logs (Messages sent)
CREATE TABLE outreach_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) NOT NULL,
    campaign_id UUID REFERENCES campaigns(id) NOT NULL,
    channel TEXT NOT NULL, -- 'email', 'linkedin'
    subject TEXT, -- Email subject line (NULL for LinkedIn messages)
    content TEXT NOT NULL,
    status TEXT DEFAULT 'sent', -- 'sent', 'failed', 'bounced', 'opened', 'clicked', 'replied', 'skipped'
    error_message TEXT, -- Error details if delivery failed
    sent_at TIMESTAMPTZ DEFAULT NOW(),
    message_id TEXT -- External ID from SendGrid/Instantly
);

-- 6. Interactions (Replies received)
CREATE TABLE interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) NOT NULL,
    content TEXT NOT NULL,
    sentiment TEXT, -- 'positive', 'neutral', 'negative', 'question'
    received_at TIMESTAMPTZ DEFAULT NOW(),
    replied_to_log_id UUID REFERENCES outreach_logs(id)
);

-- 7. Meetings
CREATE TABLE meetings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lead_id UUID REFERENCES leads(id) NOT NULL,
    org_id UUID REFERENCES organizations(id) NOT NULL,
    scheduled_at TIMESTAMPTZ NOT NULL,
    meeting_link TEXT,
    status TEXT DEFAULT 'scheduled', -- 'scheduled', 'completed', 'cancelled', 'no-show'
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 8. Usage & Billing
CREATE TABLE usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations(id) NOT NULL,
    action_type TEXT NOT NULL, -- 'lead_discovery', 'outreach_sent'
    credits_used INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_leads_campaign_id ON leads(campaign_id);
CREATE INDEX idx_leads_status ON leads(status);
CREATE INDEX idx_leads_icp_score ON leads(icp_match_score); -- For filtering by qualification score
CREATE INDEX idx_leads_company_industry ON leads(company_industry); -- For industry-based queries
CREATE INDEX idx_outreach_logs_lead_id ON outreach_logs(lead_id);
CREATE INDEX idx_interactions_lead_id ON interactions(lead_id);
CREATE INDEX idx_campaigns_org_id ON campaigns(org_id);
