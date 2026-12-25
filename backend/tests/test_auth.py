import asyncio
import json
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import UUID

from sqlalchemy import delete, select, text
from sqlalchemy.orm import sessionmaker

from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.database import engine, get_db
from app.main import app
from app.models.refresh_session import RefreshSession
from app.models.user import User
from app.schemas.auth import PublicUserRole, RegisterRequest
from app.services.auth_service import (
    InvalidRefreshTokenError,
    create_refresh_session,
    register_user,
    rotate_refresh_session,
)


async def asgi_request(
    method: str,
    path: str,
    body: dict | None = None,
    raw_body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict]:
    payload = (
        raw_body
        if raw_body is not None
        else (json.dumps(body).encode() if body is not None else b"")
    )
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
    CONCURRENT_EMAIL = "concurrent.test@example.com"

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

    def _request(self, *args, **kwargs) -> tuple[int, dict]:
        return asyncio.run(asgi_request(*args, **kwargs))

    def _register_worker(self, email: str = WORKER_EMAIL) -> dict:
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={
                "email": f"  {email.upper()}  ",
                "password": self.TEST_PASSWORD,
                "role": "worker",
            },
        )
        self.assertEqual(status_code, 201, data)
        return data

    def _login(self, email: str = WORKER_EMAIL) -> dict:
        status_code, data = self._request(
            "POST",
            "/auth/login",
            body={"email": f"  {email.upper()}  ", "password": self.TEST_PASSWORD},
        )
        self.assertEqual(status_code, 200, data)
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
            body={
                "email": self.EMPLOYER_EMAIL,
                "password": self.TEST_PASSWORD,
                "role": "employer",
            },
        )
        self.assertEqual(status_code, 201, employer)
        self.assertEqual(employer["role"], "employer")

    def test_register_duplicate_email_rejected(self) -> None:
        self._register_worker()
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={
                "email": self.WORKER_EMAIL.upper(),
                "password": self.TEST_PASSWORD,
                "role": "worker",
            },
        )
        self.assertEqual(status_code, 409, data)

    def test_validation_and_redaction(self) -> None:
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

        # Overlong login password
        long_pw = "a" * 129
        status_code, data = self._request(
            "POST",
            "/auth/login",
            body={"email": "short@example.com", "password": long_pw},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(long_pw, json.dumps(data))

        # Overlong refresh token
        long_tok = "r" * 257
        status_code, data = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": long_tok},
        )
        self.assertEqual(status_code, 422, data)
        self.assertNotIn(long_tok, json.dumps(data))

        # Admin role blocked on public registration
        status_code, data = self._request(
            "POST",
            "/auth/register",
            body={
                "email": "admin.test@example.com",
                "password": self.TEST_PASSWORD,
                "role": "admin",
            },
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

    def test_login_issues_both_tokens_and_stores_hash_only(self) -> None:
        worker = self._register_worker()
        tokens = self._login()

        self.assertEqual(tokens["token_type"], "bearer")
        self.assertEqual(tokens["expires_in"], 900)
        self.assertGreater(tokens["refresh_expires_in"], 7 * 86400 - 10)
        self.assertLessEqual(tokens["refresh_expires_in"], 7 * 86400)
        raw_refresh = tokens["refresh_token"]
        self.assertTrue(len(raw_refresh) >= 32)

        with self.SessionLocal() as db:
            session_row = db.scalar(
                select(RefreshSession).where(
                    RefreshSession.token_hash == hash_refresh_token(raw_refresh)
                )
            )
            self.assertIsNotNone(session_row)
            assert session_row is not None
            self.assertEqual(str(session_row.user_id), worker["id"])
            self.assertNotEqual(session_row.token_hash, raw_refresh)
            self.assertEqual(len(session_row.token_hash), 64)
            self.assertNotIn(session_row.token_hash, repr(session_row))
            self.assertIsNone(session_row.revoked_at)

        status_code, me = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        self.assertEqual(status_code, 200, me)
        self.assertEqual(me["id"], worker["id"])
        self.assertEqual(me["email"], self.WORKER_EMAIL)
        self.assertEqual(me["role"], "worker")
        self.assertNotIn("hashed_password", me)

    def test_refresh_rotation_preserves_expiry_and_family(self) -> None:
        self._register_worker()
        initial = self._login()
        tok1 = initial["refresh_token"]

        with self.SessionLocal() as db:
            row1 = db.scalar(
                select(RefreshSession).where(
                    RefreshSession.token_hash == hash_refresh_token(tok1)
                )
            )
            assert row1 is not None
            orig_family = row1.family_id
            orig_expires = row1.expires_at

        status_code, rotated = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": tok1},
        )
        self.assertEqual(status_code, 200, rotated)
        tok2 = rotated["refresh_token"]
        self.assertNotEqual(tok1, tok2)
        self.assertEqual(rotated["expires_in"], 900)

        with self.SessionLocal() as db:
            old_row = db.scalar(
                select(RefreshSession).where(
                    RefreshSession.token_hash == hash_refresh_token(tok1)
                )
            )
            new_row = db.scalar(
                select(RefreshSession).where(
                    RefreshSession.token_hash == hash_refresh_token(tok2)
                )
            )
            assert old_row is not None and new_row is not None
            self.assertIsNotNone(old_row.revoked_at)
            self.assertIsNone(new_row.revoked_at)
            self.assertEqual(new_row.family_id, orig_family)
            self.assertEqual(new_row.expires_at, orig_expires)

        # Replay of old rotated token triggers family revocation
        replay_status, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": tok1},
        )
        self.assertEqual(replay_status, 401)

        # Even the valid rotated token is now rejected because its family is revoked
        after_replay_status, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": tok2},
        )
        self.assertEqual(after_replay_status, 401)

    def test_expired_and_invalid_refresh_tokens_rejected(self) -> None:
        self._register_worker()
        tokens = self._login()
        tok = tokens["refresh_token"]

        # Unknown token
        s, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": "totally-invalid-refresh-token"},
        )
        self.assertEqual(s, 401)

        # Force session to be expired while keeping expires_at > created_at
        with self.SessionLocal() as db:
            row = db.scalar(
                select(RefreshSession).where(
                    RefreshSession.token_hash == hash_refresh_token(tok)
                )
            )
            assert row is not None
            row.created_at = datetime.now(timezone.utc) - timedelta(days=8)
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()

        s, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": tok},
        )
        self.assertEqual(s, 401)

    def test_logout_idempotent_and_multi_device_independent(self) -> None:
        self._register_worker()
        device_a = self._login()
        device_b = self._login()

        # Logout device A
        s1, _ = self._request(
            "POST",
            "/auth/logout",
            body={"refresh_token": device_a["refresh_token"]},
        )
        self.assertEqual(s1, 200)

        # Repeated logout on device A is idempotent
        s2, _ = self._request(
            "POST",
            "/auth/logout",
            body={"refresh_token": device_a["refresh_token"]},
        )
        self.assertEqual(s2, 200)

        # Device A refresh token is now revoked
        s_a, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": device_a["refresh_token"]},
        )
        self.assertEqual(s_a, 401)

        # Device B remains completely independent and valid
        s_b, rotated_b = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": device_b["refresh_token"]},
        )
        self.assertEqual(s_b, 200, rotated_b)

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
        self._register_worker(self.INACTIVE_EMAIL)
        tokens = self._login(self.INACTIVE_EMAIL)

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

        # Rejected on /auth/me
        me_status, _ = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        self.assertEqual(me_status, 401)

        # Rejected on /auth/refresh
        refresh_status, _ = self._request(
            "POST",
            "/auth/refresh",
            body={"refresh_token": tokens["refresh_token"]},
        )
        self.assertEqual(refresh_status, 401)

    def test_me_requires_valid_non_expired_unmodified_token(self) -> None:
        worker = self._register_worker()

        status_code, _ = self._request("GET", "/auth/me")
        self.assertEqual(status_code, 401)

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

        valid_token, _ = create_access_token(UUID(worker["id"]), worker["role"])
        tampered = valid_token[:-1] + ("A" if valid_token[-1] != "A" else "B")
        status_code, _ = self._request(
            "GET",
            "/auth/me",
            headers={"Authorization": f"Bearer {tampered}"},
        )
        self.assertEqual(status_code, 401)

    def test_concurrent_refresh_serialization_isolated_sessions(self) -> None:
        """
        Use two independent PostgreSQL sessions/connections to verify that
        concurrent rotation of the same refresh token succeeds at most once
        and commits family revocation upon reuse.
        """
        RealSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
        user_id = None
        try:
            with RealSession() as db:
                user = register_user(
                    db,
                    RegisterRequest(
                        email=self.CONCURRENT_EMAIL,
                        password=self.TEST_PASSWORD,
                        role=PublicUserRole.WORKER,
                    ),
                )
                user_id = user.id
                raw_token, _ = create_refresh_session(db, user_id)

            barrier = Barrier(2)

            def attempt_rotate() -> tuple[str, str | None]:
                with RealSession() as db:
                    barrier.wait(timeout=5)
                    try:
                        _, new_token, _ = rotate_refresh_session(db, raw_token)
                        return "ok", new_token
                    except InvalidRefreshTokenError:
                        return "rejected", None

            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(attempt_rotate), pool.submit(attempt_rotate)]
                results = [f.result(timeout=10) for f in futures]

            outcomes = sorted(r[0] for r in results)
            self.assertEqual(outcomes, ["ok", "rejected"], results)

            # Because the losing thread saw a revoked token, the entire family
            # must have been revoked and committed to PostgreSQL.
            with RealSession() as db:
                sessions = db.scalars(
                    select(RefreshSession).where(RefreshSession.user_id == user_id)
                ).all()
                self.assertEqual(len(sessions), 2)
                self.assertTrue(all(s.revoked_at is not None for s in sessions))
        finally:
            if user_id is not None:
                with RealSession() as db:
                    db.execute(delete(User).where(User.id == user_id))
                    db.commit()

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
                    "(:w, :e, :i, :c)"
                ),
                {
                    "w": self.WORKER_EMAIL,
                    "e": self.EMPLOYER_EMAIL,
                    "i": self.INACTIVE_EMAIL,
                    "c": self.CONCURRENT_EMAIL,
                },
            ).scalar()
            self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
