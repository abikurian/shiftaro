from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.profile import WorkerProfileResponse, WorkerProfileUpsertRequest
from app.services.profile_service import get_worker_profile, upsert_worker_profile

router = APIRouter(prefix="/workers", tags=["workers"])


@router.get("/me/profile", response_model=WorkerProfileResponse)
def read_my_worker_profile(
    current_user: User = Depends(require_roles(UserRole.WORKER)),
    db: Session = Depends(get_db),
) -> WorkerProfileResponse:
    profile = get_worker_profile(db, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Worker profile not found.",
        )
    return WorkerProfileResponse.model_validate(profile)


@router.put("/me/profile", response_model=WorkerProfileResponse)
def upsert_my_worker_profile(
    payload: WorkerProfileUpsertRequest,
    current_user: User = Depends(require_roles(UserRole.WORKER)),
    db: Session = Depends(get_db),
) -> WorkerProfileResponse:
    profile = upsert_worker_profile(db, current_user.id, payload)
    return WorkerProfileResponse.model_validate(profile)
