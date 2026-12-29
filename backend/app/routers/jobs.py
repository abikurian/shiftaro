from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.application import (
    ApplicationStatus,
    ApplicationStatusRequest,
    EmployerApplicationPage,
    EmployerApplicationResponse,
)
from app.schemas.job import JobPage, JobResponse, JobStatusRequest, JobWriteRequest
from app.services import application_service, job_service

router = APIRouter(prefix="/employers/me/jobs", tags=["jobs"])
Employer = Annotated[User, Depends(require_roles(UserRole.EMPLOYER))]
Database = Annotated[Session, Depends(get_db)]


@router.post("", response_model=JobResponse, status_code=201)
def post_job(payload: JobWriteRequest, current_user: Employer, db: Database):
    return job_service.create_job(db, current_user.id, payload)


@router.get("", response_model=JobPage)
def list_my_jobs(
    current_user: Employer,
    db: Database,
    page: int = Query(1, ge=1, le=2_147_483_647),
    page_size: int = Query(20, ge=1, le=100),
):
    return job_service.list_jobs(db, current_user.id, page, page_size)


@router.get("/{job_id}", response_model=JobResponse)
def read_job(job_id: UUID, current_user: Employer, db: Database):
    return job_service.get_job(db, current_user.id, job_id)


@router.put("/{job_id}", response_model=JobResponse)
def replace_job(job_id: UUID, payload: JobWriteRequest, current_user: Employer, db: Database):
    return job_service.update_job(db, current_user.id, job_id, payload)


@router.patch("/{job_id}/status", response_model=JobResponse)
def change_job_status(
    job_id: UUID, payload: JobStatusRequest, current_user: Employer, db: Database
):
    return job_service.update_job(db, current_user.id, job_id, payload)


@router.get("/{job_id}/applications", response_model=EmployerApplicationPage)
def list_job_applications(
    job_id: UUID,
    current_user: Employer,
    db: Database,
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1, le=2_147_483_647),
    page_size: int = Query(default=20, ge=1, le=100),
):
    return application_service.list_employer_applications(
        db,
        current_user.id,
        job_id,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.patch(
    "/{job_id}/applications/{application_id}/status",
    response_model=EmployerApplicationResponse,
)
def decide_job_application(
    job_id: UUID,
    application_id: UUID,
    payload: ApplicationStatusRequest,
    current_user: Employer,
    db: Database,
):
    return application_service.update_application_status(
        db,
        current_user.id,
        job_id,
        application_id,
        payload,
    )
