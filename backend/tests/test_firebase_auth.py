import asyncio
import json
import unittest
from unittest.mock import patch

from sqlalchemy import func, select, text
from sqlalchemy.orm import sessionmaker

from app.core.firebase import (
    FIREBASE_CLOCK_SKEW_SECONDS,
    FirebaseServiceUnavailableError,
    InvalidFirebaseTokenError,
    verify_firebase_id_token,
)
from app.database import engine, get_db
from app.main import app
from app.models.user import User, UserRole
from tests.helpers import asgi_request


class TestFirebaseAuth(unittest.TestCase):
    WORKER_UID = "fb-uid-worker-test-001"
    WORKER_EMAIL = "fb.worker.test@example.com"
    EMPLOYER_UID = "fb-uid-employer-test-002"
    EMPLOYER_EMAIL = "fb.employer.test@example.com"
    EXISTING_EMAIL = "fb.existing.test@example.com"
    AUTH_HEADERS = {"Authorization": "Bearer mock-firebase-id-token"}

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

    def tearDown(self) -> None:
        app.dependency_overrides.clear()
        self.outer_tx.rollback()
        self.connection.close()

    def _request(self, *args, **kwargs) -> tuple[int, dict | list]:
        return asyncio.run(asgi_request(*args, **kwargs))

    def _claims(self, uid: str, email: str, verified: bool = True) -> dict:
        return {"uid": uid, "email": email, "email_verified": verified}

    def test_worker_and_employer_onboarding(self) -> None:
        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(
                self.WORKER_UID, f"  {self.WORKER_EMAIL.upper()}  "
            ),
        ):
            s, worker = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s, 201, worker)
        assert isinstance(worker, dict)
        self.assertEqual(worker["email"], self.WORKER_EMAIL)
        self.assertEqual(worker["role"], "worker")
        self.assertTrue(worker["is_active"])
        self.assertIsNotNone(worker["email_verified_at"])
        self.assertNotIn("hashed_password", worker)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.EMPLOYER_UID, self.EMPLOYER_EMAIL),
        ):
            s_emp, employer = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "employer"},
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s_emp, 201, employer)
        assert isinstance(employer, dict)
        self.assertEqual(employer["role"], "employer")

    def test_duplicate_onboarding_idempotent_no_role_change(self) -> None:
        claims = self._claims(self.WORKER_UID, self.WORKER_EMAIL)
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            s1, first = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
            s2, second = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "employer"},
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s1, 201)
        self.assertEqual(s2, 200)
        assert isinstance(first, dict) and isinstance(second, dict)
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(second["role"], UserRole.WORKER.value)

        with self.SessionLocal() as db:
            count = db.scalar(
                select(func.count())
                .select_from(User)
                .where(User.firebase_uid == self.WORKER_UID)
            )
            self.assertEqual(count, 1)

    def test_admin_and_extra_fields_rejected(self) -> None:
        claims = self._claims(self.WORKER_UID, self.WORKER_EMAIL)
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            s_admin, _ = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "admin"},
                headers=self.AUTH_HEADERS,
            )
            self.assertEqual(s_admin, 422)

            for bad_body in (
                {"role": "worker", "password": "SomePassword123!"},
                {"role": "worker", "firebase_uid": "spoofed-uid"},
                {"role": "worker", "email": "spoofed@example.com"},
            ):
                s_extra, data = self._request(
                    "POST",
                    "/auth/firebase/onboard",
                    body=bad_body,
                    headers=self.AUTH_HEADERS,
                )
                self.assertEqual(s_extra, 422, bad_body)
                if "password" in bad_body:
                    self.assertNotIn(bad_body["password"], json.dumps(data))

    def test_unverified_email_rejected_403(self) -> None:
        claims = self._claims(self.WORKER_UID, self.WORKER_EMAIL, verified=False)
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            s_onboard, _ = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
            s_me, _ = self._request(
                "GET",
                "/auth/firebase/me",
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s_onboard, 403)
        self.assertEqual(s_me, 403)

    def test_invalid_token_401_and_outage_503(self) -> None:
        s_missing, _ = self._request("GET", "/auth/firebase/me")
        self.assertEqual(s_missing, 401)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            side_effect=InvalidFirebaseTokenError("invalid"),
        ):
            s_invalid, _ = self._request(
                "GET",
                "/auth/firebase/me",
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s_invalid, 401)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            side_effect=FirebaseServiceUnavailableError("outage"),
        ):
            s_outage, _ = self._request(
                "GET",
                "/auth/firebase/me",
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s_outage, 503)

    def test_existing_email_conflict_409_no_auto_link(self) -> None:
        with self.SessionLocal() as db:
            existing_user = User(
                firebase_uid=None,
                email=self.EXISTING_EMAIL,
                role=UserRole.WORKER.value,
                is_active=True,
                email_verified_at=None,
            )
            db.add(existing_user)
            db.commit()

        claims = self._claims("fb-uid-conflict-003", self.EXISTING_EMAIL)
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            s_onboard, _ = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
        self.assertEqual(s_onboard, 409)

        with self.SessionLocal() as db:
            row = db.scalar(select(User).where(User.email == self.EXISTING_EMAIL))
            assert row is not None
            self.assertIsNone(row.firebase_uid)

    def test_firebase_me_and_inactive_account(self) -> None:
        claims = self._claims(self.WORKER_UID, self.WORKER_EMAIL)
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            s_missing, _ = self._request(
                "GET", "/auth/firebase/me", headers=self.AUTH_HEADERS
            )
            self.assertEqual(s_missing, 404)

            s_onboard, created = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
            self.assertEqual(s_onboard, 201)
            assert isinstance(created, dict)

            s_me, me = self._request(
                "GET", "/auth/firebase/me", headers=self.AUTH_HEADERS
            )
            self.assertEqual(s_me, 200)
            assert isinstance(me, dict)
            self.assertEqual(me["id"], created["id"])
            self.assertEqual(me["email"], self.WORKER_EMAIL)
            self.assertNotIn("hashed_password", me)

            with self.SessionLocal() as db:
                db_user = db.scalar(
                    select(User).where(User.firebase_uid == self.WORKER_UID)
                )
                assert db_user is not None
                db_user.is_active = False
                db.commit()

            s_me_inactive, _ = self._request(
                "GET", "/auth/firebase/me", headers=self.AUTH_HEADERS
            )
            s_onboard_inactive, _ = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "worker"},
                headers=self.AUTH_HEADERS,
            )
            self.assertEqual(s_me_inactive, 403)
            self.assertEqual(s_onboard_inactive, 403)

    def test_verify_firebase_id_token_checks_revocation_and_clock_skew(self) -> None:
        fake_app = object()
        expected = {
            "uid": "test-uid",
            "email": "test@example.com",
            "email_verified": True,
        }
        with (
            patch("app.core.firebase.get_firebase_app", return_value=fake_app),
            patch(
                "app.core.firebase.auth.verify_id_token", return_value=expected
            ) as mock_verify,
        ):
            result = verify_firebase_id_token("mock-id-token")

        self.assertEqual(result, expected)
        mock_verify.assert_called_once_with(
            "mock-id-token",
            app=fake_app,
            check_revoked=True,
            clock_skew_seconds=FIREBASE_CLOCK_SKEW_SECONDS,
        )

    def test_no_persisted_firebase_test_rows(self) -> None:
        with engine.connect() as verify_conn:
            count = verify_conn.execute(
                text("SELECT count(*) FROM users WHERE email IN (:w, :e, :x)"),
                {
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                    "x": self.EXISTING_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
