from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.firebase_auth import (
    VerifiedFirebaseIdentity,
    get_verified_firebase_identity,
)
from app.database import get_db
from app.schemas.auth import FirebaseOnboardRequest, UserResponse
from app.services.auth_service import (
    AccountInactiveError,
    EmailAlreadyExistsError,
    get_user_by_firebase_uid,
    onboard_firebase_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/firebase/onboard",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def firebase_onboard(
    payload: FirebaseOnboardRequest,
    response: Response,
    identity: VerifiedFirebaseIdentity = Depends(get_verified_firebase_identity),
    db: Session = Depends(get_db),
) -> UserResponse:
    try:
        user, created = onboard_firebase_user(
            db,
            firebase_uid=identity.uid,
            email=identity.email,
            role=payload.role,
        )
    except AccountInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        ) from exc
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    if not created:
        response.status_code = status.HTTP_200_OK
    return UserResponse.model_validate(user)


@router.get("/firebase/me", response_model=UserResponse)
def read_firebase_current_user(
    identity: VerifiedFirebaseIdentity = Depends(get_verified_firebase_identity),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = get_user_by_firebase_uid(db, identity.uid)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        )
    return UserResponse.model_validate(user)
