"""Response models for the /service route (eligibility cards)."""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from schemas.profile import UserProfile


class Criterion(BaseModel):
    label: str
    status: Literal["met", "unmet", "check"]


class SchemeCard(BaseModel):
    id: str
    source_id: str = Field(description="Used by /chat to retrieve this scheme's context")
    name: str
    short_name: str
    level: Literal["Central", "State"]
    state: str
    category: Optional[str] = None
    eligibility: int = Field(ge=0, le=100)
    verdict: str
    benefit: Optional[str] = None
    summary: Optional[str] = None
    criteria: list[Criterion] = []
    how_to_apply: list[str] = []
    documents: list[str] = []
    official_url: Optional[str] = None
    source: Literal["curated", "web"] = "curated"


class ServiceResponse(BaseModel):
    profile: UserProfile
    schemes: list[SchemeCard]
    ai_used: bool
    generated_at: datetime
