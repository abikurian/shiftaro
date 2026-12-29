import asyncio
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import delete, select, text
from sqlalchemy.orm import sessionmaker

from app.database import engine, get_db
from app.main import app
from app.models.employer_profile import EmployerProfile
from app.models.job import Job
from app.models.job_application import JobApplication
from app.models.user import User, UserRole
from app.models.worker_profile import WorkerProfile
from app.schemas.application import ApplicationStatusRequest
from app.services.application_service import update_application_status
from tests.helpers import asgi_request


class TestJobApplications(unittest.TestCase):
    HEADERS = {"Authorization": "Bearer mock-firebase-token"}
    EMP1_EMAIL = "app.emp1.test@example.com"
    EMP2_EMAIL = "app.emp2.test@example.com"
    W1_EMAIL = "app.w1.test@example.com"
    W2_EMAIL = "app.w2.test@example.com"
    NO_PROF_EMAIL = "app.noprof.test@example.com"
    JUNIOR_EMAIL = "app.junior.test@example.com"
    CONC_PREFIX = "app.conc."

    def setUp(self) -> None:
        self.connection = engine.connect()
        self.outer_tx = self.connection.begin()
        self.SessionLocal = sessionmaker(
            bind=self.connection,
            autocommit=False,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        )

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        now = datetime.now(timezone.utc)
        self.future_start = now + timedelta(days=5)
        self.future_end = now + timedelta(days=5, hours=6)

        with self.SessionLocal() as db:
            emp1 = User(
                firebase_uid="fb-app-emp1", email=self.EMP1_EMAIL, role=UserRole.EMPLOYER.value, is_active=True
            )
            emp2 = User(
                firebase_uid="fb-app-emp2", email=self.EMP2_EMAIL, role=UserRole.EMPLOYER.value, is_active=True
            )
            w1 = User(
                firebase_uid="fb-app-w1", email=self.W1_EMAIL, role=UserRole.WORKER.value, is_active=True
            )
            w2 = User(
                firebase_uid="fb-app-w2", email=self.W2_EMAIL, role=UserRole.WORKER.value, is_active=True
            )
            w_no_prof = User(
                firebase_uid="fb-app-noprof", email=self.NO_PROF_EMAIL, role=UserRole.WORKER.value, is_active=True
            )
            w_junior = User(
                firebase_uid="fb-app-junior", email=self.JUNIOR_EMAIL, role=UserRole.WORKER.value, is_active=True
            )
            db.add_all([emp1, emp2, w1, w2, w_no_prof, w_junior])
            db.flush()

            db.add_all(
                [
                    EmployerProfile(
                        user_id=emp1.id,
                        business_name="Harbor Events",
                        contact_person="Ravi",
                        phone="+919800000001",
                        business_category="Events",
                        district="Ernakulam",
                        locality="Kochi",
                    ),
                    EmployerProfile(
                        user_id=emp2.id,
                        business_name="Other Events",
                        contact_person="Maya",
                        phone="+919800000002",
                        business_category="Events",
                        district="Kozhikode",
                        locality="Calicut",
                    ),
                    WorkerProfile(
                        user_id=w1.id,
                        full_name="Worker One",
                        phone="+919900000001",
                        district="Ernakulam",
                        locality="Kakkanad",
                        skills=["unrelated skill"],
                        experience_months=24,
                        bio="Experienced crew member.",
                    ),
                    WorkerProfile(
                        user_id=w2.id,
                        full_name="Worker Two",
                        phone="+919900000002",
                        district="Ernakulam",
                        locality="Aluva",
                        skills=["catering"],
                        experience_months=18,
                    ),
                    WorkerProfile(
                        user_id=w_junior.id,
                        full_name="Junior Worker",
                        district="Ernakulam",
                        locality="Edappally",
                        skills=["catering"],
                        experience_months=2,
                    ),
                ]
            )
            db.flush()

            job = Job(
                id=uuid4(),
                employer_id=emp1.id,
                title="Banquet Servers",
                category="catering",
                description="Serve evening banquet.",
                district="Ernakulam",
                locality="Kochi",
                shift_start=self.future_start,
                shift_end=self.future_end,
                wage_per_shift=Decimal("1500.00"),
                vacancies=1,
                required_skills=["catering"],
                minimum_experience_months=6,
                status="open",
            )
            db.add(job)
            db.commit()

            self.job_id = str(job.id)
            self.w1_id = str(w1.id)
            self.w2_id = str(w2.id)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.outer_tx.rollback()
        self.connection.close()

    def _as_user(self, uid: str, email: str):
        return patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value={"uid": uid, "email": email, "email_verified": True},
        )

    def _req(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        return asyncio.run(asgi_request(method, path, body=body, headers=self.HEADERS))

    def _apply(self, uid: str, email: str, message: str = "Ready to work.") -> tuple[int, dict]:
        with self._as_user(uid, email):
            return self._req(
                "POST",
                f"/workers/jobs/{self.job_id}/applications",
                body={"message": message},
            )

    def _job_edit_body(self) -> dict:
        return {
            "title": "Updated Title",
            "category": "catering",
            "description": "Updated description.",
            "district": "Ernakulam",
            "locality": "Kochi",
            "shift_start": self.future_start.isoformat(),
            "shift_end": self.future_end.isoformat(),
            "wage_per_shift": "1600.00",
            "vacancies": 2,
            "required_skills": ["catering"],
            "minimum_experience_months": 6,
        }

    def test_apply_skill_mismatch_allowed_duplicate_and_profile_rules(self) -> None:
        # Missing worker profile -> 409
        s_np, _ = self._apply("fb-app-noprof", self.NO_PROF_EMAIL)
        self.assertEqual(s_np, 409)

        # Insufficient experience -> 422
        s_jr, _ = self._apply("fb-app-junior", self.JUNIOR_EMAIL)
        self.assertEqual(s_jr, 422)

        # Skill mismatch is NOT automatically rejected -> 201
        s_ok, app1 = self._apply("fb-app-w1", self.W1_EMAIL)
        self.assertEqual(s_ok, 201, app1)
        self.assertEqual(app1["status"], "pending")

        # Duplicate application -> 409
        s_dup, _ = self._apply("fb-app-w1", self.W1_EMAIL)
        self.assertEqual(s_dup, 409)

        # Job detail edits blocked once applications exist -> 409
        with self._as_user("fb-app-emp1", self.EMP1_EMAIL):
            s_edit, _ = self._req(
                "PUT",
                f"/employers/me/jobs/{self.job_id}",
                body=self._job_edit_body(),
            )
            self.assertEqual(s_edit, 409)

    def test_employer_listing_privacy_ownership_and_vacancy_enforcement(self) -> None:
        _, app1 = self._apply("fb-app-w1", self.W1_EMAIL)
        _, app2 = self._apply("fb-app-w2", self.W2_EMAIL)

        # Other employer cannot list or decide applications -> 404
        with self._as_user("fb-app-emp2", self.EMP2_EMAIL):
            s_other_list, _ = self._req(
                "GET", f"/employers/me/jobs/{self.job_id}/applications"
            )
            s_other_dec, _ = self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/applications/{app1['id']}/status",
                body={"status": "accepted"},
            )
            self.assertEqual(s_other_list, 404)
            self.assertEqual(s_other_dec, 404)

        # Owning employer sees safe applicant summary (no email, phone, firebase_uid)
        with self._as_user("fb-app-emp1", self.EMP1_EMAIL):
            s_list, listed = self._req(
                "GET", f"/employers/me/jobs/{self.job_id}/applications"
            )
            self.assertEqual(s_list, 200, listed)
            serialized = json.dumps(listed)
            self.assertNotIn(self.W1_EMAIL, serialized)
            self.assertNotIn("+919900000001", serialized)
            self.assertNotIn("fb-app-w1", serialized)

            # Accept first worker (vacancies=1)
            s_acc1, d1 = self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/applications/{app1['id']}/status",
                body={"status": "accepted"},
            )
            self.assertEqual(s_acc1, 200, d1)
            self.assertEqual(d1["status"], "accepted")

            # Cannot accept second worker (no vacancies remaining) -> 409
            s_acc2, _ = self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/applications/{app2['id']}/status",
                body={"status": "accepted"},
            )
            self.assertEqual(s_acc2, 409)

            # Cannot change already accepted application -> 409
            s_re, _ = self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/applications/{app1['id']}/status",
                body={"status": "rejected"},
            )
            self.assertEqual(s_re, 409)

        # Fully booked job excluded from worker discovery -> absent from list & 404 on detail
        with self._as_user("fb-app-w1", self.W1_EMAIL):
            s_disc, disc = self._req("GET", "/workers/jobs")
            self.assertEqual(s_disc, 200)
            self.assertNotIn(self.job_id, {i["id"] for i in disc["items"]})
            s_det, _ = self._req("GET", f"/workers/jobs/{self.job_id}")
            self.assertEqual(s_det, 404)

    def test_worker_withdrawal_permissions(self) -> None:
        _, app1 = self._apply("fb-app-w1", self.W1_EMAIL)

        # Another worker cannot withdraw app1 -> 404
        with self._as_user("fb-app-w2", self.W2_EMAIL):
            s_other, _ = self._req(
                "POST", f"/workers/me/applications/{app1['id']}/withdraw"
            )
            self.assertEqual(s_other, 404)

        # Owner can withdraw pending application
        with self._as_user("fb-app-w1", self.W1_EMAIL):
            s_ok, withdrawn = self._req(
                "POST", f"/workers/me/applications/{app1['id']}/withdraw"
            )
            self.assertEqual(s_ok, 200, withdrawn)
            self.assertEqual(withdrawn["status"], "withdrawn")

            # Cannot withdraw again -> 409
            s_again, _ = self._req(
                "POST", f"/workers/me/applications/{app1['id']}/withdraw"
            )
            self.assertEqual(s_again, 409)

            # Worker listing shows withdrawn application
            s_list, listed = self._req("GET", "/workers/me/applications")
            self.assertEqual(s_list, 200)
            self.assertEqual(listed["items"][0]["status"], "withdrawn")

    def test_close_and_cancel_cascade_application_statuses(self) -> None:
        _, app1 = self._apply("fb-app-w1", self.W1_EMAIL)
        _, app2 = self._apply("fb-app-w2", self.W2_EMAIL)

        # Accept app1, keep app2 pending, then CLOSE job -> app1 preserved, app2 rejected
        with self._as_user("fb-app-emp1", self.EMP1_EMAIL):
            self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/applications/{app1['id']}/status",
                body={"status": "accepted"},
            )
            s_close, _ = self._req(
                "PATCH",
                f"/employers/me/jobs/{self.job_id}/status",
                body={"status": "closed"},
            )
            self.assertEqual(s_close, 200)

        with self.SessionLocal() as db:
            a1 = db.scalar(select(JobApplication).where(JobApplication.id == app1["id"]))
            a2 = db.scalar(select(JobApplication).where(JobApplication.id == app2["id"]))
            assert a1 is not None and a2 is not None
            self.assertEqual(a1.status, "accepted")
            self.assertEqual(a2.status, "rejected")

        # Create a second open job to verify CANCEL marks both pending and accepted as cancelled
        with self.SessionLocal() as db:
            emp1 = db.scalar(select(User).where(User.email == self.EMP1_EMAIL))
            assert emp1 is not None
            job2 = Job(
                id=uuid4(),
                employer_id=emp1.id,
                title="Cancel Test Job",
                category="catering",
                description="Test cancel cascade.",
                district="Ernakulam",
                locality="Kochi",
                shift_start=self.future_start,
                shift_end=self.future_end,
                wage_per_shift=Decimal("1000.00"),
                vacancies=2,
                required_skills=[],
                minimum_experience_months=0,
                status="open",
            )
            db.add(job2)
            db.flush()
            c_app1 = JobApplication(job_id=job2.id, worker_id=self.w1_id, status="accepted")
            c_app2 = JobApplication(job_id=job2.id, worker_id=self.w2_id, status="pending")
            db.add_all([c_app1, c_app2])
            db.commit()
            job2_id, ca1_id, ca2_id = str(job2.id), str(c_app1.id), str(c_app2.id)

        with self._as_user("fb-app-emp1", self.EMP1_EMAIL):
            s_cancel, _ = self._req(
                "PATCH",
                f"/employers/me/jobs/{job2_id}/status",
                body={"status": "cancelled"},
            )
            self.assertEqual(s_cancel, 200)

        with self.SessionLocal() as db:
            ca1 = db.scalar(select(JobApplication).where(JobApplication.id == ca1_id))
            ca2 = db.scalar(select(JobApplication).where(JobApplication.id == ca2_id))
            assert ca1 is not None and ca2 is not None
            self.assertEqual(ca1.status, "cancelled")
            self.assertEqual(ca2.status, "cancelled")

    def test_concurrent_acceptance_respects_vacancy_limit(self) -> None:
        RealSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
        created_user_ids: list = []
        created_job_id = None
        try:
            now = datetime.now(timezone.utc)
            with RealSession() as db:
                emp = User(
                    firebase_uid="fb-conc-emp",
                    email=f"{self.CONC_PREFIX}emp@example.com",
                    role=UserRole.EMPLOYER.value,
                    is_active=True,
                )
                w1 = User(
                    firebase_uid="fb-conc-w1",
                    email=f"{self.CONC_PREFIX}w1@example.com",
                    role=UserRole.WORKER.value,
                    is_active=True,
                )
                w2 = User(
                    firebase_uid="fb-conc-w2",
                    email=f"{self.CONC_PREFIX}w2@example.com",
                    role=UserRole.WORKER.value,
                    is_active=True,
                )
                db.add_all([emp, w1, w2])
                db.flush()
                created_user_ids = [emp.id, w1.id, w2.id]
                db.add_all(
                    [
                        EmployerProfile(
                            user_id=emp.id,
                            business_name="Conc Co",
                            contact_person="Lead",
                            phone="+919800000099",
                            business_category="Events",
                            district="Ernakulam",
                            locality="Kochi",
                        ),
                        WorkerProfile(
                            user_id=w1.id,
                            full_name="Conc W1",
                            district="Ernakulam",
                            locality="Kochi",
                            skills=[],
                            experience_months=12,
                        ),
                        WorkerProfile(
                            user_id=w2.id,
                            full_name="Conc W2",
                            district="Ernakulam",
                            locality="Kochi",
                            skills=[],
                            experience_months=12,
                        ),
                    ]
                )
                db.flush()
                job = Job(
                    id=uuid4(),
                    employer_id=emp.id,
                    title="One Slot Job",
                    category="hospitality",
                    description="Only one vacancy.",
                    district="Ernakulam",
                    locality="Kochi",
                    shift_start=now + timedelta(days=5),
                    shift_end=now + timedelta(days=5, hours=4),
                    wage_per_shift=Decimal("1000.00"),
                    vacancies=1,
                    required_skills=[],
                    minimum_experience_months=0,
                    status="open",
                )
                db.add(job)
                db.flush()
                a1 = JobApplication(job_id=job.id, worker_id=w1.id, status="pending")
                a2 = JobApplication(job_id=job.id, worker_id=w2.id, status="pending")
                db.add_all([a1, a2])
                db.commit()
                emp_id, job_id, a1_id, a2_id = emp.id, job.id, a1.id, a2.id
                created_job_id = job.id

            barrier = Barrier(2)

            def accept(app_id):
                with RealSession() as db:
                    barrier.wait(timeout=5)
                    try:
                        update_application_status(
                            db,
                            emp_id,
                            job_id,
                            app_id,
                            ApplicationStatusRequest(status="accepted"),
                        )
                        return "accepted"
                    except HTTPException as exc:
                        return f"http_{exc.status_code}"

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = sorted(
                    f.result(timeout=10)
                    for f in (pool.submit(accept, a1_id), pool.submit(accept, a2_id))
                )
            self.assertEqual(results, ["accepted", "http_409"], results)
        finally:
            if created_job_id is not None:
                with RealSession() as db:
                    db.execute(delete(Job).where(Job.id == created_job_id))
                    db.commit()
            if created_user_ids:
                with RealSession() as db:
                    db.execute(delete(User).where(User.id.in_(created_user_ids)))
                    db.commit()

    def test_no_persisted_application_test_rows(self) -> None:
        with engine.connect() as conn:
            count = conn.execute(
                text("SELECT count(*) FROM users WHERE email LIKE 'app.%@example.com'")
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
