import asyncio
import json
import os
import unittest
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token, verify_password
from app.database import engine, get_db
from app.main import app
from app.models.user import User, UserRole
from scripts.create_admin import AdminCreationError, create_admin_user
from tests.test_auth import asgi_request


class TestRBAC(unittest.TestCase):
    TEST_PASSWORD = "CorrectHorseBattery99!"
    ADMIN_EMAIL = "rbac.admin.test@example.com"
    WORKER_EMAIL = "rbac.worker.test@example.com"
    EMPLOYER_EMAIL = "rbac.employer.test@example.com"

    @classmethod
    def setUpClass(cls) -> None:
        cls._had_secret = "JWT_SECRET_KEY" in os.environ
        cls._original_secret = os.environ.get("JWT_SECRET_KEY")
        os.environ["JWT_SECRET_KEY"] = (
            "test-only-jwt-secret-key-do-not-use-in-production-0123456789"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._had_secret and cls._original_secret is not None:
            os.environ["JWT_SECRET_KEY"] = cls._original_secret
        else:
            os.environ.pop("JWT_SECRET_KEY", None)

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

    def _register_public(self, email: str, role: str) -> dict:
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": email, "password": self.TEST_PASSWORD, "role": role},
        )
        self.assertEqual(status_code, 201, data)
        assert isinstance(data, dict)
        return data

    def _create_admin(self, email: str = ADMIN_EMAIL) -> User:
        with self.SessionLocal() as db:
            admin = create_admin_user(db, email=email, password=self.TEST_PASSWORD)
            return admin

    def _bearer(self, user_id: UUID | str, role: str) -> dict[str, str]:
        uid = user_id if isinstance(user_id, UUID) else UUID(user_id)
        token, _ = create_access_token(uid, role)
        return {"Authorization": f"Bearer {token}"}

    def test_admin_can_list_users_with_pagination_and_safe_fields(self) -> None:
        admin = self._create_admin()
        self._register_public(self.WORKER_EMAIL, "worker")
        self._register_public(self.EMPLOYER_EMAIL, "employer")

        headers = self._bearer(admin.id, UserRole.ADMIN.value)

        # Page 1: limit=2, offset=0
        status_code, page1 = self._request(
            "GET",
            "/admin/users",
            headers=headers,
        )
        self.assertEqual(status_code, 200, page1)
        assert isinstance(page1, list)
        self.assertGreaterEqual(len(page1), 3)

        serialized = json.dumps(page1)
        self.assertNotIn("hashed_password", serialized)
        self.assertNotIn("refresh_token", serialized)
        self.assertNotIn("access_token", serialized)

        # Verify query pagination using direct route call via ASGI query string
        # Test invalid limit > 100 via ASGI scope query_string
        async def get_with_qs(qs: str) -> tuple[int, dict | list]:
            scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": "/admin/users",
                "raw_path": f"/admin/users?{qs}".encode(),
                "query_string": qs.encode(),
                "headers": [(b"authorization", headers["Authorization"].encode())],
                "server": ("testserver", 80),
            }
            async def receive():
                return {"type": "http.disconnect"}
            code = 0
            chunks: list[bytes] = []
            async def send(msg):
                nonlocal code
                if msg["type"] == "http.response.start":
                    code = msg["status"]
                elif msg["type"] == "http.response.body":
                    chunks.append(msg.get("body", b""))
            await app(scope, receive, send)
            return code, json.loads(b"".join(chunks).decode())

        code, limited = asyncio.run(get_with_qs("limit=2&offset=0"))
        self.assertEqual(code, 200)
        assert isinstance(limited, list)
        self.assertEqual(len(limited), 2)

        code, over_limit = asyncio.run(get_with_qs("limit=101&offset=0"))
        self.assertEqual(code, 422, over_limit)

    def test_worker_and_employer_denied_403(self) -> None:
        worker = self._register_public(self.WORKER_EMAIL, "worker")
        employer = self._register_public(self.EMPLOYER_EMAIL, "employer")

        s_worker, _ = self._request(
            "GET", "/admin/users", headers=self._bearer(worker["id"], "worker")
        )
        self.assertEqual(s_worker, 403)

        s_employer, _ = self._request(
            "GET", "/admin/users", headers=self._bearer(employer["id"], "employer")
        )
        self.assertEqual(s_employer, 403)

    def test_unauthenticated_denied_401(self) -> None:
        status_code, _ = self._request("GET", "/admin/users")
        self.assertEqual(status_code, 401)

    def test_inactive_admin_rejected_401(self) -> None:
        admin = self._create_admin()
        headers = self._bearer(admin.id, UserRole.ADMIN.value)

        with self.SessionLocal() as db:
            db_admin = db.scalar(select(User).where(User.id == admin.id))
            assert db_admin is not None
            db_admin.is_active = False
            db.commit()

        status_code, _ = self._request("GET", "/admin/users", headers=headers)
        self.assertEqual(status_code, 401)

    def test_public_admin_registration_prohibited(self) -> None:
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={
                "email": self.ADMIN_EMAIL,
                "password": self.TEST_PASSWORD,
                "role": "admin",
            },
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(self.TEST_PASSWORD, json.dumps(data))

    def test_database_role_overrides_jwt_claim(self) -> None:
        # Worker holding a JWT claiming role="admin" must be denied (403)
        worker = self._register_public(self.WORKER_EMAIL, "worker")
        spoofed_admin_headers = self._bearer(worker["id"], UserRole.ADMIN.value)
        s_spoofed, _ = self._request("GET", "/admin/users", headers=spoofed_admin_headers)
        self.assertEqual(s_spoofed, 403)

        # Admin holding a JWT with stale role="worker" must be allowed (200)
        admin = self._create_admin()
        stale_worker_headers = self._bearer(admin.id, UserRole.WORKER.value)
        s_stale, _ = self._request("GET", "/admin/users", headers=stale_worker_headers)
        self.assertEqual(s_stale, 200)

    def test_create_admin_script_validation_and_no_promotion(self) -> None:
        # Creates Argon2id-hashed admin cleanly
        admin = self._create_admin(f"  {self.ADMIN_EMAIL.upper()}  ")
        self.assertEqual(admin.email, self.ADMIN_EMAIL)
        self.assertEqual(admin.role, UserRole.ADMIN.value)
        self.assertTrue(admin.hashed_password.startswith("$argon2id$"))
        self.assertTrue(verify_password(self.TEST_PASSWORD, admin.hashed_password))

        # Rejects duplicate worker email without promoting to admin
        self._register_public(self.WORKER_EMAIL, "worker")
        with self.SessionLocal() as db:
            with self.assertRaises(AdminCreationError):
                create_admin_user(db, email=self.WORKER_EMAIL, password=self.TEST_PASSWORD)
            worker_after = db.scalar(select(User).where(User.email == self.WORKER_EMAIL))
            assert worker_after is not None
            self.assertEqual(worker_after.role, UserRole.WORKER.value)

        # Rejects short password
        with self.SessionLocal() as db:
            with self.assertRaises(AdminCreationError):
                create_admin_user(db, email="short.admin@example.com", password="short")

    def test_no_persisted_rbac_test_rows(self) -> None:
        with engine.connect() as verify_conn:
            count = verify_conn.execute(
                text(
                    "SELECT count(*) FROM users WHERE email IN (:a, :w, :e)"
                ),
                {
                    "a": self.ADMIN_EMAIL,
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
