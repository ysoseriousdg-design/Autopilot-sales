"""
Lead Discovery Agent - Pydantic Data Models

Defines the data structures for leads, ICP criteria, and qualification results.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class CompanyInfo(BaseModel):
    """Company information for a lead."""
    name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    size_range: Optional[str] = None
    description: Optional[str] = None
    linkedin_url: Optional[str] = None


class LeadData(BaseModel):
    """
    Internal lead data structure as defined in the spec.
    
    Represents a prospect with enriched data and qualification results.
    """
    external_id: Optional[str] = None
    first_name: str
    last_name: str
    email: Optional[str] = None
    linkedin_url: Optional[str] = None
    company: CompanyInfo
    job_title: str
    source: str = Field(description="Source of lead: 'apollo', 'linkedin', 'directory', etc.")
    icp_match_score: Optional[int] = Field(None, ge=0, le=100)
    icp_reasoning: Optional[str] = None
    status: str = "discovered"
    
    class Config:
        from_attributes = True


class ICPCriteria(BaseModel):
    """
    Ideal Customer Profile criteria used for searching and qualifying leads.
    
    Stored as JSONB in the campaigns table.
    """
    industries: List[str] = Field(default_factory=list, description="Target industries")
    company_size_min: Optional[int] = Field(None, description="Minimum employee count")
    company_size_max: Optional[int] = Field(None, description="Maximum employee count")
    locations: List[str] = Field(default_factory=list, description="Target locations/countries")
    job_titles: List[str] = Field(default_factory=list, description="Target job titles")
    description: Optional[str] = Field(None, description="Free-text ICP description for LLM")
    keywords: List[str] = Field(default_factory=list, description="Additional keywords")


class ApolloSearchParams(BaseModel):
    """Parameters for Apollo.io API search."""
    person_titles: List[str] = Field(default_factory=list)
    organization_locations: List[str] = Field(default_factory=list)
    organization_num_employees_min: Optional[int] = None
    organization_num_employees_max: Optional[int] = None
    q_organization_keyword_tags: List[str] = Field(default_factory=list)
    page: int = 1
    per_page: int = 25


class LeadSearchResult(BaseModel):
    """Result of a lead search operation."""
    total_results: int = 0
    leads: List[LeadData] = Field(default_factory=list)
    page: int = 1
    has_more: bool = False


class QualificationResult(BaseModel):
    """Result of LLM-based lead qualification."""
    match_score: int = Field(..., ge=0, le=100)
    reasoning: str
    is_qualified: bool = Field(default=False)
    suggested_action: str = Field(default="", description="Suggested next action for this lead")
