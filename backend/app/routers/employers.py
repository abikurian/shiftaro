from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.profile import EmployerProfileResponse, EmployerProfileUpsertRequest
from app.services.profile_service import get_employer_profile, upsert_employer_profile

router = APIRouter(prefix="/employers", tags=["employers"])


@router.get("/me/profile", response_model=EmployerProfileResponse)
def read_my_employer_profile(
    current_user: User = Depends(require_roles(UserRole.EMPLOYER)),
    db: Session = Depends(get_db),
) -> EmployerProfileResponse:
    profile = get_employer_profile(db, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employer profile not found.",
        )
    return EmployerProfileResponse.model_validate(profile)


@router.put("/me/profile", response_model=EmployerProfileResponse)
def upsert_my_employer_profile(
    payload: EmployerProfileUpsertRequest,
    current_user: User = Depends(require_roles(UserRole.EMPLOYER)),
    db: Session = Depends(get_db),
) -> EmployerProfileResponse:
    profile = upsert_employer_profile(db, current_user.id, payload)
    return EmployerProfileResponse.model_validate(profile)
