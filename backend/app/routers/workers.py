from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.job import (
    JobCategory,
    WorkerJobPage,
    WorkerJobResponse,
    WorkerJobSort,
)
from app.schemas.profile import WorkerProfileResponse, WorkerProfileUpsertRequest
from app.services.job_service import get_available_job, list_available_jobs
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


@router.get("/jobs", response_model=WorkerJobPage)
def discover_jobs(
    search: str | None = Query(default=None, max_length=100),
    category: JobCategory | None = Query(default=None),
    district: str | None = Query(default=None, max_length=80),
    locality: str | None = Query(default=None, max_length=120),
    min_wage: Decimal | None = Query(
        default=None, gt=0, max_digits=12, decimal_places=2
    ),
    max_wage: Decimal | None = Query(
        default=None, gt=0, max_digits=12, decimal_places=2
    ),
    shift_date: date | None = Query(default=None),
    sort: WorkerJobSort = Query(default="upcoming"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    _: User = Depends(require_roles(UserRole.WORKER)),
    db: Session = Depends(get_db),
) -> WorkerJobPage:
    return list_available_jobs(
        db,
        search=search,
        category=category,
        district=district,
        locality=locality,
        min_wage=min_wage,
        max_wage=max_wage,
        shift_date=shift_date,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}", response_model=WorkerJobResponse)
def discover_job_detail(
    job_id: UUID,
    _: User = Depends(require_roles(UserRole.WORKER)),
    db: Session = Depends(get_db),
) -> WorkerJobResponse:
    return get_available_job(db, job_id)
