from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PublicUserRole(str, Enum):
    WORKER = "worker"
    EMPLOYER = "employer"


class FirebaseOnboardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: PublicUserRole


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    is_active: bool
    email_verified_at: datetime | None
    created_at: datetime
    updated_at: datetime
