from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import PublicUserRole


class EmailAlreadyExistsError(Exception):
    """Raised when an email address is already registered to another user."""


class AccountInactiveError(Exception):
    """Raised when an existing user account is deactivated."""


def get_user_by_firebase_uid(db: Session, firebase_uid: str) -> User | None:
    """Fetch a user from PostgreSQL by their linked Firebase UID."""
    return db.scalar(select(User).where(User.firebase_uid == firebase_uid))


def onboard_firebase_user(
    db: Session,
    firebase_uid: str,
    email: str,
    role: PublicUserRole,
) -> tuple[User, bool]:
    """
    Create a PostgreSQL user for a verified Firebase identity.

    Returns (user, created). Repeated onboarding with the same firebase_uid
    returns the existing user with created=False without changing its role.
    Never links accounts automatically by email.
    """
    normalized_email = email.strip().lower()

    existing_by_uid = get_user_by_firebase_uid(db, firebase_uid)
    if existing_by_uid is not None:
        if not existing_by_uid.is_active:
            raise AccountInactiveError("Account is inactive")
        return existing_by_uid, False

    existing_by_email = db.scalar(select(User).where(User.email == normalized_email))
    if existing_by_email is not None:
        raise EmailAlreadyExistsError("Email is already registered")

    user = User(
        firebase_uid=firebase_uid,
        email=normalized_email,
        role=role.value,
        is_active=True,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        concurrent_uid_user = get_user_by_firebase_uid(db, firebase_uid)
        if concurrent_uid_user is not None:
            if not concurrent_uid_user.is_active:
                raise AccountInactiveError("Account is inactive") from exc
            return concurrent_uid_user, False
        concurrent_email_user = db.scalar(
            select(User).where(User.email == normalized_email)
        )
        if concurrent_email_user is not None:
            raise EmailAlreadyExistsError("Email is already registered") from exc
        raise

    db.refresh(user)
    return user, True
