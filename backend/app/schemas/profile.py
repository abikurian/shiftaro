from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_optional_text(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value


def _strip_text(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


class WorkerProfileUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    district: str = Field(min_length=1, max_length=80)
    locality: str = Field(min_length=1, max_length=120)
    skills: list[str] = Field(default_factory=list, max_length=30)
    experience_months: int = Field(default=0, ge=0, le=600)
    bio: str | None = Field(default=None, max_length=1000)

    @field_validator("full_name", "district", "locality", mode="before")
    @classmethod
    def strip_required_fields(cls, value: object) -> object:
        return _strip_text(value)

    @field_validator("phone", "bio", mode="before")
    @classmethod
    def clean_optional_fields(cls, value: object) -> object:
        return _normalize_optional_text(value)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        for raw_skill in value:
            cleaned = " ".join(raw_skill.strip().lower().split())
            if not cleaned:
                continue
            if len(cleaned) > 50:
                raise ValueError("Each skill must be at most 50 characters long")
            if cleaned not in seen:
                seen.add(cleaned)
                normalized.append(cleaned)
        return normalized


class WorkerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    full_name: str
    phone: str | None
    district: str
    locality: str
    skills: list[str]
    experience_months: int
    bio: str | None
    created_at: datetime
    updated_at: datetime


class EmployerProfileUpsertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_name: str = Field(min_length=1, max_length=150)
    contact_person: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=7, max_length=20)
    business_category: str = Field(min_length=1, max_length=80)
    district: str = Field(min_length=1, max_length=80)
    locality: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator(
        "business_name",
        "contact_person",
        "phone",
        "business_category",
        "district",
        "locality",
        mode="before",
    )
    @classmethod
    def strip_required_fields(cls, value: object) -> object:
        return _strip_text(value)

    @field_validator("description", mode="before")
    @classmethod
    def clean_description(cls, value: object) -> object:
        return _normalize_optional_text(value)


class EmployerProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    business_name: str
    contact_person: str
    phone: str
    business_category: str
    district: str
    locality: str
    description: str | None
    created_at: datetime
    updated_at: datetime
