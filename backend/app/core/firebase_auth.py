from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.firebase import (
    FirebaseServiceUnavailableError,
    InvalidFirebaseTokenError,
    verify_firebase_id_token,
)

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class VerifiedFirebaseIdentity:
    uid: str
    email: str
    email_verified: bool


def _unauthorized(detail: str = "Could not validate Firebase credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_verified_firebase_identity(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> VerifiedFirebaseIdentity:
    """
    FastAPI dependency that verifies a Firebase ID token from Authorization header.

    Returns 401 for missing/invalid credentials, 503 for Firebase outages, and
    403 when the Firebase account's email address is not verified.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Not authenticated.")

    try:
        claims = verify_firebase_id_token(credentials.credentials)
    except InvalidFirebaseTokenError as exc:
        raise _unauthorized() from exc
    except FirebaseServiceUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable.",
        ) from exc

    uid = claims.get("uid") or claims.get("sub")
    email = claims.get("email")
    email_verified = bool(claims.get("email_verified"))

    if not isinstance(uid, str) or not uid.strip():
        raise _unauthorized()
    if not isinstance(email, str) or not email.strip():
        raise _unauthorized()
    if not email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address must be verified.",
        )

    return VerifiedFirebaseIdentity(
        uid=uid.strip(),
        email=email.strip().lower(),
        email_verified=True,
    )
