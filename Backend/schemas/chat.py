"""Request model for the /chat route."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

from schemas.profile import UserProfile


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=6000)


class SchemeRef(BaseModel):
    id: str
    source_id: str
    name: str
    official_url: Optional[str] = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    profile: Optional[UserProfile] = None
    scheme: Optional[SchemeRef] = None
    history: list[ChatTurn] = Field(default_factory=list, max_length=30)
