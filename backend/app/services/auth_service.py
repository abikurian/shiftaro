from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    REFRESH_TOKEN_EXPIRE_DAYS,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.schemas.auth import LoginRequest, PublicUserRole, RegisterRequest

# Precomputed once at import time so unknown-email logins still pay Argon2id cost.
_DUMMY_PASSWORD_HASH = hash_password("shiftaro-dummy-timing-check-password")


class EmailAlreadyExistsError(Exception):
    """Raised when attempting to register an email that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid or the account is inactive."""


class InvalidRefreshTokenError(Exception):
    """Raised when a refresh token is invalid, expired, revoked, or reused."""


class AccountInactiveError(Exception):
    """Raised when an existing user account is deactivated."""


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
    if user is None or user.hashed_password is None:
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


def _revoke_session_family(db: Session, family_id: UUID, now: datetime) -> None:
    """Revoke all active refresh sessions belonging to the given family."""
    db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.family_id == family_id,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def create_refresh_session(db: Session, user_id: UUID) -> tuple[str, int]:
    """Create a new 7-day refresh session family and return (raw_token, expires_in_seconds)."""
    raw_token = generate_refresh_token()
    token_hash = hash_refresh_token(raw_token)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    session = RefreshSession(
        user_id=user_id,
        family_id=uuid4(),
        token_hash=token_hash,
        created_at=now,
        expires_at=expires_at,
        revoked_at=None,
    )
    db.add(session)
    db.commit()
    return raw_token, int((expires_at - now).total_seconds())


def rotate_refresh_session(db: Session, raw_token: str) -> tuple[User, str, int]:
    """
    Transactionally validate and rotate a refresh token.

    Acquires a row lock on the parent User row first so concurrent refresh and
    logout calls for the same user are strictly serialized without deadlocks.
    If a revoked token is presented (replay/reuse), revokes the entire session
    family and commits that revocation before raising InvalidRefreshTokenError.
    """
    token_hash = hash_refresh_token(raw_token)
    user_id = db.scalar(
        select(RefreshSession.user_id).where(RefreshSession.token_hash == token_hash)
    )
    if user_id is None:
        raise InvalidRefreshTokenError("Invalid refresh token")

    # Serialize refresh/logout operations for this user via parent row lock.
    user = db.scalar(select(User).where(User.id == user_id).with_for_update())
    session = db.scalar(
        select(RefreshSession)
        .where(RefreshSession.token_hash == token_hash)
        .with_for_update()
    )
    if session is None:
        db.rollback()
        raise InvalidRefreshTokenError("Invalid refresh token")

    now = datetime.now(timezone.utc)

    if user is None or not user.is_active:
        _revoke_session_family(db, session.family_id, now)
        db.commit()
        raise InvalidRefreshTokenError("Inactive user account")

    if session.revoked_at is not None:
        # Replay / reuse detected: revoke entire family and commit immediately.
        _revoke_session_family(db, session.family_id, now)
        db.commit()
        raise InvalidRefreshTokenError("Refresh token reuse detected")

    if session.expires_at <= now:
        session.revoked_at = now
        db.commit()
        raise InvalidRefreshTokenError("Refresh token expired")

    # Rotate token while preserving the original absolute expires_at.
    session.revoked_at = now
    new_raw_token = generate_refresh_token()
    new_session = RefreshSession(
        user_id=user.id,
        family_id=session.family_id,
        token_hash=hash_refresh_token(new_raw_token),
        created_at=now,
        expires_at=session.expires_at,
        revoked_at=None,
    )
    db.add(new_session)
    db.commit()

    remaining_seconds = max(0, int((session.expires_at - now).total_seconds()))
    return user, new_raw_token, remaining_seconds


def revoke_refresh_session(db: Session, raw_token: str) -> None:
    """
    Idempotently revoke the entire session family associated with raw_token.

    Locks the parent User row first to serialize cleanly with concurrent refresh.
    """
    token_hash = hash_refresh_token(raw_token)
    user_id = db.scalar(
        select(RefreshSession.user_id).where(RefreshSession.token_hash == token_hash)
    )
    if user_id is None:
        return

    db.scalar(select(User).where(User.id == user_id).with_for_update())
    session = db.scalar(
        select(RefreshSession)
        .where(RefreshSession.token_hash == token_hash)
        .with_for_update()
    )
    if session is None:
        db.rollback()
        return

    _revoke_session_family(db, session.family_id, datetime.now(timezone.utc))
    db.commit()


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
        hashed_password=None,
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
