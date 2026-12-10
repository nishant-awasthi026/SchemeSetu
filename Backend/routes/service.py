"""
input -> routes '/service' -> validation(pydantic):
            name,
            resident state and district
            age and dob
            gender
            email,
            occupation and income
            caste
            rural
-> rag pipeline -> response -> res("/service")

Implemented as POST /api/service: the profile carries personal details (name, email,
date of birth), which should travel in a request body rather than a GET query string
that ends up in server and proxy logs.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from DB.database import get_db
from DB.models import Profile, User
from schemas.profile import UserProfile
from schemas.scheme import ServiceResponse
from Services.auth import get_optional_user
from Services.eligibility import match_schemes

log = logging.getLogger("schemesetu.routes.service")
router = APIRouter(tags=["schemes"])


def save_profile(db: Session, user: User, profile: UserProfile) -> None:
    data = profile.model_dump(mode="json")
    if user.profile is None:
        db.add(Profile(user_id=user.id, data=data))
    else:
        user.profile.data = data
    db.commit()


@router.post("/service", response_model=ServiceResponse)
def find_schemes(
    profile: UserProfile,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> ServiceResponse:
    """Match a citizen's profile against indexed schemes and return eligibility cards."""
    try:
        cards, ai_used = match_schemes(profile)
    except Exception as exc:
        log.exception("Scheme matching failed")
        raise HTTPException(status_code=503, detail="Scheme search is unavailable right now. Try again shortly.") from exc

    if user is not None:
        save_profile(db, user, profile)

    return ServiceResponse(
        profile=profile,
        schemes=cards,
        ai_used=ai_used,
        generated_at=datetime.now(timezone.utc),
    )
