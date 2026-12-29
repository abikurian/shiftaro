from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.employer_profile import EmployerProfile
from app.models.job import Job
from app.models.job_application import JobApplication
from app.models.worker_profile import WorkerProfile
from app.schemas.application import (
    ApplicantSummary,
    ApplicationCreateRequest,
    ApplicationStatus,
    ApplicationStatusRequest,
    EmployerApplicationPage,
    EmployerApplicationResponse,
    WorkerApplicationPage,
    WorkerApplicationResponse,
)
from app.services.job_service import get_job
from app.services.profile_service import get_worker_profile


def _accepted_count(db: Session, job_id: UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(JobApplication)
            .where(
                JobApplication.job_id == job_id,
                JobApplication.status == "accepted",
            )
        )
        or 0
    )


def _to_worker_response(
    app_row: JobApplication,
    job: Job,
    business_name: str,
) -> WorkerApplicationResponse:
    return WorkerApplicationResponse(
        id=app_row.id,
        job_id=app_row.job_id,
        job_title=job.title,
        category=job.category,
        district=job.district,
        locality=job.locality,
        shift_start=job.shift_start,
        shift_end=job.shift_end,
        wage_per_shift=job.wage_per_shift,
        employer_business_name=business_name,
        message=app_row.message,
        status=app_row.status,
        created_at=app_row.created_at,
        updated_at=app_row.updated_at,
    )


def _to_employer_response(
    app_row: JobApplication,
    worker_profile: WorkerProfile,
) -> EmployerApplicationResponse:
    return EmployerApplicationResponse(
        id=app_row.id,
        job_id=app_row.job_id,
        worker_id=app_row.worker_id,
        message=app_row.message,
        status=app_row.status,
        applicant=ApplicantSummary.model_validate(worker_profile),
        created_at=app_row.created_at,
        updated_at=app_row.updated_at,
    )


def apply_to_job(
    db: Session,
    worker_id: UUID,
    job_id: UUID,
    payload: ApplicationCreateRequest,
) -> WorkerApplicationResponse:
    profile = get_worker_profile(db, worker_id)
    if profile is None:
        raise HTTPException(
            status_code=409,
            detail="Complete your worker profile before applying to a job.",
        )

    # Lock parent Job row first for consistent serialization.
    row = db.execute(
        select(Job, EmployerProfile.business_name)
        .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
        .where(Job.id == job_id)
        .with_for_update()
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")

    job, business_name = row
    if job.status != "open":
        raise HTTPException(status_code=409, detail="Job is not open for applications.")
    if job.shift_start <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="The shift has already started.")
    if _accepted_count(db, job.id) >= job.vacancies:
        raise HTTPException(status_code=409, detail="No vacancies remaining for this job.")
    if profile.experience_months < job.minimum_experience_months:
        raise HTTPException(
            status_code=422,
            detail="You do not meet the minimum experience requirement for this job.",
        )

    application = JobApplication(
        job_id=job.id,
        worker_id=worker_id,
        message=payload.message,
        status="pending",
    )
    db.add(application)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="You have already applied to this job.",
        ) from exc

    db.refresh(application)
    return _to_worker_response(application, job, business_name)


def list_worker_applications(
    db: Session,
    worker_id: UUID,
    *,
    status_filter: ApplicationStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> WorkerApplicationPage:
    conditions = [JobApplication.worker_id == worker_id]
    if status_filter is not None:
        conditions.append(JobApplication.status == status_filter)

    total = (
        db.scalar(
            select(func.count()).select_from(JobApplication).where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(JobApplication, Job, EmployerProfile.business_name)
        .join(Job, JobApplication.job_id == Job.id)
        .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
        .where(*conditions)
        .order_by(JobApplication.created_at.desc(), JobApplication.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        _to_worker_response(app_row, job, business_name)
        for app_row, job, business_name in rows
    ]
    return WorkerApplicationPage(
        items=items, total=total, page=page, page_size=page_size
    )


def withdraw_application(
    db: Session,
    worker_id: UUID,
    application_id: UUID,
) -> WorkerApplicationResponse:
    job_id = db.scalar(
        select(JobApplication.job_id).where(
            JobApplication.id == application_id,
            JobApplication.worker_id == worker_id,
        )
    )
    if job_id is None:
        raise HTTPException(status_code=404, detail="Application not found.")

    # Always lock parent Job row before JobApplication row.
    job_row = db.execute(
        select(Job, EmployerProfile.business_name)
        .join(EmployerProfile, Job.employer_id == EmployerProfile.user_id)
        .where(Job.id == job_id)
        .with_for_update()
    ).first()
    if job_row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    job, business_name = job_row

    application = db.scalar(
        select(JobApplication)
        .where(
            JobApplication.id == application_id,
            JobApplication.worker_id == worker_id,
        )
        .with_for_update()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if application.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending applications can be withdrawn.",
        )

    application.status = "withdrawn"
    db.commit()
    db.refresh(application)
    return _to_worker_response(application, job, business_name)


def list_employer_applications(
    db: Session,
    employer_id: UUID,
    job_id: UUID,
    *,
    status_filter: ApplicationStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> EmployerApplicationPage:
    # Verify employer owns the job (404 otherwise).
    get_job(db, employer_id, job_id)

    conditions = [JobApplication.job_id == job_id]
    if status_filter is not None:
        conditions.append(JobApplication.status == status_filter)

    total = (
        db.scalar(
            select(func.count()).select_from(JobApplication).where(*conditions)
        )
        or 0
    )
    rows = db.execute(
        select(JobApplication, WorkerProfile)
        .join(WorkerProfile, JobApplication.worker_id == WorkerProfile.user_id)
        .where(*conditions)
        .order_by(JobApplication.created_at.desc(), JobApplication.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        _to_employer_response(app_row, worker_profile)
        for app_row, worker_profile in rows
    ]
    return EmployerApplicationPage(
        items=items, total=total, page=page, page_size=page_size
    )


def update_application_status(
    db: Session,
    employer_id: UUID,
    job_id: UUID,
    application_id: UUID,
    payload: ApplicationStatusRequest,
) -> EmployerApplicationResponse:
    # Lock parent Job row first so concurrent acceptances serialize cleanly.
    job = get_job(db, employer_id, job_id, lock=True)
    if job.status != "open":
        raise HTTPException(
            status_code=409,
            detail="Applications cannot be updated for closed or cancelled jobs.",
        )

    application = db.scalar(
        select(JobApplication)
        .where(
            JobApplication.id == application_id,
            JobApplication.job_id == job.id,
        )
        .with_for_update()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if application.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending applications can be accepted or rejected.",
        )

    if payload.status == "accepted" and _accepted_count(db, job.id) >= job.vacancies:
        raise HTTPException(
            status_code=409,
            detail="No vacancies remaining for this job.",
        )

    application.status = payload.status
    db.commit()
    db.refresh(application)

    worker_profile = db.scalar(
        select(WorkerProfile).where(WorkerProfile.user_id == application.worker_id)
    )
    assert worker_profile is not None
    return _to_employer_response(application, worker_profile)
