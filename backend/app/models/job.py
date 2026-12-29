from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Job(Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("shift_end > shift_start", name="ck_jobs_shift_order"),
        CheckConstraint("wage_per_shift > 0", name="ck_jobs_positive_wage"),
        CheckConstraint("vacancies > 0", name="ck_jobs_positive_vacancies"),
        CheckConstraint("minimum_experience_months >= 0", name="ck_jobs_experience"),
        CheckConstraint("status IN ('open', 'closed', 'cancelled')", name="ck_jobs_status"),
        Index("ix_jobs_employer_created_id", "employer_id", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    employer_id: Mapped[UUID] = mapped_column(ForeignKey("employer_profiles.user_id"))
    title: Mapped[str] = mapped_column(String(150))
    category: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(String(5000))
    district: Mapped[str] = mapped_column(String(80))
    locality: Mapped[str] = mapped_column(String(120))
    venue: Mapped[str | None] = mapped_column(String(200))
    shift_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    shift_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    wage_per_shift: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    vacancies: Mapped[int]
    required_skills: Mapped[list[str]] = mapped_column(ARRAY(String(50)), default=list)
    minimum_experience_months: Mapped[int] = mapped_column(server_default="0")
    status: Mapped[str] = mapped_column(String(12), server_default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
