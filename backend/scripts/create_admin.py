"""
Internal CLI script to create an administrator account for Shiftaro.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.create_admin
"""

import getpass
import sys

from pydantic import BaseModel, EmailStr, SecretStr, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.user import User, UserRole
from app.schemas.auth import RegisterRequest


class AdminCreateInput(BaseModel):
    email: EmailStr
    password: SecretStr

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return RegisterRequest.strip_and_lowercase_email(value)

    @field_validator("password")
    @classmethod
    def check_password_length(cls, value: SecretStr) -> SecretStr:
        return RegisterRequest.validate_password_length(value)


class AdminCreationError(Exception):
    """Raised when an administrator account cannot be created."""


def create_admin_user(db: Session, email: str, password: str) -> User:
    """
    Validate inputs and create a new admin user without promoting existing users.
    """
    try:
        validated = AdminCreateInput(email=email, password=password)
    except ValidationError as exc:
        messages = [err["msg"] for err in exc.errors()]
        raise AdminCreationError("; ".join(messages)) from exc

    normalized_email = str(validated.email).strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise AdminCreationError(
            "An account with this email already exists. "
            "Existing accounts will not be promoted."
        )

    admin = User(
        email=normalized_email,
        hashed_password=hash_password(validated.password.get_secret_value()),
        role=UserRole.ADMIN.value,
        is_active=True,
        email_verified_at=None,
    )
    db.add(admin)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AdminCreationError(
            "An account with this email already exists. "
            "Existing accounts will not be promoted."
        ) from exc

    db.refresh(admin)
    return admin


def main() -> int:
    email = input("Admin email: ").strip()
    password = getpass.getpass("Admin password (12-128 chars): ")
    confirm_password = getpass.getpass("Confirm admin password: ")

    if password != confirm_password:
        print("Error: Passwords do not match.", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        try:
            admin = create_admin_user(db, email=email, password=password)
        except AdminCreationError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    print(f"Created admin account: id={admin.id}, email={admin.email}, role={admin.role}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
