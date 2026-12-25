from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest

# Precomputed once at import time so unknown-email logins still pay Argon2id cost.
_DUMMY_PASSWORD_HASH = hash_password("shiftaro-dummy-timing-check-password")


class EmailAlreadyExistsError(Exception):
    """Raised when attempting to register an email that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid or the account is inactive."""


def _is_unique_email_violation(exc: IntegrityError) -> bool:
    orig = exc.orig
    pgcode = getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None)
    if pgcode == "23505":
        return True
    message = str(orig).lower()
    return "unique" in message and "email" in message


def register_user(db: Session, payload: RegisterRequest) -> User:
    """Create and persist a new user account with an Argon2id password hash."""
    user = User(
        email=str(payload.email).strip().lower(),
        hashed_password=hash_password(payload.password.get_secret_value()),
        role=payload.role.value,
        email_verified_at=None,
    )

    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if _is_unique_email_violation(exc):
            raise EmailAlreadyExistsError("Email is already registered") from exc
        raise

    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> User:
    """Authenticate an active user by email and password."""
    normalized_email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))

    plain_password = payload.password.get_secret_value()
    if user is None:
        verify_password(plain_password, _DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError("Invalid email or password")

    if not verify_password(plain_password, user.hashed_password):
        raise InvalidCredentialsError("Invalid email or password")

    if not user.is_active:
        raise InvalidCredentialsError("Invalid email or password")

    return user


def get_active_user_by_id(db: Session, user_id: UUID) -> User | None:
    """Fetch a user from PostgreSQL only if the account is active."""
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active:
        return None
    return user
