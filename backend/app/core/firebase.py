import os
import threading
from pathlib import Path
from typing import Any

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import auth, credentials, exceptions

ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")

_init_lock = threading.Lock()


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
            project_id = os.getenv("FIREBASE_PROJECT_ID")
            if not project_id:
                raise RuntimeError("FIREBASE_PROJECT_ID environment variable is not set")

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
        )
    except (
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
        auth.UserDisabledError,
        ValueError,
    ) as exc:
        raise InvalidFirebaseTokenError("Invalid or revoked Firebase ID token") from exc
    except (auth.CertificateFetchError, exceptions.FirebaseError) as exc:
        raise FirebaseServiceUnavailableError(
            "Firebase authentication service is temporarily unavailable"
        ) from exc
