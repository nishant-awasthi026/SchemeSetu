"""Optional accounts: sign up / sign in to keep your profile across devices."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from DB.database import get_db
from DB.models import User
from routes.service import save_profile
from schemas.auth import AuthResponse, LoginRequest, MeResponse, RegisterRequest, UserOut
from schemas.profile import UserProfile
from Services.auth import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def _user_out(user: User) -> UserOut:
    return UserOut(id=user.id, name=user.name, email=user.email)


def _stored_profile(user: User) -> Optional[UserProfile]:
    if user.profile is None:
        return None
    try:
        return UserProfile.model_validate(user.profile.data)
    except ValidationError:
        return None


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")
    user = User(name=body.name, email=email, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthResponse(access_token=create_access_token(user.id), user=_user_out(user))


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return AuthResponse(access_token=create_access_token(user.id), user=_user_out(user), profile=_stored_profile(user))


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(user=_user_out(user), profile=_stored_profile(user))


@router.put("/profile", response_model=MeResponse)
def update_profile(profile: UserProfile, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MeResponse:
    save_profile(db, user, profile)
    return MeResponse(user=_user_out(user), profile=profile)
