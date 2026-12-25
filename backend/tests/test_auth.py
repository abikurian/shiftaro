import asyncio
import json
import os
import unittest
from datetime import timedelta
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import sessionmaker

from app.core.security import create_access_token, hash_password, verify_password
from app.database import engine, get_db
from app.main import app
from app.models.user import User


async def asgi_request(
    method: str,
    path: str,
    body: dict | None = None,
    raw_body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict]:
    payload = raw_body if raw_body is not None else (json.dumps(body).encode() if body is not None else b"")
    header_list: list[tuple[bytes, bytes]] = []
    if body is not None or raw_body is not None:
        header_list.append((b"content-type", b"application/json"))
    if headers:
        for key, value in headers.items():
            header_list.append((key.lower().encode(), value.encode()))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": header_list,
        "server": ("testserver", 80),
    }

    sent = False

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    status_code = 0
    chunks: list[bytes] = []

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    return status_code, json.loads(b"".join(chunks).decode())


class TestAuthentication(unittest.TestCase):
    TEST_PASSWORD = "CorrectHorseBattery99!"
    WORKER_EMAIL = "worker.test@example.com"
    EMPLOYER_EMAIL = "employer.test@example.com"
    INACTIVE_EMAIL = "inactive.test@example.com"

    @classmethod
    def setUpClass(cls) -> None:
        cls._had_secret = "JWT_SECRET_KEY" in os.environ
        cls._original_secret = os.environ.get("JWT_SECRET_KEY")
        os.environ["JWT_SECRET_KEY"] = "test-only-jwt-secret-key-do-not-use-in-production-0123456789"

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

    def _request(self, *args, **kwargs) -> tuple[int, dict]:
        return asyncio.run(asgi_request(*args, **kwargs))

    def _register_worker(self, email: str = WORKER_EMAIL) -> dict:
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": f"  {email.upper()}  ", "password": self.TEST_PASSWORD, "role": "worker"},
        )
        self.assertEqual(status_code, 201, data)
        return data

    def test_password_hashing_and_verification(self) -> None:
        hashed = hash_password(self.TEST_PASSWORD)
        self.assertTrue(hashed.startswith("$argon2id$"))
        self.assertNotIn(self.TEST_PASSWORD, hashed)
        self.assertTrue(verify_password(self.TEST_PASSWORD, hashed))
        self.assertFalse(verify_password("WrongPassword123!", hashed))

    def test_register_worker_and_employer(self) -> None:
        worker = self._register_worker()
        self.assertEqual(worker["email"], self.WORKER_EMAIL)
        self.assertEqual(worker["role"], "worker")
        self.assertTrue(worker["is_active"])
        self.assertIsNone(worker["email_verified_at"])
        self.assertNotIn("password", worker)
        self.assertNotIn("hashed_password", worker)

        with self.SessionLocal() as db:
            db_user = db.scalar(select(User).where(User.email == self.WORKER_EMAIL))
            self.assertIsNotNone(db_user)
            assert db_user is not None
            self.assertTrue(db_user.hashed_password.startswith("$argon2id$"))
            self.assertTrue(verify_password(self.TEST_PASSWORD, db_user.hashed_password))
            self.assertNotIn(db_user.hashed_password, repr(db_user))

        status_code, employer = self._request(
            "POST",
            "/auth/register",
            body={"email": self.EMPLOYER_EMAIL, "password": self.TEST_PASSWORD, "role": "employer"},
        )
        self.assertEqual(status_code, 201, employer)
        self.assertEqual(employer["role"], "employer")

    def test_register_duplicate_email_rejected(self) -> None:
        self._register_worker()
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": self.WORKER_EMAIL.upper(), "password": self.TEST_PASSWORD, "role": "worker"},
        )
        self.assertEqual(status_code, 409, data)

    def test_register_validation_and_redaction(self) -> None:
        # Invalid email
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": "not-an-email", "password": self.TEST_PASSWORD, "role": "worker"},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(self.TEST_PASSWORD, json.dumps(data))

        # Short password
        short_pw = "short123"
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": "short@example.com", "password": short_pw, "role": "worker"},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(short_pw, json.dumps(data))

        # Admin role blocked on public registration
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={"email": "admin.test@example.com", "password": self.TEST_PASSWORD, "role": "admin"},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(self.TEST_PASSWORD, json.dumps(data))

        # Malformed JSON must not echo raw password
        malformed_secret = "MalformedSecretPass123!"
        status_code, data = self._request(
            "POST",
            "/auth/login",
            raw_body=f'{{"email":"a@b.com","password":"{malformed_secret}"'.encode(),
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(malformed_secret, json.dumps(data))

    def test_login_success_and_me_endpoint(self) -> None:
        worker = self._register_worker()
        status_code, token_data = self._request(
            "POST",
            "/auth/login",
            body={"email": f"  {self.WORKER_EMAIL.upper()}  ", "password": self.TEST_PASSWORD},
        )
        self.assertEqual(status_code, 200, token_data)
        self.assertEqual(token_data["token_type"], "bearer")
        self.assertEqual(token_data["expires_in"], 900)
        token = token_data["access_token"]
        self.assertIsInstance(token, str)

        status_code, me = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(status_code, 200, me)
        self.assertEqual(me["id"], worker["id"])
        self.assertEqual(me["email"], self.WORKER_EMAIL)
        self.assertEqual(me["role"], "worker")
        self.assertNotIn("hashed_password", me)

    def test_login_wrong_password_and_unknown_email(self) -> None:
        self._register_worker()

        wrong_status, wrong_data = self._request(
            "POST",
            "/auth/login",
            body={"email": self.WORKER_EMAIL, "password": "WrongPassword123!"},
        )
        unknown_status, unknown_data = self._request(
            "POST",
            "/auth/login",
            body={"email": "nobody@example.com", "password": self.TEST_PASSWORD},
        )
        self.assertEqual(wrong_status, 401)
        self.assertEqual(unknown_status, 401)
        self.assertEqual(wrong_data["detail"], unknown_data["detail"])

    def test_inactive_account_rejected(self) -> None:
        worker = self._register_worker(self.INACTIVE_EMAIL)
        with self.SessionLocal() as db:
            db_user = db.scalar(select(User).where(User.email == self.INACTIVE_EMAIL))
            assert db_user is not None
            db_user.is_active = False
            db.commit()

        # Rejected on login with generic 401
        login_status, login_data = self._request(
            "POST",
            "/auth/login",
            body={"email": self.INACTIVE_EMAIL, "password": self.TEST_PASSWORD},
        )
        self.assertEqual(login_status, 401)
        self.assertEqual(login_data["detail"], "Invalid email or password.")

        # Also rejected on /auth/me even if a previously issued token exists
        token, _ = create_access_token(UUID(worker["id"]), worker["role"])
        me_status, _ = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(me_status, 401)

    def test_me_requires_valid_non_expired_unmodified_token(self) -> None:
        worker = self._register_worker()

        # Missing token
        status_code, _ = self._request("GET", "/auth/me")
        self.assertEqual(status_code, 401)

        # Expired token
        expired_token, _ = create_access_token(
            UUID(worker["id"]),
            worker["role"],
            expires_delta=timedelta(seconds=-1),
        )
        status_code, _ = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {expired_token}"},
        )
        self.assertEqual(status_code, 401)

        # Modified/tampered token
        valid_token, _ = create_access_token(UUID(worker["id"]), worker["role"])
        tampered = valid_token[:-1] + ("A" if valid_token[-1] != "A" else "B")
        status_code, _ = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {tampered}"},
        )
        self.assertEqual(status_code, 401)

    def test_health_endpoints(self) -> None:
        status_code, data = self._request("GET", "/")
        self.assertEqual(status_code, 200)
        self.assertEqual(data, {"message": "Welcome to Shiftaro"})

        status_code, data = self._request("GET", "/health")
        self.assertEqual(status_code, 200)
        self.assertEqual(data, {"status": "healthy"})

        status_code, data = self._request("GET", "/health/database")
        self.assertEqual(status_code, 200)
        self.assertEqual(data, {"database": "connected"})

    def test_no_persisted_test_rows_after_rollback(self) -> None:
        with engine.connect() as verify_conn:
            count = verify_conn.execute(
                text(
                    "SELECT count(*) FROM users WHERE email IN "
                    "(:w, :e, :i)"
                ),
                {
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                    "i": self.INACTIVE_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
