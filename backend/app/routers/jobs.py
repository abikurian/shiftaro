from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.job import JobPage, JobResponse, JobStatusRequest, JobWriteRequest
from app.services import job_service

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
