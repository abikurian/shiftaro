import asyncio
import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import urlencode
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.database import engine, get_db
from app.main import app
from app.models.employer_profile import EmployerProfile
from app.models.job import Job
from app.models.user import User, UserRole
from app.services.job_service import IST
from tests.helpers import asgi_request


class TestWorkerJobDiscovery(unittest.TestCase):
    WORKER_UID = "fb-wj-worker-001"
    WORKER_EMAIL = "wj.worker.test@example.com"
    EMPLOYER_UID = "fb-wj-employer-002"
    EMPLOYER_EMAIL = "wj.employer.test@example.com"
    ADMIN_UID = "fb-wj-admin-003"
    ADMIN_EMAIL = "wj.admin.test@example.com"
    HEADERS = {"Authorization": "Bearer mock-firebase-token"}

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
        self.future_ist_date = (now + timedelta(days=5)).astimezone(IST).date()
        ist_morning = datetime(
            self.future_ist_date.year,
            self.future_ist_date.month,
            self.future_ist_date.day,
            10,
            0,
            tzinfo=IST,
        ).astimezone(timezone.utc)

        with self.SessionLocal() as db:
            worker = User(
                firebase_uid=self.WORKER_UID,
                email=self.WORKER_EMAIL,
                role=UserRole.WORKER.value,
                is_active=True,
            )
            employer = User(
                firebase_uid=self.EMPLOYER_UID,
                email=self.EMPLOYER_EMAIL,
                role=UserRole.EMPLOYER.value,
                is_active=True,
            )
            admin = User(
                firebase_uid=self.ADMIN_UID,
                email=self.ADMIN_EMAIL,
                role=UserRole.ADMIN.value,
                is_active=True,
            )
            db.add_all([worker, employer, admin])
            db.flush()

            db.add(
                EmployerProfile(
                    user_id=employer.id,
                    business_name="Coastal Hospitality Co",
                    contact_person="Secret Contact",
                    phone="+919999888877",
                    business_category="Hospitality",
                    district="Ernakulam",
                    locality="Kakkanad",
                )
            )
            db.flush()

            self.job_soon = Job(
                id=uuid4(),
                employer_id=employer.id,
                title="Evening Buffet Servers",
                category="catering",
                description="Serve banquet guests with 100% professionalism.",
                district="Ernakulam",
                locality="Kakkanad",
                venue="Marine Hall",
                shift_start=ist_morning,
                shift_end=ist_morning + timedelta(hours=6),
                wage_per_shift=Decimal("1200.00"),
                vacancies=5,
                required_skills=["catering", "tray service"],
                minimum_experience_months=0,
                status="open",
                created_at=now - timedelta(hours=3),
            )
            self.job_high = Job(
                id=uuid4(),
                employer_id=employer.id,
                title="Wedding Lead Photographer",
                category="photography",
                description="Capture candid ceremony moments.",
                district="Kozhikode",
                locality="Beach Road",
                venue=None,
                shift_start=now + timedelta(days=10),
                shift_end=now + timedelta(days=10, hours=8),
                wage_per_shift=Decimal("3500.00"),
                vacancies=1,
                required_skills=["photography", "lighting"],
                minimum_experience_months=12,
                status="open",
                created_at=now - timedelta(hours=1),
            )
            self.job_closed = Job(
                id=uuid4(),
                employer_id=employer.id,
                title="Closed Stage Helper",
                category="event_management",
                description="Already filled.",
                district="Ernakulam",
                locality="Edappally",
                shift_start=now + timedelta(days=4),
                shift_end=now + timedelta(days=4, hours=4),
                wage_per_shift=Decimal("900.00"),
                vacancies=2,
                required_skills=["rigging"],
                status="closed",
            )
            self.job_cancelled = Job(
                id=uuid4(),
                employer_id=employer.id,
                title="Cancelled Decor Crew",
                category="decoration",
                description="Event postponed.",
                district="Ernakulam",
                locality="Aluva",
                shift_start=now + timedelta(days=6),
                shift_end=now + timedelta(days=6, hours=5),
                wage_per_shift=Decimal("1000.00"),
                vacancies=2,
                required_skills=["floristry"],
                status="cancelled",
            )
            self.job_past = Job(
                id=uuid4(),
                employer_id=employer.id,
                title="Started Reception Shift",
                category="hospitality",
                description="Already started.",
                district="Ernakulam",
                locality="Kakkanad",
                shift_start=now - timedelta(hours=1),
                shift_end=now + timedelta(hours=3),
                wage_per_shift=Decimal("1100.00"),
                vacancies=1,
                required_skills=["front desk"],
                status="open",
            )
            db.add_all(
                [
                    self.job_soon,
                    self.job_high,
                    self.job_closed,
                    self.job_cancelled,
                    self.job_past,
                ]
            )
            db.commit()
            self.job_soon_id = str(self.job_soon.id)
            self.job_high_id = str(self.job_high.id)
            self.job_closed_id = str(self.job_closed.id)
            self.job_cancelled_id = str(self.job_cancelled.id)
            self.job_past_id = str(self.job_past.id)

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.outer_tx.rollback()
        self.connection.close()

    def _as_user(self, uid: str, email: str):
        return patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value={"uid": uid, "email": email, "email_verified": True},
        )

    def _get(self, path: str, **params) -> tuple[int, dict]:
        qs = urlencode(params) if params else ""
        return asyncio.run(asgi_request("GET", path, headers=self.HEADERS, query_string=qs))

    def test_lists_only_open_future_jobs_without_private_employer_fields(self) -> None:
        # Worker has NO completed profile yet — discovery must still succeed.
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            status_code, data = self._get("/workers/jobs")

        self.assertEqual(status_code, 200, data)
        ids = {item["id"] for item in data["items"]}
        self.assertIn(self.job_soon_id, ids)
        self.assertIn(self.job_high_id, ids)
        self.assertNotIn(self.job_closed_id, ids)
        self.assertNotIn(self.job_cancelled_id, ids)
        self.assertNotIn(self.job_past_id, ids)

        serialized = json.dumps(data)
        self.assertIn("Coastal Hospitality Co", serialized)
        self.assertNotIn("employer_id", serialized)
        self.assertNotIn("+919999888877", serialized)
        self.assertNotIn("Secret Contact", serialized)
        self.assertNotIn(self.EMPLOYER_UID, serialized)

    def test_keyword_skill_and_wildcard_escaping(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            # Skill match (case-insensitive)
            s1, d1 = self._get("/workers/jobs", search="TRAY SERVICE")
            self.assertEqual(s1, 200)
            self.assertEqual([i["id"] for i in d1["items"]], [self.job_soon_id])

            # Literal '%' wildcard must only match the job containing "100%"
            s2, d2 = self._get("/workers/jobs", search="100%")
            self.assertEqual(s2, 200)
            self.assertEqual([i["id"] for i in d2["items"]], [self.job_soon_id])

    def test_filters_category_location_wage_and_ist_date(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            s_cat, d_cat = self._get("/workers/jobs", category="photography")
            self.assertEqual(s_cat, 200)
            self.assertEqual([i["id"] for i in d_cat["items"]], [self.job_high_id])

            s_loc, d_loc = self._get(
                "/workers/jobs", district="ernakulam", locality="kakkanad"
            )
            self.assertEqual(s_loc, 200)
            loc_ids = {i["id"] for i in d_loc["items"]}
            self.assertIn(self.job_soon_id, loc_ids)
            self.assertNotIn(self.job_high_id, loc_ids)

            s_wage, d_wage = self._get("/workers/jobs", min_wage="2000", max_wage="4000")
            self.assertEqual(s_wage, 200)
            wage_ids = {i["id"] for i in d_wage["items"]}
            self.assertIn(self.job_high_id, wage_ids)
            self.assertNotIn(self.job_soon_id, wage_ids)

            s_bad_wage, _ = self._get("/workers/jobs", min_wage="3000", max_wage="1000")
            self.assertEqual(s_bad_wage, 422)

            s_date, d_date = self._get(
                "/workers/jobs", shift_date=self.future_ist_date.isoformat()
            )
            self.assertEqual(s_date, 200)
            self.assertEqual([i["id"] for i in d_date["items"]], [self.job_soon_id])

    def test_sorting_and_pagination(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            s_up, d_up = self._get("/workers/jobs", sort="upcoming", page=1, page_size=2)
            self.assertEqual(s_up, 200)
            self.assertEqual(d_up["items"][0]["id"], self.job_soon_id)

            s_hi, d_hi = self._get("/workers/jobs", sort="highest_wage", page_size=50)
            self.assertEqual(s_hi, 200)
            hi_ids = [i["id"] for i in d_hi["items"]]
            self.assertLess(hi_ids.index(self.job_high_id), hi_ids.index(self.job_soon_id))

            s_rec, d_rec = self._get("/workers/jobs", sort="recent", page_size=50)
            self.assertEqual(s_rec, 200)
            rec_ids = [i["id"] for i in d_rec["items"]]
            self.assertLess(rec_ids.index(self.job_high_id), rec_ids.index(self.job_soon_id))

            s_bad_page, _ = self._get("/workers/jobs", page_size=51)
            self.assertEqual(s_bad_page, 422)

    def test_job_detail_and_inaccessible_404(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            s_ok, detail = self._get(f"/workers/jobs/{self.job_soon_id}")
            self.assertEqual(s_ok, 200, detail)
            self.assertEqual(detail["employer_business_name"], "Coastal Hospitality Co")

            for hidden_id in (
                self.job_closed_id,
                self.job_cancelled_id,
                self.job_past_id,
                uuid4(),
            ):
                s_404, _ = self._get(f"/workers/jobs/{hidden_id}")
                self.assertEqual(s_404, 404)

    def test_rbac_worker_only(self) -> None:
        s_unauth, _ = asyncio.run(asgi_request("GET", "/workers/jobs"))
        self.assertEqual(s_unauth, 401)

        with self._as_user(self.EMPLOYER_UID, self.EMPLOYER_EMAIL):
            s_emp, _ = self._get("/workers/jobs")
            self.assertEqual(s_emp, 403)

        with self._as_user(self.ADMIN_UID, self.ADMIN_EMAIL):
            s_admin, _ = self._get("/workers/jobs")
            self.assertEqual(s_admin, 403)

    def test_no_persisted_worker_job_test_rows(self) -> None:
        with engine.connect() as conn:
            count = conn.execute(
                text("SELECT count(*) FROM users WHERE email IN (:w, :e, :a)"),
                {"w": self.WORKER_EMAIL, "e": self.EMPLOYER_EMAIL, "a": self.ADMIN_EMAIL},
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
