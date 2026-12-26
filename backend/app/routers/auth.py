from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.firebase_auth import (
    VerifiedFirebaseIdentity,
    get_verified_firebase_identity,
)
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
)
from app.database import get_db
from app.models.user import User
from app.schemas.auth import (
    FirebaseOnboardRequest,
    LoginRequest,
    LogoutResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    AccountInactiveError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    authenticate_user,
    create_refresh_session,
    get_active_user_by_id,
    get_user_by_firebase_uid,
    onboard_firebase_user,
    register_user,
    revoke_refresh_session,
    rotate_refresh_session,
)

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Not authenticated.")

    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise _unauthorized() from exc

    user_id = UUID(str(payload["sub"]))
    user = get_active_user_by_id(db, user_id)
    if user is None:
        raise _unauthorized()

    return user


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    try:
        user = register_user(db, payload)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        user = authenticate_user(db, payload)
    except InvalidCredentialsError as exc:
        raise _unauthorized("Invalid email or password.") from exc

    access_token, expires_in = create_access_token(user_id=user.id, role=user.role)
    refresh_token, refresh_expires_in = create_refresh_session(db, user.id)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        refresh_expires_in=refresh_expires_in,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        user, new_refresh_token, refresh_expires_in = rotate_refresh_session(
            db, payload.refresh_token.get_secret_value()
        )
    except InvalidRefreshTokenError as exc:
        raise _unauthorized("Invalid or expired refresh token.") from exc

    access_token, expires_in = create_access_token(user_id=user.id, role=user.role)
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=expires_in,
        refresh_expires_in=refresh_expires_in,
    )


@router.post("/logout", response_model=LogoutResponse)
def logout(payload: RefreshTokenRequest, db: Session = Depends(get_db)) -> LogoutResponse:
    revoke_refresh_session(db, payload.refresh_token.get_secret_value())
    return LogoutResponse(detail="Logged out.")


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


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
