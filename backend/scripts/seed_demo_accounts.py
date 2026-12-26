"""
Idempotent seed script for local Shiftaro demo accounts.

Strictly restricted to:
  - FIREBASE_AUTH_EMULATOR_HOST pointing to localhost/127.0.0.1
  - FIREBASE_PROJECT_ID=demo-shiftaro
  - POSTGRES_DB=shiftaro_demo

Run from backend/ with the Firebase Auth Emulator running:
    $env:FIREBASE_AUTH_EMULATOR_HOST="127.0.0.1:9099"
    $env:FIREBASE_PROJECT_ID="demo-shiftaro"
    $env:POSTGRES_DB="shiftaro_demo"
    $env:GOOGLE_APPLICATION_CREDENTIALS=""
    .\\.venv\\Scripts\\python.exe -m scripts.seed_demo_accounts
"""

import os
import sys
from datetime import datetime, timezone
from urllib.parse import urlparse

from firebase_admin import auth
from sqlalchemy import select

from app.core.firebase import get_firebase_app
from app.database import SessionLocal
from app.models.user import User, UserRole

DEMO_PROJECT_ID = "demo-shiftaro"
DEMO_DATABASE_NAME = "shiftaro_demo"
ALLOWED_EMULATOR_HOSTS = {"127.0.0.1", "localhost"}

DEMO_ACCOUNTS = (
    {
        "uid": "demo-worker-uid",
        "email": "worker@shiftaro.test",
        "password": "123456",
        "role": UserRole.WORKER.value,
    },
    {
        "uid": "demo-employer-uid",
        "email": "employer@shiftaro.test",
        "password": "123456",
        "role": UserRole.EMPLOYER.value,
    },
    {
        "uid": "demo-admin-uid",
        "email": "admin@shiftaro.test",
        "password": "123456",
        "role": UserRole.ADMIN.value,
    },
)


def _assert_safe_demo_environment() -> None:
    emulator_host = (os.getenv("FIREBASE_AUTH_EMULATOR_HOST") or "").strip()
    if not emulator_host:
        raise RuntimeError(
            "Refusing to seed: FIREBASE_AUTH_EMULATOR_HOST is not set."
        )

    parsed = urlparse(f"http://{emulator_host}")
    if parsed.hostname not in ALLOWED_EMULATOR_HOSTS:
        raise RuntimeError(
            "Refusing to seed: FIREBASE_AUTH_EMULATOR_HOST must bind to localhost."
        )

    project_id = (os.getenv("FIREBASE_PROJECT_ID") or "").strip()
    if project_id != DEMO_PROJECT_ID:
        raise RuntimeError(
            f"Refusing to seed: FIREBASE_PROJECT_ID must be '{DEMO_PROJECT_ID}'."
        )

    db_name = (os.getenv("POSTGRES_DB") or "").strip()
    if db_name != DEMO_DATABASE_NAME:
        raise RuntimeError(
            f"Refusing to seed: POSTGRES_DB must be '{DEMO_DATABASE_NAME}'."
        )


def _ensure_emulator_user(app, account: dict[str, str]) -> None:
    try:
        auth.get_user(account["uid"], app=app)
        auth.update_user(
            account["uid"],
            email=account["email"],
            password=account["password"],
            email_verified=True,
            disabled=False,
            app=app,
        )
    except auth.UserNotFoundError:
        auth.create_user(
            uid=account["uid"],
            email=account["email"],
            password=account["password"],
            email_verified=True,
            disabled=False,
            app=app,
        )


def _ensure_db_user(db, account: dict[str, str]) -> None:
    now = datetime.now(timezone.utc)
    existing = db.scalar(select(User).where(User.firebase_uid == account["uid"]))
    if existing is not None:
        existing.email = account["email"]
        existing.role = account["role"]
        existing.is_active = True
        if existing.email_verified_at is None:
            existing.email_verified_at = now
        db.commit()
        return

    email_conflict = db.scalar(select(User).where(User.email == account["email"]))
    if email_conflict is not None:
        raise RuntimeError(
            f"Email {account['email']} already exists with a different UID."
        )

    user = User(
        firebase_uid=account["uid"],
        email=account["email"],
        hashed_password=None,
        role=account["role"],
        is_active=True,
        email_verified_at=now,
    )
    db.add(user)
    db.commit()


def main() -> int:
    try:
        _assert_safe_demo_environment()
    except RuntimeError as exc:
        print(f"SAFETY ERROR: {exc}", file=sys.stderr)
        return 1

    app = get_firebase_app()
    with SessionLocal() as db:
        for account in DEMO_ACCOUNTS:
            _ensure_emulator_user(app, account)
            _ensure_db_user(db, account)
            print(
                f"Seeded demo account: email={account['email']}, "
                f"role={account['role']}, uid={account['uid']}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
