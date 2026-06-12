"""
Lead Discovery Agent - Main Orchestrator

Autonomous agent for discovering, enriching, and qualifying sales leads.
Implements the full workflow defined in the architecture specification:

Phase A: Search & Batching - Apollo API search + directory scraping
Phase B: Enrichment - Website scraping, data completion
Phase C: LLM-Based Qualification - Gemini ICP analysis
"""

import logging
from typing import List, Optional, Dict
from datetime import datetime

from .models import (
    LeadData,
    ICPCriteria,
    ApolloSearchParams,
    LeadSearchResult,
    QualificationResult,
)
from .apollo_client import ApolloClient
from .scraper import LeadScraper
from .qualifier import GeminiQualifier

logger = logging.getLogger(__name__)


class LeadDiscoveryAgent:
    """
    Autonomous agent for lead discovery and qualification.
    
    Orchestrates the complete pipeline:
    1. Searches for prospects using Apollo API and niche directories
    2. Enriches lead data from company websites
    3. Qualifies leads against ICP using Gemini LLM
    """

    def __init__(
        self,
        apollo_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        gemini_model: str = "gemini-2.0-flash",
    ):
        self.apollo = ApolloClient(api_key=apollo_api_key)
        self.scraper = LeadScraper()
        self.qualifier = GeminiQualifier(api_key=gemini_api_key, model=gemini_model)
        self.name = "Lead Discovery Agent"

    async def run_pipeline(
        self,
        icp: ICPCriteria,
        max_leads: int = 25,
        use_mock: bool = True,
    ) -> List[LeadData]:
        """
        Run the full lead discovery pipeline for a campaign.
        
        Steps:
        1. Search for leads via Apollo API (or mock)
        2. Enrich leads with website data
        3. Qualify each lead against ICP
        4. Return processed leads with scores
        
        Args:
            icp: The Ideal Customer Profile criteria
            max_leads: Maximum number of leads to process
            use_mock: If True, use mock data instead of real API calls
            
        Returns:
            List of fully processed and qualified LeadData objects
        """
        logger.info(f"Starting lead discovery pipeline for ICP: {icp.dict()}")
        
        # Phase A: Search & Batching
        raw_leads = await self._search_phase(icp, max_leads, use_mock)
        logger.info(f"Phase A complete: Found {len(raw_leads)} raw leads")
        
        # Phase B: Enrichment
        enriched_leads = await self._enrichment_phase(raw_leads)
        logger.info(f"Phase B complete: Enriched {len(enriched_leads)} leads")
        
        # Phase C: LLM Qualification
        qualified_leads = await self._qualification_phase(enriched_leads, icp)
        logger.info(f"Phase C complete: Qualified {len(qualified_leads)} leads")
        
        return qualified_leads

    async def _search_phase(
        self,
        icp: ICPCriteria,
        max_leads: int,
        use_mock: bool,
    ) -> List[LeadData]:
        """
        Phase A: Search for leads matching ICP criteria.
        
        Uses Apollo API for structured search and directory scraping
        for niche discovery.
        """
        all_leads = []

        # 1. Search via Apollo API
        search_params = ApolloSearchParams(
            person_titles=icp.job_titles,
            organization_locations=icp.locations,
            organization_num_employees_min=icp.company_size_min,
            organization_num_employees_max=icp.company_size_max,
            q_organization_keyword_tags=icp.keywords,
            per_page=min(max_leads, 100),
        )

        if use_mock:
            logger.info("Using mock Apollo search data")
            result = self.apollo._get_mock_results(search_params)
        else:
            result = await self.apollo.search_people(search_params)

        all_leads.extend(result.leads)

        # 2. Search niche directories if keywords provided
        for keyword in icp.keywords:
            if len(all_leads) >= max_leads:
                break
            directory_urls = await self.scraper.search_directory(keyword)
            logger.info(f"Found {len(directory_urls)} URLs from directory search for '{keyword}'")

        # Limit to max_leads
        return all_leads[:max_leads]

    async def _enrichment_phase(self, leads: List[LeadData]) -> List[LeadData]:
        """
        Phase B: Enrich lead data with company research.
        
        For each lead:
        - Scrape company website for description and offerings
        - Add enrichment data to the lead record
        """
        for lead in leads:
            try:
                enrichment = await self.scraper.enrich_from_website(lead)
                if enrichment:
                    # Store enrichment in company description
                    if not lead.company.description:
                        lead.company.description = enrichment.get("about_snippet", "")
                    
                    # Store additional data for downstream use
                    lead.company.industry = lead.company.industry or "Technology"
                    
                    logger.debug(
                        f"Enriched lead {lead.first_name} {lead.last_name} "
                        f"from {lead.company.name}"
                    )
            except Exception as e:
                logger.warning(f"Enrichment failed for {lead.company.name}: {e}")
                continue

        return leads

    async def _qualification_phase(
        self,
        leads: List[LeadData],
        icp: ICPCriteria,
    ) -> List[LeadData]:
        """
        Phase C: Qualify leads against ICP using Gemini LLM.
        
        Updates each lead with:
        - icp_match_score (0-100)
        - icp_reasoning (text explanation)
        - status ('qualified' or 'rejected')
        """
        for lead in leads:
            try:
                result = await self.qualifier.qualify(lead, icp)
                
                lead.icp_match_score = result.match_score
                lead.icp_reasoning = result.reasoning
                lead.status = "qualified" if result.is_qualified else "rejected"
                
                logger.info(
                    f"Qualified {lead.first_name} {lead.last_name} "
                    f"({lead.company.name}): score={result.match_score}, "
                    f"status={lead.status}"
                )
            except Exception as e:
                logger.error(f"Qualification failed for {lead.email}: {e}")
                lead.status = "discovered"  # Leave as discovered on error

        return leads

    async def search_people(
        self,
        icp: ICPCriteria,
        page: int = 1,
        per_page: int = 25,
    ) -> LeadSearchResult:
        """
        Direct search method for API access.
        
        Searches Apollo for people matching the ICP criteria.
        Useful for the dashboard's lead search feature.
        """
        params = ApolloSearchParams(
            person_titles=icp.job_titles,
            organization_locations=icp.locations,
            organization_num_employees_min=icp.company_size_min,
            organization_num_employees_max=icp.company_size_max,
            q_organization_keyword_tags=icp.keywords,
            page=page,
            per_page=per_page,
        )
        return await self.apollo.search_people(params)

    async def qualify_single(self, lead: LeadData, icp: ICPCriteria) -> QualificationResult:
        """
        Qualify a single lead against ICP criteria.
        
        Args:
            lead: The lead to qualify
            icp: ICP criteria to evaluate against
            
        Returns:
            QualificationResult with match score and reasoning
        """
        return await self.qualifier.qualify(lead, icp)

    async def enrich_single(self, lead: LeadData) -> Dict[str, str]:
        """
        Enrich a single lead with website data.
        
        Args:
            lead: The lead to enrich
            
        Returns:
            Dict of enriched data points
        """
        return await self.scraper.enrich_from_website(lead)

    async def close(self):
        """Clean up resources."""
        await self.apollo.close()