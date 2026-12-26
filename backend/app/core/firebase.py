import logging
import os
import threading
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import auth, credentials, exceptions

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

logger = logging.getLogger(__name__)
_init_lock = threading.Lock()
FIREBASE_CLOCK_SKEW_SECONDS = 10
DEMO_PROJECT_ID = "demo-shiftaro"
DEMO_DATABASE_NAME = "shiftaro_demo"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def validate_firebase_environment() -> None:
    """
    Enforce strict safety boundaries for Firebase Emulator demo mode.

    When FIREBASE_AUTH_EMULATOR_HOST is set, require:
      - a loopback host (127.0.0.1, localhost, or ::1)
      - FIREBASE_PROJECT_ID=demo-shiftaro
      - POSTGRES_DB=shiftaro_demo
    """
    emulator_host = (os.getenv("FIREBASE_AUTH_EMULATOR_HOST") or "").strip()
    if not emulator_host:
        return

    parsed = urlparse(f"http://{emulator_host}")
    if parsed.hostname not in LOOPBACK_HOSTS:
        raise RuntimeError(
            "FIREBASE_AUTH_EMULATOR_HOST must point to a loopback address."
        )

    project_id = (os.getenv("FIREBASE_PROJECT_ID") or "").strip()
    if project_id != DEMO_PROJECT_ID:
        raise RuntimeError(
            f"FIREBASE_AUTH_EMULATOR_HOST requires FIREBASE_PROJECT_ID={DEMO_PROJECT_ID}."
        )

    db_name = (os.getenv("POSTGRES_DB") or "").strip()
    if db_name != DEMO_DATABASE_NAME:
        raise RuntimeError(
            f"FIREBASE_AUTH_EMULATOR_HOST requires POSTGRES_DB={DEMO_DATABASE_NAME}."
        )


class InvalidFirebaseTokenError(Exception):
    """Raised when a Firebase ID token is invalid, expired, revoked, or missing."""


class FirebaseServiceUnavailableError(Exception):
    """Raised when Firebase Authentication cannot be reached to verify tokens."""


def get_firebase_app() -> firebase_admin.App:
    """
    Return the initialized default Firebase Admin App, initializing it once.

    Uses Application Default Credentials (GOOGLE_APPLICATION_CREDENTIALS from
    the environment) and FIREBASE_PROJECT_ID so credentials are loaded solely
    by the Firebase Admin SDK at runtime.
    """
    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    with _init_lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            validate_firebase_environment()
            project_id = os.getenv("FIREBASE_PROJECT_ID")
            if not project_id:
                raise RuntimeError("FIREBASE_PROJECT_ID environment variable is not set")

            emulator_host = os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
            if emulator_host:
                # Local emulator mode: never load real service account credentials.
                return firebase_admin.initialize_app(options={"projectId": project_id})

            cred = credentials.ApplicationDefault()
            return firebase_admin.initialize_app(
                cred,
                options={"projectId": project_id},
            )


def verify_firebase_id_token(id_token: str) -> dict[str, Any]:
    """
    Verify a Firebase ID token with revocation checking enabled.

    Returns the decoded token claims on success or raises
    InvalidFirebaseTokenError without exposing the raw token.
    """
    if not id_token or not isinstance(id_token, str):
        raise InvalidFirebaseTokenError("Firebase ID token is required")

    try:
        return auth.verify_id_token(
            id_token,
            app=get_firebase_app(),
            check_revoked=True,
            clock_skew_seconds=FIREBASE_CLOCK_SKEW_SECONDS,
        )
    except (
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
        auth.UserDisabledError,
        ValueError,
    ) as exc:
        logger.warning("Firebase ID token rejected (%s)", type(exc).__name__)
        raise InvalidFirebaseTokenError("Invalid or revoked Firebase ID token") from exc
    except (auth.CertificateFetchError, exceptions.FirebaseError) as exc:
        logger.error("Firebase verification service error (%s)", type(exc).__name__)
        raise FirebaseServiceUnavailableError(
            "Firebase authentication service is temporarily unavailable"
        ) from exc
