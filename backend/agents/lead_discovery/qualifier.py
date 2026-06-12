"""
Lead Discovery Agent - LLM Qualifier (Gemini)

Uses Google Gemini to analyze company descriptions and websites against ICP criteria.
Provides a match score (0-100) and reasoning for each lead.
"""

import logging
from typing import Optional
import json

from .models import LeadData, ICPCriteria, QualificationResult

logger = logging.getLogger(__name__)


class GeminiQualifier:
    """
    LLM-based lead qualification using Google Gemini.
    
    Analyzes prospect data against client ICP criteria to determine fit.
    """

    # System prompt template for ICP qualification
    SYSTEM_PROMPT = """You are an expert B2B lead qualification analyst for a sales automation platform.
Your task is to evaluate whether a prospect matches a client's Ideal Customer Profile (ICP).

Analyze the prospect's profile against the ICP criteria and return a JSON response with:
- match_score: integer from 0 to 100
- reasoning: brief explanation of the match assessment (1-2 sentences)
- is_qualified: boolean (true if match_score >= 70)
- suggested_action: string suggesting next steps

Be strict but fair. Consider:
1. Industry alignment
2. Company size fit
3. Job title / decision-making authority
4. Whether the company likely needs the client's service"""

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def client(self):
        """Lazy-initialize the Gemini client."""
        if self._client is None:
            if self.api_key:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=self.api_key)
                    self._client = genai.GenerativeModel(self.model)
                except ImportError:
                    logger.warning("google-generativeai not installed. Using mock qualifier.")
                    self._client = None
                except Exception as e:
                    logger.error(f"Failed to initialize Gemini client: {e}")
                    self._client = None
        return self._client

    async def qualify(self, lead: LeadData, icp: ICPCriteria) -> QualificationResult:
        """
        Qualify a lead against the given ICP criteria using Gemini.
        
        Args:
            lead: The prospect's enriched data
            icp: The client's Ideal Customer Profile criteria
            
        Returns:
            QualificationResult with match score, reasoning, and suggested action
        """
        if self.client is None:
            return self._mock_qualify(lead, icp)

        prompt = self._build_prompt(lead, icp)

        try:
            response = self.client.generate_content(
                [self.SYSTEM_PROMPT, prompt],
                generation_config={
                    "temperature": 0.2,
                    "response_mime_type": "application/json",
                },
            )
            
            result = json.loads(response.text)
            return QualificationResult(
                match_score=result.get("match_score", 50),
                reasoning=result.get("reasoning", ""),
                is_qualified=result.get("is_qualified", False),
                suggested_action=result.get("suggested_action", ""),
            )

        except Exception as e:
            logger.error(f"Gemini qualification failed: {e}")
            # Fall back to mock on error
            return self._mock_qualify(lead, icp)

    def _build_prompt(self, lead: LeadData, icp: ICPCriteria) -> str:
        """Build the LLM prompt with prospect and ICP data."""
        prompt_parts = [
            "## Client ICP Criteria",
            f"- Target Industries: {', '.join(icp.industries) if icp.industries else 'Any'}",
            f"- Company Size: {icp.company_size_min or 'Any'} to {icp.company_size_max or 'Any'} employees",
            f"- Locations: {', '.join(icp.locations) if icp.locations else 'Any'}",
            f"- Target Job Titles: {', '.join(icp.job_titles) if icp.job_titles else 'Any'}",
            f"- ICP Description: {icp.description or 'Not specified'}",
            "",
            "## Prospect Profile",
            f"- Name: {lead.first_name} {lead.last_name}",
            f"- Job Title: {lead.job_title}",
            f"- Company: {lead.company.name}",
            f"- Industry: {lead.company.industry or 'Unknown'}",
            f"- Company Size: {lead.company.size_range or 'Unknown'}",
            f"- Location: Based on company data",
            f"- Company Description: {lead.company.description or 'Not available'}",
            f"- Website: {lead.company.website or 'Not available'}",
        ]
        return "\n".join(prompt_parts)

    def _mock_qualify(self, lead: LeadData, icp: ICPCriteria) -> QualificationResult:
        """Mock qualification logic for development without API keys."""
        score = 50
        reasons = []

        # Check industry match
        if lead.company.industry and icp.industries:
            if any(
                ind.lower() in (lead.company.industry or "").lower()
                for ind in icp.industries
            ):
                score += 25
                reasons.append("Industry matches ICP")
            else:
                score -= 15
                reasons.append(f"Industry '{lead.company.industry}' not in target list")

        # Check job title match
        if icp.job_titles:
            lead_title_lower = lead.job_title.lower()
            if any(
                t.lower() in lead_title_lower for t in icp.job_titles
            ):
                score += 20
                reasons.append("Job title indicates decision-making authority")
            else:
                score -= 10
                reasons.append("Job title may not have purchasing authority")

        # Check company size
        if lead.company.size_range and (icp.company_size_min or icp.company_size_max):
            # Simple heuristic for mock
            if "50" in lead.company.size_range:
                score += 10

        # Clamp score
        score = max(0, min(100, score))
        reasoning = "; ".join(reasons) if reasons else "Standard qualification"

        return QualificationResult(
            match_score=score,
            reasoning=reasoning,
            is_qualified=score >= 70,
            suggested_action="Send personalized outreach" if score >= 70 else "Add to nurture sequence",
        )