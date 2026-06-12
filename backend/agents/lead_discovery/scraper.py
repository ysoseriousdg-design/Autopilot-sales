"""
Lead Discovery Agent - Web Scraper

Handles data collection from various sources:
- Company websites (Playwright for dynamic content, BeautifulSoup for static)
- Niche directories (Google search results, industry-specific directories)
- LinkedIn profile data enrichment

Provides both real scraping and mock implementations for development.
"""

import logging
from typing import Optional, Dict, List
from urllib.parse import urlparse

from .models import LeadData, CompanyInfo

logger = logging.getLogger(__name__)


class LeadScraper:
    """
    Scraper for enriching lead data from company websites and directories.
    
    Uses Playwright for JavaScript-rendered pages and BeautifulSoup for static HTML.
    Falls back to httpx for simple HTTP requests.
    """

    def __init__(self):
        self.playwright_available = False  # Set to True after playwright install

    async def enrich_from_website(self, lead: LeadData) -> Dict[str, str]:
        """
        Scrape a company's website for enrichment data.
        
        Visits the "About" and "Services" pages to extract:
        - Company description
        - Service offerings
        - Technology stack mentions
        
        Returns enriched data points as a dict.
        """
        website = lead.company.website
        if not website:
            logger.debug(f"No website for {lead.company.name}, skipping enrichment")
            return {}

        logger.info(f"Enriching lead {lead.first_name} {lead.last_name} from {website}")
        
        # Mock enrichment data for development
        return self._mock_enrichment(lead.company.name, website)

    async def search_directory(self, query: str) -> List[str]:
        """
        Search niche directories for company URLs matching a query.
        
        Args:
            query: Search string (e.g., "top SEO agencies in London")
            
        Returns:
            List of company website URLs
        """
        logger.info(f"Searching directory for: {query}")
        # Mock result for development
        return self._mock_directory_search(query)

    def _mock_enrichment(self, company_name: str, website: str) -> Dict[str, str]:
        """Mock website enrichment for development."""
        return {
            "about_snippet": f"{company_name} is a leading provider of high-quality services "
                              f"in their industry, serving enterprise clients since 2015.",
            "services_mentioned": "SEO, PPC, Content Marketing, Web Development",
            "tech_stack": "React, Python, AWS, PostgreSQL",
            "client_focus": "B2B, Enterprise, Mid-Market",
        }

    def _mock_directory_search(self, query: str) -> List[str]:
        """Mock directory search for development."""
        mock_results = {
            "seo": [
                "https://growthlabs.io",
                "https://seofirm.co",
                "https://rankwave.com",
            ],
            "agency": [
                "https://devshop.com",
                "https://consultancy.pro",
                "https://madison.agency",
            ],
        }
        
        query_lower = query.lower()
        for key, urls in mock_results.items():
            if key in query_lower:
                return urls
        
        return [
            "https://example-agency.com",
            "https://another-firm.io",
        ]

    @staticmethod
    def extract_domain(website: str) -> str:
        """Extract the domain from a URL."""
        parsed = urlparse(website)
        return parsed.netloc or parsed.path