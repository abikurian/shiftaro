from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.employer_profile import EmployerProfile
from app.models.worker_profile import WorkerProfile
from app.schemas.profile import (
    EmployerProfileUpsertRequest,
    WorkerProfileUpsertRequest,
)


def get_worker_profile(db: Session, user_id: UUID) -> WorkerProfile | None:
    return db.scalar(select(WorkerProfile).where(WorkerProfile.user_id == user_id))


def upsert_worker_profile(
    db: Session,
    user_id: UUID,
    payload: WorkerProfileUpsertRequest,
) -> WorkerProfile:
    data = payload.model_dump()
    existing = get_worker_profile(db, user_id)
    if existing is not None:
        for field, value in data.items():
            setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing

    profile = WorkerProfile(user_id=user_id, **data)
    db.add(profile)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = get_worker_profile(db, user_id)
        if existing is None:
            raise
        for field, value in data.items():
            setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing

    db.refresh(profile)
    return profile


def get_employer_profile(db: Session, user_id: UUID) -> EmployerProfile | None:
    return db.scalar(select(EmployerProfile).where(EmployerProfile.user_id == user_id))


def upsert_employer_profile(
    db: Session,
    user_id: UUID,
    payload: EmployerProfileUpsertRequest,
) -> EmployerProfile:
    data = payload.model_dump()
    existing = get_employer_profile(db, user_id)
    if existing is not None:
        for field, value in data.items():
            setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing

    profile = EmployerProfile(user_id=user_id, **data)
    db.add(profile)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = get_employer_profile(db, user_id)
        if existing is None:
            raise
        for field, value in data.items():
            setattr(existing, field, value)
        db.commit()
        db.refresh(existing)
        return existing

    db.refresh(profile)
    return profile
