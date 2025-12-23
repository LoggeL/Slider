from typing import List, Optional
from pydantic import BaseModel, Field


class Service(BaseModel):
    name: str
    description: str
    key_benefits: List[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str
    client: str
    industry: str
    outcome: str
    description: str


class CompanyProfile(BaseModel):
    name: str
    tagline: str
    logo_url: Optional[str] = None
    brand_colors: dict = Field(
        default_factory=lambda: {"primary": "#000000", "secondary": "#ffffff"}
    )
    services: List[Service] = Field(default_factory=list)
    projects: List[Project] = Field(default_factory=list)
    unique_value_props: List[str] = Field(default_factory=list)
    contact: dict = Field(default_factory=dict)


class TargetProfile(BaseModel):
    company_name: str
    industry: str
    size: str
    known_challenges: List[str] = Field(default_factory=list)
    pain_points: List[str] = Field(default_factory=list)
    decision_makers: List[dict] = Field(default_factory=list)
    budget_range: Optional[str] = None
    timeline: Optional[str] = None
