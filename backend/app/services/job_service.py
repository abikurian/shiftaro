from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.schemas.job import JobPage, JobStatusRequest, JobWriteRequest
from app.services.profile_service import get_employer_profile


def create_job(db: Session, employer_id: UUID, payload: JobWriteRequest) -> Job:
    # Profile creation already validates every required employer field.
    if get_employer_profile(db, employer_id) is None:
        raise HTTPException(409, "Complete your employer profile before posting a job.")
    job = Job(employer_id=employer_id, **payload.model_dump())
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def list_jobs(db: Session, employer_id: UUID, page: int, page_size: int) -> JobPage:
    owned = Job.employer_id == employer_id
    total = db.scalar(select(func.count()).select_from(Job).where(owned))
    items = db.scalars(
        select(Job)
        .where(owned)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return JobPage(items=items, total=total, page=page, page_size=page_size)


def get_job(db: Session, employer_id: UUID, job_id: UUID, *, lock: bool = False) -> Job:
    query = select(Job).where(Job.id == job_id, Job.employer_id == employer_id)
    if lock:
        query = query.with_for_update()
    job = db.scalar(query)
    if job is None:
        raise HTTPException(404, "Job not found.")
    return job


def update_job(
    db: Session,
    employer_id: UUID,
    job_id: UUID,
    payload: JobWriteRequest | JobStatusRequest,
) -> Job:
    # Serialize edits and status changes so a concurrent close cannot be overwritten.
    job = get_job(db, employer_id, job_id, lock=True)
    if job.status != "open":
        raise HTTPException(409, "Closed or cancelled jobs cannot be changed.")
    if isinstance(payload, JobWriteRequest) and job.shift_start <= datetime.now(timezone.utc):
        raise HTTPException(409, "The shift has already started.")
    for field, value in payload.model_dump().items():
        setattr(job, field, value)
    db.commit()
    db.refresh(job)
    return job
