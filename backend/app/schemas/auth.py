from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr, field_validator


class PublicUserRole(str, Enum):
    WORKER = "worker"
    EMPLOYER = "employer"


class RegisterRequest(BaseModel):
    email: EmailStr
    password: SecretStr
    role: PublicUserRole

    @field_validator("email", mode="before")
    @classmethod
    def strip_and_lowercase_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value: SecretStr) -> SecretStr:
        length = len(value.get_secret_value())
        if length < 12:
            raise ValueError("Password must be at least 12 characters long")
        if length > 128:
            raise ValueError("Password must be at most 128 characters long")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: SecretStr

    @field_validator("email", mode="before")
    @classmethod
    def strip_and_lowercase_email(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("password")
    @classmethod
    def validate_password_present(cls, value: SecretStr) -> SecretStr:
        length = len(value.get_secret_value())
        if length == 0:
            raise ValueError("Password is required")
        if length > 128:
            raise ValueError("Password must be at most 128 characters long")
        return value


class RefreshTokenRequest(BaseModel):
    refresh_token: SecretStr

    @field_validator("refresh_token")
    @classmethod
    def validate_refresh_token_length(cls, value: SecretStr) -> SecretStr:
        token = value.get_secret_value()
        if len(token) == 0 or len(token) > 256:
            raise ValueError("Invalid refresh token length")
        return value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: int


class LogoutResponse(BaseModel):
    detail: str = "Logged out."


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
