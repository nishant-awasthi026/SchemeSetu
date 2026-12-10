"""User profile — the input of the /service route (validated with pydantic)."""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from schemas.constants import OCCUPATIONS, STATES_AND_UTS

Occupation = Literal[
    "farmer",
    "student",
    "salaried",
    "self_employed",
    "business_owner",
    "unemployed",
    "labourer",
    "street_vendor",
    "artisan",
    "homemaker",
    "retired",
    "other",
]


def age_from_dob(dob: date, today: Optional[date] = None) -> int:
    today = today or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class UserProfile(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    state: str = Field(description="Resident state or union territory")
    district: str = Field(min_length=1, max_length=80)
    dob: Optional[date] = Field(default=None, description="Date of birth (YYYY-MM-DD)")
    age: Optional[int] = Field(default=None, ge=0, le=120)
    gender: Literal["male", "female", "transgender"]
    email: Optional[EmailStr] = None
    occupation: Occupation
    annual_income: int = Field(ge=0, le=1_000_000_000, description="Annual family income in rupees")
    caste: Literal["General", "EWS", "OBC", "SC", "ST"]
    area: Literal["rural", "urban"]

    @field_validator("state")
    @classmethod
    def _known_state(cls, value: str) -> str:
        lookup = {s.lower(): s for s in STATES_AND_UTS}
        canonical = lookup.get(value.strip().lower())
        if not canonical:
            raise ValueError("Choose a valid Indian state or union territory")
        return canonical

    @field_validator("email", mode="before")
    @classmethod
    def _blank_email_is_none(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode="after")
    def _derive_age(self) -> "UserProfile":
        if self.dob is not None:
            if self.dob > date.today():
                raise ValueError("Date of birth cannot be in the future")
            self.age = age_from_dob(self.dob)
        if self.age is None:
            raise ValueError("Provide a date of birth or an age")
        return self

    @property
    def occupation_label(self) -> str:
        return OCCUPATIONS.get(self.occupation, self.occupation)

    def summary(self) -> str:
        """One-line plain-English description used in prompts and retrieval queries."""
        gender = {"male": "man", "female": "woman", "transgender": "transgender person"}[self.gender]
        return (
            f"{self.age}-year-old {gender}, {self.occupation_label.lower()}, "
            f"{self.caste} category, {self.area} area of {self.district}, {self.state}, "
            f"annual family income Rs {self.annual_income:,}"
        )
