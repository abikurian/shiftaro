"""
Internal CLI script to provision a Shiftaro administrator account linked to
an existing Firebase Authentication user.

Run from backend/:
    .\\.venv\\Scripts\\python.exe -m scripts.create_firebase_admin
"""

import sys
from datetime import datetime, timezone

from firebase_admin import auth, exceptions
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.firebase import get_firebase_app
from app.database import SessionLocal
from app.models.user import User, UserRole


class FirebaseAdminProvisioningError(Exception):
    """Raised when a Firebase administrator cannot be provisioned safely."""


def provision_firebase_admin(db: Session, firebase_uid: str) -> User:
    """
    Fetch an existing Firebase user by UID and create a PostgreSQL admin row.

    Requires a verified email, rejects disabled accounts, rejects duplicate
    UIDs/emails, and never promotes existing workers or employers.
    """
    uid = firebase_uid.strip()
    if not uid:
        raise FirebaseAdminProvisioningError("Firebase UID is required.")

    try:
        fb_user = auth.get_user(uid, app=get_firebase_app())
    except auth.UserNotFoundError as exc:
        raise FirebaseAdminProvisioningError(
            "No Firebase account found for that UID."
        ) from exc
    except exceptions.FirebaseError as exc:
        raise FirebaseAdminProvisioningError(
            f"Firebase lookup failed ({type(exc).__name__})."
        ) from exc

    if fb_user.disabled:
        raise FirebaseAdminProvisioningError(
            "Cannot provision a disabled Firebase account as admin."
        )
    if not fb_user.email or not fb_user.email_verified:
        raise FirebaseAdminProvisioningError(
            "Firebase account must have a verified email address."
        )

    normalized_email = fb_user.email.strip().lower()

    if db.scalar(select(User).where(User.firebase_uid == uid)) is not None:
        raise FirebaseAdminProvisioningError(
            "A user with this Firebase UID already exists. "
            "Existing accounts will not be promoted."
        )
    if db.scalar(select(User).where(User.email == normalized_email)) is not None:
        raise FirebaseAdminProvisioningError(
            "A user with this email already exists. "
            "Existing accounts will not be linked or promoted."
        )

    admin = User(
        firebase_uid=uid,
        email=normalized_email,
        role=UserRole.ADMIN.value,
        is_active=True,
        email_verified_at=datetime.now(timezone.utc),
    )
    db.add(admin)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise FirebaseAdminProvisioningError(
            "Account conflict detected. Existing accounts will not be promoted."
        ) from exc

    db.refresh(admin)
    return admin


def main() -> int:
    firebase_uid = input("Existing Firebase UID: ").strip()
    with SessionLocal() as db:
        try:
            admin = provision_firebase_admin(db, firebase_uid=firebase_uid)
        except FirebaseAdminProvisioningError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    print(
        f"Provisioned Firebase admin: id={admin.id}, "
        f"email={admin.email}, role={admin.role}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
