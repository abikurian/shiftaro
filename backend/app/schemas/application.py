from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

ApplicationStatus = Literal["pending", "accepted", "rejected", "withdrawn", "cancelled"]
EmployerApplicationDecision = Literal["accepted", "rejected"]


class ApplicationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str | None = Field(default=None, max_length=1000)

    @field_validator("message", mode="before")
    @classmethod
    def clean_message(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value


class ApplicationStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: EmployerApplicationDecision


class ApplicantSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    district: str
    locality: str
    skills: list[str]
    experience_months: int
    bio: str | None


class WorkerApplicationResponse(BaseModel):
    id: UUID
    job_id: UUID
    job_title: str
    category: str
    district: str
    locality: str
    shift_start: datetime
    shift_end: datetime
    wage_per_shift: Decimal
    employer_business_name: str
    message: str | None
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime


class WorkerApplicationPage(BaseModel):
    items: list[WorkerApplicationResponse]
    total: int
    page: int
    page_size: int


class EmployerApplicationResponse(BaseModel):
    id: UUID
    job_id: UUID
    worker_id: UUID
    message: str | None
    status: ApplicationStatus
    applicant: ApplicantSummary
    created_at: datetime
    updated_at: datetime


class EmployerApplicationPage(BaseModel):
    items: list[EmployerApplicationResponse]
    total: int
    page: int
    page_size: int
