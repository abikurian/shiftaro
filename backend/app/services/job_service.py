from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.employer_profile import EmployerProfile
from app.models.job import Job
from app.schemas.job import (
    JobCategory,
    JobPage,
    JobStatusRequest,
    JobWriteRequest,
    WorkerJobPage,
    WorkerJobResponse,
    WorkerJobSort,
)
from app.services.profile_service import get_employer_profile

IST = timezone(timedelta(hours=5, minutes=30))
_LIKE_ESCAPE = "\\"


def _escape_like(term: str) -> str:
    return (
        term.replace(_LIKE_ESCAPE, _LIKE_ESCAPE + _LIKE_ESCAPE)
        .replace("%", f"{_LIKE_ESCAPE}%")
        .replace("_", f"{_LIKE_ESCAPE}_")
    )


def _to_worker_job_response(job: Job, business_name: str) -> WorkerJobResponse:
    return WorkerJobResponse(
        id=job.id,
        title=job.title,
        category=job.category,
        description=job.description,
        district=job.district,
        locality=job.locality,
        venue=job.venue,
        shift_start=job.shift_start,
        shift_end=job.shift_end,
        wage_per_shift=job.wage_per_shift,
        vacancies=job.vacancies,
        required_skills=list(job.required_skills),
        minimum_experience_months=job.minimum_experience_months,
        status=job.status,
        employer_business_name=business_name,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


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


def list_available_jobs(
    db: Session,
    *,
    search: str | None = None,
    category: JobCategory | None = None,
    district: str | None = None,
    locality: str | None = None,
    min_wage: Decimal | None = None,
    max_wage: Decimal | None = None,
    shift_date: date | None = None,
    sort: WorkerJobSort = "upcoming",
    page: int = 1,
    page_size: int = 20,
) -> WorkerJobPage:
    if min_wage is not None and max_wage is not None and min_wage > max_wage:
        raise HTTPException(
            status_code=422,
            detail="Minimum wage cannot exceed maximum wage.",
        )

    now = datetime.now(timezone.utc)
    conditions = [Job.status == "open", Job.shift_start > now]

    if search is not None and search.strip():
        pattern = f"%{_escape_like(search.strip())}%"
        conditions.append(
            or_(
                Job.title.ilike(pattern, escape=_LIKE_ESCAPE),
                Job.description.ilike(pattern, escape=_LIKE_ESCAPE),
                func.array_to_string(Job.required_skills, " ").ilike(
                    pattern, escape=_LIKE_ESCAPE
                ),
            )
        )

    if category is not None:
        conditions.append(Job.category == category)

    if district is not None and district.strip():
        conditions.append(func.lower(Job.district) == district.strip().lower())

    if locality is not None and locality.strip():
        conditions.append(func.lower(Job.locality) == locality.strip().lower())

    if min_wage is not None:
        conditions.append(Job.wage_per_shift >= min_wage)

    if max_wage is not None:
        conditions.append(Job.wage_per_shift <= max_wage)

    if shift_date is not None:
        start_ist = datetime.combine(shift_date, time.min, tzinfo=IST)
        end_ist = start_ist + timedelta(days=1)
        conditions.append(Job.shift_start >= start_ist.astimezone(timezone.utc))
        conditions.append(Job.shift_start < end_ist.astimezone(timezone.utc))

    if sort == "highest_wage":
        ordering = (Job.wage_per_shift.desc(), Job.shift_start.asc(), Job.id.asc())
    elif sort == "recent":
        ordering = (Job.created_at.desc(), Job.id.desc())
    else:
        ordering = (Job.shift_start.asc(), Job.id.asc())

    total = (
        db.scalar(
            select(func.count())
            .select_from(Job)
            .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
            .where(*conditions)
        )
        or 0
    )

    rows = db.execute(
        select(Job, EmployerProfile.business_name)
        .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
        .where(*conditions)
        .order_by(*ordering)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [_to_worker_job_response(job, business_name) for job, business_name in rows]
    return WorkerJobPage(items=items, total=total, page=page, page_size=page_size)


def get_available_job(db: Session, job_id: UUID) -> WorkerJobResponse:
    now = datetime.now(timezone.utc)
    row = db.execute(
        select(Job, EmployerProfile.business_name)
        .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
        .where(Job.id == job_id, Job.status == "open", Job.shift_start > now)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    job, business_name = row
    return _to_worker_job_response(job, business_name)
