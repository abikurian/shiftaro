import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import UUID, uuid4

from sqlalchemy.orm import sessionmaker

from app.database import engine, get_db
from app.main import app
from app.models import EmployerProfile, Job, User
from tests.helpers import asgi_request

JOBS = "/employers/me/jobs"


class TestJobs(unittest.TestCase):
    def setUp(self):
        connection = engine.connect()
        self.addCleanup(connection.close)
        self.addCleanup(connection.begin().rollback)
        self.session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")

        def override_db():
            with self.session() as db:
                yield db

        app.dependency_overrides[get_db] = override_db
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.users = {}
        with self.session() as db:
            for name in ("owner", "other", "incomplete", "worker", "admin"):
                uid = str(uuid4())
                role = name if name in ("worker", "admin") else "employer"
                user = User(firebase_uid=uid, email=f"{uid}@example.com", role=role, is_active=True)
                db.add(user)
                db.flush()
                self.users[name] = (uid, user.id)
                if name in ("owner", "other"):
                    db.add(EmployerProfile(
                        user_id=user.id, business_name="Events", contact_person="Anu",
                        phone="1234567890", business_category="Events",
                        district="Ernakulam", locality="Kakkanad",
                    ))
            db.commit()

        self.start = datetime.now(timezone.utc) + timedelta(days=1)
        self.payload = dict(
            title="Banquet server", category="catering", description="Serve lunch",
            district="Ernakulam", locality="Kakkanad", shift_start=self.start.isoformat(),
            shift_end=(self.start + timedelta(hours=4)).isoformat(),
            wage_per_shift="850.50", vacancies=3,
            required_skills=[" Table  service ", "table SERVICE", "  "],
        )

    def request(self, method, suffix="", body=None, *, user="owner", query="", expected=200):
        uid, _ = self.users[user or "owner"]
        claims = {"uid": uid, "email": f"{uid}@example.com", "email_verified": True}
        headers = {"Authorization": "Bearer mock"} if user else {}
        with patch("app.core.firebase_auth.verify_firebase_id_token", return_value=claims):
            status, data = asyncio.run(asgi_request(
                method, JOBS + suffix, body, headers=headers, query_string=query,
            ))
        self.assertEqual(status, expected, data)
        return data

    def create(self, user="owner"):
        return self.request("POST", body=self.payload, user=user, expected=201)

    def test_create_read_and_replace(self):
        job = self.create()
        self.assertEqual(job["employer_id"], str(self.users["owner"][1]))
        self.assertEqual(job["required_skills"], ["table service"])
        self.assertEqual(job["minimum_experience_months"], 0)
        self.assertEqual(job["wage_per_shift"], "850.50")
        self.assertEqual(job["status"], "open")
        path = "/" + job["id"]
        updated = self.request("PUT", path, dict(self.payload, title="Lead", venue="Hall"))
        self.assertEqual(updated["title"], "Lead")
        self.assertEqual(self.request("GET", path), updated)

    def test_approved_categories(self):
        for category in (
            "catering", "photography", "videography", "event_management",
            "hospitality", "decoration", "other",
        ):
            with self.subTest(category=category):
                payload = dict(self.payload, category=category)
                job = self.request("POST", body=payload, expected=201)
                self.assertEqual(job["category"], category)
                self.assertEqual(self.request("GET", "/" + job["id"])["category"], category)

    def test_roles_are_titles_and_skills_only(self):
        path = "/" + self.create()["id"]
        payload = dict(self.payload, category="event_management", title="Stage setup crew",
                       required_skills=["Stage Setup", "Registration"])
        updated = self.request("PUT", path, payload)
        self.assertEqual(updated["category"], "event_management")
        self.assertEqual(updated["title"], "Stage setup crew")
        self.assertEqual(updated["required_skills"], ["stage setup", "registration"])
        for category in (
            "serving", "event_setup", "housekeeping", "security", "registration",
            "kitchen", "kitchen_assistance", "stage_setup",
        ):
            with self.subTest(category=category):
                invalid = dict(payload, category=category)
                self.request("POST", body=invalid, expected=422)
                self.request("PUT", path, invalid, expected=422)
        self.assertEqual(self.request("GET", path), updated)

    def test_invalid_inputs(self):
        for changes in (
            {"wage_per_shift": 0}, {"wage_per_shift": -1}, {"wage_per_shift": "1.001"},
            {"vacancies": 0}, {"vacancies": -1}, {"vacancies": 1.5},
            {"minimum_experience_months": -1}, {"category": "unknown"},
            {"title": " "}, {"description": "x" * 5001},
            {"required_skills": ["x"] * 31}, {"required_skills": ["x" * 51]},
            {"shift_start": (self.start - timedelta(days=2)).isoformat()},
            {"shift_start": self.start.replace(tzinfo=None).isoformat()},
            {"shift_end": self.start.isoformat()},
            {"shift_end": (self.start - timedelta(minutes=1)).isoformat()},
            {"employer_id": str(uuid4())}, {"role": "employer"}, {"status": "closed"},
        ):
            with self.subTest(field=list(changes)):
                self.request("POST", body=self.payload | changes, expected=422)

    def test_profile_required(self):
        self.request("POST", body=self.payload, user="incomplete", expected=409)

    def test_terminal_states_and_history(self):
        for status in ("closed", "cancelled"):
            path = "/" + self.create()["id"]
            self.request("PATCH", path + "/status", {"status": status})
            self.request("PATCH", path + "/status", {"status": "open"}, expected=422)
            self.request("PATCH", path + "/status", {"status": "closed"}, expected=409)
            self.request("PUT", path, self.payload, expected=409)
            self.assertEqual(self.request("GET", path)["status"], status)
        self.assertEqual(self.request("GET")["total"], 2)

    def test_started_shift_cannot_be_rescheduled(self):
        job_id = self.create()["id"]
        with self.session() as db:
            job = db.get(Job, UUID(job_id))
            job.shift_start = self.start - timedelta(days=2)
            db.commit()
        self.request("PUT", "/" + job_id, self.payload, expected=409)
        self.request("GET", "/" + job_id)

    def test_access_and_ownership(self):
        path = "/" + self.create()["id"]
        for user, code in ((None, 401), ("worker", 403), ("admin", 403), ("other", 404)):
            with self.subTest(user=user):
                if user != "other":
                    self.request("GET", user=user, expected=code)
                    self.request("POST", body=self.payload, user=user, expected=code)
                self.request("GET", path, user=user, expected=code)
                self.request("PUT", path, self.payload, user=user, expected=code)
                self.request("PATCH", path + "/status", {"status": "closed"},
                             user=user, expected=code)
        self.assertEqual(self.request("GET", user="other")["total"], 0)
        self.assertEqual(self.request("GET", path)["status"], "open")

    def test_pagination(self):
        ids = {self.create()["id"] for _ in range(3)}
        self.create("other")
        first = self.request("GET", query="page_size=2")
        second = self.request("GET", query="page=2&page_size=2")
        self.assertEqual(first["total"], 3)
        self.assertEqual(len(first["items"]), 2)
        self.assertEqual(len(second["items"]), 1)
        self.assertEqual({j["id"] for j in first["items"] + second["items"]}, ids)
        self.assertEqual(self.request("GET", query="page=3&page_size=2")["items"], [])
        for query in ("page=0", "page_size=0", "page_size=101"):
            self.request("GET", query=query, expected=422)
