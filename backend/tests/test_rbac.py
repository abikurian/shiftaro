import asyncio
import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from sqlalchemy import select, text
from sqlalchemy.orm import sessionmaker

from app.core.firebase import InvalidFirebaseTokenError
from app.database import engine, get_db
from app.main import app
from app.models.user import User, UserRole
from scripts.create_firebase_admin import (
    FirebaseAdminProvisioningError,
    provision_firebase_admin,
)
from tests.helpers import asgi_request


class TestRBAC(unittest.TestCase):
    ADMIN_UID = "fb-rbac-admin-uid-001"
    ADMIN_EMAIL = "rbac.admin.test@example.com"
    WORKER_UID = "fb-rbac-worker-uid-002"
    WORKER_EMAIL = "rbac.worker.test@example.com"
    EMPLOYER_UID = "fb-rbac-employer-uid-003"
    EMPLOYER_EMAIL = "rbac.employer.test@example.com"
    MOCK_HEADERS = {"Authorization": "Bearer mock-firebase-token"}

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

    def _fb_user(
        self,
        email: str,
        email_verified: bool = True,
        disabled: bool = False,
    ) -> SimpleNamespace:
        return SimpleNamespace(
            email=email,
            email_verified=email_verified,
            disabled=disabled,
        )

    def _onboard(self, uid: str, email: str, role: str) -> dict:
        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(uid, email),
        ):
            status_code, data = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": role},
                headers=self.MOCK_HEADERS,
            )
        self.assertEqual(status_code, 201, data)
        assert isinstance(data, dict)
        return data

    def _provision_admin(
        self, uid: str = ADMIN_UID, email: str = ADMIN_EMAIL
    ) -> User:
        with (
            patch("scripts.create_firebase_admin.get_firebase_app", return_value=object()),
            patch(
                "scripts.create_firebase_admin.auth.get_user",
                return_value=self._fb_user(email),
            ),
            self.SessionLocal() as db,
        ):
            return provision_firebase_admin(db, uid)

    def test_firebase_admin_can_list_users_with_pagination_and_safe_fields(self) -> None:
        self._provision_admin()
        self._onboard(self.WORKER_UID, self.WORKER_EMAIL, "worker")
        self._onboard(self.EMPLOYER_UID, self.EMPLOYER_EMAIL, "employer")

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.ADMIN_UID, self.ADMIN_EMAIL),
        ):
            status_code, page = self._request(
                "GET", "/admin/users", headers=self.MOCK_HEADERS
            )
            self.assertEqual(status_code, 200, page)
            assert isinstance(page, list)
            self.assertGreaterEqual(len(page), 3)

            serialized = json.dumps(page)
            self.assertNotIn("hashed_password", serialized)
            self.assertNotIn("refresh_token", serialized)
            self.assertNotIn("access_token", serialized)

            code, limited = self._request(
                "GET",
                "/admin/users",
                headers=self.MOCK_HEADERS,
                query_string="limit=2&offset=0",
            )
            self.assertEqual(code, 200)
            assert isinstance(limited, list)
            self.assertEqual(len(limited), 2)

            code, over_limit = self._request(
                "GET",
                "/admin/users",
                headers=self.MOCK_HEADERS,
                query_string="limit=101&offset=0",
            )
            self.assertEqual(code, 422, over_limit)

    def test_worker_and_employer_denied_403(self) -> None:
        self._onboard(self.WORKER_UID, self.WORKER_EMAIL, "worker")
        self._onboard(self.EMPLOYER_UID, self.EMPLOYER_EMAIL, "employer")

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.WORKER_UID, self.WORKER_EMAIL),
        ):
            s_worker, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_worker, 403)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.EMPLOYER_UID, self.EMPLOYER_EMAIL),
        ):
            s_employer, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_employer, 403)

    def test_unauthenticated_and_invalid_token_denied_401(self) -> None:
        s_missing, _ = self._request("GET", "/admin/users")
        self.assertEqual(s_missing, 401)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            side_effect=InvalidFirebaseTokenError("invalid"),
        ):
            s_invalid, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_invalid, 401)

    def test_legacy_hs256_jwt_cannot_access_admin_endpoint(self) -> None:
        admin = self._provision_admin()
        now = datetime.now(timezone.utc)
        legacy_token = jwt.encode(
            {
                "sub": str(admin.id),
                "role": UserRole.ADMIN.value,
                "type": "access",
                "iat": now,
                "exp": now + timedelta(minutes=15),
            },
            "legacy-dummy-secret-not-used-by-firebase",
            algorithm="HS256",
        )
        status_code, _ = self._request(
            "GET",
            "/admin/users",
            headers={"Authorization": f"Bearer {legacy_token}"},
        )
        self.assertEqual(status_code, 401)

    def test_inactive_admin_and_unonboarded_user_rejected(self) -> None:
        admin = self._provision_admin()
        with self.SessionLocal() as db:
            db_admin = db.scalar(select(User).where(User.id == admin.id))
            assert db_admin is not None
            db_admin.is_active = False
            db.commit()

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.ADMIN_UID, self.ADMIN_EMAIL),
        ):
            s_inactive, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_inactive, 403)

        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims("fb-unonboarded-uid", "new@example.com"),
        ):
            s_unonboarded, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_unonboarded, 403)

    def test_public_admin_onboarding_prohibited(self) -> None:
        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=self._claims(self.ADMIN_UID, self.ADMIN_EMAIL),
        ):
            s_fb, _ = self._request(
                "POST",
                "/auth/firebase/onboard",
                body={"role": "admin"},
                headers=self.MOCK_HEADERS,
            )
        self.assertEqual(s_fb, 422)

    def test_database_role_overrides_token_claim(self) -> None:
        self._onboard(self.WORKER_UID, self.WORKER_EMAIL, "worker")
        spoofed_claims = {
            "uid": self.WORKER_UID,
            "email": self.WORKER_EMAIL,
            "email_verified": True,
            "role": UserRole.ADMIN.value,
        }
        with patch(
            "app.core.firebase_auth.verify_firebase_id_token",
            return_value=spoofed_claims,
        ):
            s_spoofed, _ = self._request("GET", "/admin/users", headers=self.MOCK_HEADERS)
        self.assertEqual(s_spoofed, 403)

    def test_firebase_admin_provisioning_safety(self) -> None:
        admin = self._provision_admin()
        self.assertEqual(admin.firebase_uid, self.ADMIN_UID)
        self.assertEqual(admin.email, self.ADMIN_EMAIL)
        self.assertEqual(admin.role, UserRole.ADMIN.value)
        self.assertIsNotNone(admin.email_verified_at)

        with (
            patch("scripts.create_firebase_admin.get_firebase_app", return_value=object()),
            patch(
                "scripts.create_firebase_admin.auth.get_user",
                return_value=self._fb_user(self.ADMIN_EMAIL),
            ),
            self.SessionLocal() as db,
            self.assertRaises(FirebaseAdminProvisioningError),
        ):
            provision_firebase_admin(db, self.ADMIN_UID)

        self._onboard(self.WORKER_UID, self.WORKER_EMAIL, "worker")
        with (
            patch("scripts.create_firebase_admin.get_firebase_app", return_value=object()),
            patch(
                "scripts.create_firebase_admin.auth.get_user",
                return_value=self._fb_user(self.WORKER_EMAIL),
            ),
            self.SessionLocal() as db,
            self.assertRaises(FirebaseAdminProvisioningError),
        ):
            provision_firebase_admin(db, "fb-other-uid-999")
        with self.SessionLocal() as db:
            worker = db.scalar(select(User).where(User.email == self.WORKER_EMAIL))
            assert worker is not None
            self.assertEqual(worker.role, UserRole.WORKER.value)

        with (
            patch("scripts.create_firebase_admin.get_firebase_app", return_value=object()),
            patch(
                "scripts.create_firebase_admin.auth.get_user",
                return_value=self._fb_user("unverified@example.com", email_verified=False),
            ),
            self.SessionLocal() as db,
            self.assertRaises(FirebaseAdminProvisioningError),
        ):
            provision_firebase_admin(db, "fb-unverified-uid")

        with (
            patch("scripts.create_firebase_admin.get_firebase_app", return_value=object()),
            patch(
                "scripts.create_firebase_admin.auth.get_user",
                return_value=self._fb_user("disabled@example.com", disabled=True),
            ),
            self.SessionLocal() as db,
            self.assertRaises(FirebaseAdminProvisioningError),
        ):
            provision_firebase_admin(db, "fb-disabled-uid")

    def test_no_persisted_rbac_test_rows(self) -> None:
        with engine.connect() as verify_conn:
            count = verify_conn.execute(
                text("SELECT count(*) FROM users WHERE email IN (:a, :w, :e)"),
                {
                    "a": self.ADMIN_EMAIL,
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
