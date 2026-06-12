"""
Lead Discovery Agent - Apollo API Client

Integrates with Apollo.io API for B2B lead searching and enrichment.

Primary endpoint: POST https://api.apollo.io/v1/mixed_people/search
"""

import logging
from typing import Optional, List
import httpx

from .models import LeadData, CompanyInfo, ApolloSearchParams, LeadSearchResult

logger = logging.getLogger(__name__)


class ApolloClient:
    """
    Client for the Apollo.io People Search API.
    
    Handles authentication, request formatting, and response parsing.
    """

    BASE_URL = "https://api.apollo.io/v1"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            timeout=30.0,
            headers={
                "Content-Type": "application/json",
                "Cache-Control": "no-cache",
            },
        )

    async def search_people(self, params: ApolloSearchParams) -> LeadSearchResult:
        """
        Search for people matching the given parameters.
        
        Args:
            params: ApolloSearchParams with search criteria
            
        Returns:
            LeadSearchResult with matching leads
        """
        if not self.api_key:
            logger.warning("Apollo API key not configured. Returning mock data.")
            return self._get_mock_results(params)

        try:
            response = await self.client.post(
                "/mixed_people/search",
                json={
                    "api_key": self.api_key,
                    "person_titles": params.person_titles,
                    "organization_locations": params.organization_locations,
                    "organization_num_employees_min": params.organization_num_employees_min,
                    "organization_num_employees_max": params.organization_num_employees_max,
                    "q_organization_keyword_tags": params.q_organization_keyword_tags,
                    "page": params.page,
                    "per_page": params.per_page,
                },
            )
            response.raise_for_status()
            data = response.json()
            return self._parse_search_response(data)

        except httpx.HTTPStatusError as e:
            logger.error(f"Apollo API error: {e.response.status_code} - {e.response.text}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Apollo request failed: {e}")
            raise

    def _parse_search_response(self, data: dict) -> LeadSearchResult:
        """Parse Apollo API response into LeadSearchResult."""
        leads = []
        for person in data.get("people", []):
            organization = person.get("organization", {})
            lead = LeadData(
                external_id=person.get("id"),
                first_name=person.get("first_name", ""),
                last_name=person.get("last_name", ""),
                email=person.get("email"),
                linkedin_url=person.get("linkedin_url"),
                company=CompanyInfo(
                    name=organization.get("name", ""),
                    website=organization.get("website_url"),
                    industry=organization.get("industry"),
                    size_range=self._format_size_range(organization.get("employee_count")),
                    description=organization.get("short_description"),
                    linkedin_url=organization.get("linkedin_url"),
                ),
                job_title=person.get("title", ""),
                source="apollo",
                status="discovered",
            )
            leads.append(lead)

        pagination = data.get("pagination", {})
        return LeadSearchResult(
            total_results=pagination.get("total_entries", len(leads)),
            leads=leads,
            page=pagination.get("page", 1),
            has_more=len(leads) >= (params.per_page if hasattr(self, 'params') else 25),
        )

    def _format_size_range(self, count: Optional[int]) -> Optional[str]:
        """Format employee count into a size range string."""
        if count is None:
            return None
        if count < 10:
            return "1-10"
        if count < 50:
            return "10-50"
        if count < 200:
            return "50-200"
        if count < 500:
            return "200-500"
        if count < 1000:
            return "500-1000"
        return "1000+"

    def _get_mock_results(self, params: ApolloSearchParams) -> LeadSearchResult:
        """
        Generate mock search results for development/testing.
        
        This allows the agent logic to be tested without API keys.
        """
        mock_leads = [
            LeadData(
                first_name="Sarah",
                last_name="Chen",
                email="sarah@growthlabs.io",
                linkedin_url="https://linkedin.com/in/sarahchen",
                company=CompanyInfo(
                    name="GrowthLabs.io",
                    website="https://growthlabs.io",
                    industry="Marketing & Advertising",
                    size_range="50-200",
                    description="GrowthLabs is a performance marketing agency specializing in SEO and paid acquisition for B2B SaaS companies.",
                ),
                job_title="Head of Growth",
                source="apollo",
            ),
            LeadData(
                first_name="Marcus",
                last_name="Williams",
                email="marcus@seofirm.co",
                linkedin_url="https://linkedin.com/in/marcuswilliams",
                company=CompanyInfo(
                    name="SEO Firm Co",
                    website="https://seofirm.co",
                    industry="Search Engine Optimization",
                    size_range="10-50",
                    description="Premium SEO consulting firm helping enterprise clients achieve top rankings in competitive niches.",
                ),
                job_title="CEO",
                source="apollo",
            ),
            LeadData(
                first_name="Elena",
                last_name="Rodriguez",
                email="elena@devshop.com",
                linkedin_url="https://linkedin.com/in/elenarodriguez",
                company=CompanyInfo(
                    name="DevShop Studios",
                    website="https://devshop.com",
                    industry="Software Development",
                    size_range="200-500",
                    description="Custom software development shop building web and mobile applications for startups and enterprises.",
                ),
                job_title="VP of Sales",
                source="apollo",
            ),
            LeadData(
                first_name="James",
                last_name="Thompson",
                email="james@consultancy.pro",
                linkedin_url="https://linkedin.com/in/jamesthompson",
                company=CompanyInfo(
                    name="Thompson Consulting",
                    website="https://consultancy.pro",
                    industry="Management Consulting",
                    size_range="10-50",
                    description="Boutique management consulting firm focused on digital transformation and growth strategy.",
                ),
                job_title="Founder & Managing Director",
                source="apollo",
            ),
        ]

        # Filter mock data based on search params for realistic behavior
        if params.person_titles:
            mock_leads = [
                l for l in mock_leads
                if any(t.lower() in l.job_title.lower() for t in params.person_titles)
            ]

        return LeadSearchResult(
            total_results=len(mock_leads),
            leads=mock_leads,
            page=params.page,
            has_more=False,
        )

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
