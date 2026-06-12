# Autopilot Sales

**Set-it-and-forget-it lead generation.** AI agents that handle your entire sales funnel — from finding prospects to booking meetings — zero manual effort required.

## Architecture

```
autopilot-sales/
├── backend/                    # Python backend
│   ├── agents/                 # Autonomous AI agents
│   │   ├── lead_discovery/     # Finds & qualifies prospects
│   │   ├── outreach/           # Crafts & sends personalized messages
│   │   └── meeting_booking/    # Handles replies & books meetings
│   ├── api/                    # FastAPI REST API
│   ├── config/                 # Settings & configuration
│   ├── core/                   # Database & shared services
│   ├── .env.example            # Environment variables template
│   ├── requirements.txt        # Python dependencies
│   └── run.py                  # Application entry point
├── frontend/                   # React dashboard (Vite + Tailwind)
│   ├── src/
│   │   ├── components/         # Reusable UI components
│   │   ├── pages/              # Page-level components
│   │   ├── hooks/              # Custom React hooks
│   │   └── lib/                # Utilities & API client
│   └── ...
├── database/                   # Schema & migrations
│   └── schema.sql              # Production database schema
├── setup.cfg                   # Project metadata
└── README.md                   # This file
```

## Core Components

### 1. Lead Discovery Agent
Identifies high-quality prospects based on client-defined ICP criteria. Scrapes platforms (LinkedIn, Apollo, directories) and uses LLMs to verify matches.

### 2. Personalized Outreach Agent
Crafts and sends highly personalized messages. Researches each lead's website, recent posts, and company news to generate custom value propositions.

### 3. Meeting Booking Agent
Monitors inboxes for replies, categorizes sentiment using LLMs, answers questions from a knowledge base, and books meetings via calendar integration.

### 4. Customer Dashboard
React-based dashboard for campaign setup, real-time analytics, lead management, and billing.

## Tech Stack

| Layer       | Technology                          |
|-------------|-------------------------------------|
| Backend     | Python, FastAPI, SQLAlchemy         |
| Frontend    | React 19, Vite, Tailwind CSS v4     |
| Database    | PostgreSQL / Supabase               |
| AI/LLM      | OpenAI GPT-4o, Google Gemini        |
| Email       | SendGrid                            |
| Calendar    | Cal.com API                         |
| Payments    | Stripe                              |
| Scraping    | Playwright, BeautifulSoup           |

## Getting Started

### Prerequisites
- Python 3.12+
- Node.js 20+
- PostgreSQL / Supabase account
- OpenAI API key
- SendGrid API key (for email)

### Backend Setup

```bash
cd backend
cp .env.example .env
# Edit .env with your API keys and database URL

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python run.py
# API available at http://localhost:8000
# Docs at http://localhost:8000/docs
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
# Dashboard available at http://localhost:5173
```

### Database Setup

```bash
# Connect to your Supabase project and run:
psql -h <host> -U <user> -d postgres -f database/schema.sql
```

## API Endpoints

| Method | Path                  | Description            |
|--------|-----------------------|------------------------|
| GET    | `/api/health`         | Health check           |
| GET    | `/api/version`        | API version            |

## Revenue Model

| Tier       | Price   | Credits/Month |
|------------|---------|---------------|
| Automated  | $99/mo  | 500           |
| Scale      | $249/mo | 2,500         |
| Performance| Optional 5% commission on closed deals |

## License

Proprietary — All Rights Reserved
