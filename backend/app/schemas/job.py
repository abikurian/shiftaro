from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator,
)

from app.schemas.profile import normalize_skills

JobCategory = Literal[
    "catering", "photography", "videography", "event_management",
    "hospitality", "decoration", "other",
]
WorkerJobSort = Literal["upcoming", "highest_wage", "recent"]


class JobDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=150)
    category: JobCategory
    description: str = Field(min_length=1, max_length=5000)
    district: str = Field(min_length=1, max_length=80)
    locality: str = Field(min_length=1, max_length=120)
    venue: str | None = Field(default=None, max_length=200)
    shift_start: AwareDatetime
    shift_end: AwareDatetime
    wage_per_shift: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    vacancies: int = Field(strict=True, gt=0, le=2_147_483_647)
    required_skills: list[str] = Field(default_factory=list, max_length=30)
    minimum_experience_months: int = Field(default=0, strict=True, ge=0, le=600)


class JobWriteRequest(JobDetails):
    _normalize_skills = field_validator("required_skills")(normalize_skills)

    @model_validator(mode="after")
    def validate_shift(self) -> Self:
        if self.shift_end <= self.shift_start:
            raise ValueError("Shift end must be after shift start.")
        if self.shift_start <= datetime.now(timezone.utc):
            raise ValueError("Shift start must be in the future.")
        return self


class JobStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["closed", "cancelled"]


class JobResponse(JobDetails):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    employer_id: UUID
    status: Literal["open", "closed", "cancelled"]
    created_at: datetime
    updated_at: datetime


class JobPage(BaseModel):
    items: list[JobResponse]
    total: int
    page: int
    page_size: int


class WorkerJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    category: JobCategory
    description: str
    district: str
    locality: str
    venue: str | None
    shift_start: datetime
    shift_end: datetime
    wage_per_shift: Decimal
    vacancies: int
    required_skills: list[str]
    minimum_experience_months: int
    status: Literal["open", "closed", "cancelled"]
    employer_business_name: str
    created_at: datetime
    updated_at: datetime


class WorkerJobPage(BaseModel):
    items: list[WorkerJobResponse]
    total: int
    page: int
    page_size: int
