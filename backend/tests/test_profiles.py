import asyncio
import unittest
from unittest.mock import patch

from sqlalchemy import func, select, text
from sqlalchemy.orm import sessionmaker

from app.database import engine, get_db
from app.main import app
from app.models.employer_profile import EmployerProfile
from app.models.user import User, UserRole
from app.models.worker_profile import WorkerProfile
from tests.helpers import asgi_request


class TestProfiles(unittest.TestCase):
    WORKER_UID = "fb-prof-worker-001"
    WORKER_EMAIL = "prof.worker.test@example.com"
    EMPLOYER_UID = "fb-prof-employer-002"
    EMPLOYER_EMAIL = "prof.employer.test@example.com"
    ADMIN_UID = "fb-prof-admin-003"
    ADMIN_EMAIL = "prof.admin.test@example.com"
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

        with self.SessionLocal() as db:
            db.add_all(
                [
                    User(
                        firebase_uid=self.WORKER_UID,
                        email=self.WORKER_EMAIL,
                        role=UserRole.WORKER.value,
                        is_active=True,
                    ),
                    User(
                        firebase_uid=self.EMPLOYER_UID,
                        email=self.EMPLOYER_EMAIL,
                        role=UserRole.EMPLOYER.value,
                        is_active=True,
                    ),
                    User(
                        firebase_uid=self.ADMIN_UID,
                        email=self.ADMIN_EMAIL,
                        role=UserRole.ADMIN.value,
                        is_active=True,
                    ),
                ]
            )
            db.commit()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.outer_tx.rollback()
        self.connection.close()

    def _request(self, *args, **kwargs) -> tuple[int, dict | list]:
        return asyncio.run(asgi_request(*args, **kwargs))

    def _as_user(self, uid: str, email: str):
        return patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value={"uid": uid, "email": email, "email_verified": True},
        )

    def _worker_payload(self, **overrides) -> dict:
        base = {
            "full_name": "  Asha Nair  ",
            "phone": "  +919876543210  ",
            "district": "Ernakulam",
            "locality": "Kakkanad",
            "skills": ["  Catering ", "catering", "Event  Setup", "   "],
            "experience_months": 14,
            "bio": "Weekend hospitality and stage crew.",
        }
        base.update(overrides)
        return base

    def _employer_payload(self, **overrides) -> dict:
        base = {
            "business_name": "  Malabar Events  ",
            "contact_person": "Rohan Menon",
            "phone": "+919811122233",
            "business_category": "Event Management",
            "district": "Kozhikode",
            "locality": "Beach Road",
            "description": "Weddings and corporate gatherings.",
        }
        base.update(overrides)
        return base

    def test_worker_profile_missing_create_update_and_no_duplicates(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            s_missing, _ = self._request("GET", "/workers/me/profile", headers=self.HEADERS)
            self.assertEqual(s_missing, 404)

            s_create, created = self._request(
                "PUT",
                "/workers/me/profile",
                body=self._worker_payload(),
                headers=self.HEADERS,
            )
            self.assertEqual(s_create, 200, created)
            assert isinstance(created, dict)
            self.assertEqual(created["full_name"], "Asha Nair")
            self.assertEqual(created["phone"], "+919876543210")
            self.assertEqual(created["skills"], ["catering", "event setup"])
            self.assertEqual(created["experience_months"], 14)

            s_get, fetched = self._request("GET", "/workers/me/profile", headers=self.HEADERS)
            self.assertEqual(s_get, 200)
            assert isinstance(fetched, dict)
            self.assertEqual(fetched["user_id"], created["user_id"])

            s_update, updated = self._request(
                "PUT",
                "/workers/me/profile",
                body=self._worker_payload(full_name="Asha K. Nair", experience_months=18),
                headers=self.HEADERS,
            )
            self.assertEqual(s_update, 200, updated)
            assert isinstance(updated, dict)
            self.assertEqual(updated["full_name"], "Asha K. Nair")
            self.assertEqual(updated["experience_months"], 18)

            with self.SessionLocal() as db:
                count = db.scalar(
                    select(func.count())
                    .select_from(WorkerProfile)
                    .where(WorkerProfile.user_id == created["user_id"])
                )
                self.assertEqual(count, 1)

    def test_employer_profile_missing_create_update_and_no_duplicates(self) -> None:
        with self._as_user(self.EMPLOYER_UID, self.EMPLOYER_EMAIL):
            s_missing, _ = self._request("GET", "/employers/me/profile", headers=self.HEADERS)
            self.assertEqual(s_missing, 404)

            s_create, created = self._request(
                "PUT",
                "/employers/me/profile",
                body=self._employer_payload(),
                headers=self.HEADERS,
            )
            self.assertEqual(s_create, 200, created)
            assert isinstance(created, dict)
            self.assertEqual(created["business_name"], "Malabar Events")

            s_get, fetched = self._request("GET", "/employers/me/profile", headers=self.HEADERS)
            self.assertEqual(s_get, 200)
            assert isinstance(fetched, dict)
            self.assertEqual(fetched["user_id"], created["user_id"])

            s_update, updated = self._request(
                "PUT",
                "/employers/me/profile",
                body=self._employer_payload(business_name="Malabar Events LLP"),
                headers=self.HEADERS,
            )
            self.assertEqual(s_update, 200, updated)
            assert isinstance(updated, dict)
            self.assertEqual(updated["business_name"], "Malabar Events LLP")

            with self.SessionLocal() as db:
                count = db.scalar(
                    select(func.count())
                    .select_from(EmployerProfile)
                    .where(EmployerProfile.user_id == created["user_id"])
                )
                self.assertEqual(count, 1)

    def test_validation_and_forbidden_fields(self) -> None:
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            # Negative experience rejected
            s_neg, _ = self._request(
                "PUT",
                "/workers/me/profile",
                body=self._worker_payload(experience_months=-1),
                headers=self.HEADERS,
            )
            self.assertEqual(s_neg, 422)

            # user_id and role forbidden
            for field, val in (
                ("user_id", "00000000-0000-0000-0000-000000000000"),
                ("role", "admin"),
            ):
                s_extra, _ = self._request(
                    "PUT",
                    "/workers/me/profile",
                    body=self._worker_payload(**{field: val}),
                    headers=self.HEADERS,
                )
                self.assertEqual(s_extra, 422)

        with self._as_user(self.EMPLOYER_UID, self.EMPLOYER_EMAIL):
            s_extra, _ = self._request(
                "PUT",
                "/employers/me/profile",
                body=self._employer_payload(user_id="00000000-0000-0000-0000-000000000000"),
                headers=self.HEADERS,
            )
            self.assertEqual(s_extra, 422)

    def test_unauthorized_and_wrong_roles_rejected(self) -> None:
        # Unauthenticated -> 401
        for method, path in (
            ("GET", "/workers/me/profile"),
            ("PUT", "/workers/me/profile"),
            ("GET", "/employers/me/profile"),
            ("PUT", "/employers/me/profile"),
        ):
            s, _ = self._request(method, path)
            self.assertEqual(s, 401)

        # Worker cannot access employer profile -> 403
        with self._as_user(self.WORKER_UID, self.WORKER_EMAIL):
            s_get, _ = self._request("GET", "/employers/me/profile", headers=self.HEADERS)
            s_put, _ = self._request(
                "PUT",
                "/employers/me/profile",
                body=self._employer_payload(),
                headers=self.HEADERS,
            )
            self.assertEqual(s_get, 403)
            self.assertEqual(s_put, 403)

        # Employer cannot access worker profile -> 403
        with self._as_user(self.EMPLOYER_UID, self.EMPLOYER_EMAIL):
            s_get, _ = self._request("GET", "/workers/me/profile", headers=self.HEADERS)
            s_put, _ = self._request(
                "PUT",
                "/workers/me/profile",
                body=self._worker_payload(),
                headers=self.HEADERS,
            )
            self.assertEqual(s_get, 403)
            self.assertEqual(s_put, 403)

        # Admin cannot access worker/employer /me/profile endpoints -> 403
        with self._as_user(self.ADMIN_UID, self.ADMIN_EMAIL):
            s_w, _ = self._request("GET", "/workers/me/profile", headers=self.HEADERS)
            s_e, _ = self._request("GET", "/employers/me/profile", headers=self.HEADERS)
            self.assertEqual(s_w, 403)
            self.assertEqual(s_e, 403)

    def test_no_persisted_profile_test_rows(self) -> None:
        with engine.connect() as verify_conn:
            count = verify_conn.execute(
                text("SELECT count(*) FROM users WHERE email IN (:w, :e, :a)"),
                {
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                    "a": self.ADMIN_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
