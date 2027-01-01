<p align="center">
  <img src="web/public/images/shiftaro-logo.png" alt="Shiftaro" width="240" />
</p>

<p align="center">
  <strong>Good people. Great shifts.</strong>
</p>

Shiftaro is a local workforce recruitment and management platform for the event and hospitality industry. It connects local venues and event employers with students, freelancers, and part-time workers looking for clearly defined, short-term shifts.

## Overview

Events and hospitality teams often rely on informal groups and last-minute calls to fill banquet, catering, photography, videography, and coordination roles. Shiftaro replaces that workflow with verified accounts, structured shift listings, transparent wages, and concurrency-safe recruitment built on a centralized FastAPI and PostgreSQL backend.

This repository is being developed as a final-year B.Tech CSE project.

## Features

### Implemented (Backend)
- **Firebase authentication and email verification** — verifies Firebase ID tokens with revocation checking (`check_revoked=True`) and clock-skew tolerance; rejects unverified emails and distinguishes Firebase outages (`503`) from invalid credentials (`401`).
- **Role-based access control (`worker`, `employer`, `admin`)** — authorizes every protected endpoint from the live PostgreSQL user record rather than token claims; blocks public admin registration.
- **Worker and employer profiles** — one-to-one profiles with input validation, whitespace trimming, and skill normalization/deduplication (`GET/PUT /workers/me/profile`, `GET/PUT /employers/me/profile`).
- **Job posting and management** — employer-owned job creation, listing, editing, closing, and cancelling with approved event/hospitality categories (`catering`, `photography`, `videography`, `event_management`, `hospitality`, `decoration`, `other`).
- **Job discovery, search, and filtering** — worker-only listing of open, upcoming, non-full jobs with wildcard-safe PostgreSQL keyword search (title, description, skills), category, district, locality, wage range, IST shift date filtering, deterministic sorting, and pagination.
- **Application tracking and recruitment** — worker application submission (with minimum-experience enforcement and skill-mismatch tolerance), listing, and withdrawal; employer applicant review with safe summaries (no email, phone, or Firebase UID exposed) and accept/reject decisions.
- **Vacancy capacity and concurrency protection** — parent `jobs` row locking (`SELECT ... FOR UPDATE`) ensures concurrent acceptances never exceed vacancies, prevents job edits once applications exist, and cascades job close/cancel status updates atomically.

### Implemented (Web Frontend)
- **Responsive public landing page** — editorial warm-ivory and forest-green layout featuring the approved event categories, worker/employer workflow steps, and mobile navigation.
- **Session-aware entry routing** — waits for Firebase initialization and backend account sync before routing signed-out visitors to `/`, unverified users to `/verify-email`, un-onboarded users to `/onboard`, and onboarded users to `/account`.
- **Firebase authentication pages** — registration, sign-in, email verification/resend, password reset, worker/employer onboarding, and a temporary authenticated `/account` page.

### In Development (Frontend & Platform)
- Role-specific web dashboards for workers, employers, and administrators
- Frontend pages for profile editing, job posting, job discovery, and application management
- Mobile client (`mobile/`)

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Web | React, TypeScript, Vite, Tailwind CSS, React Router |
| Backend | Python 3.11, FastAPI |
| Auth | Firebase Authentication (Admin SDK & Web SDK) + PostgreSQL RBAC |
| Database & ORM | PostgreSQL 17, SQLAlchemy 2.x, Psycopg 3 |
| Migrations | Alembic |
| Infrastructure | Docker Compose, Firebase Auth Emulator (local demo mode) |

## Architecture

```mermaid
flowchart LR
  Web["Web Client (React + Vite)"] -->|"Sign-in / ID Token"| Firebase["Firebase Auth / Emulator"]
  Web -->|"Bearer ID Token via /api proxy"| API["FastAPI Backend"]
  API -->|"Verify ID Token (check_revoked)"| Firebase
  API -->|"SQLAlchemy + Row Locking"| DB[("PostgreSQL 17")]
  API -.->|"Schema Migrations"| Alembic["Alembic"]
```

## Project Structure

```text
workforce-portal/
├── backend/
│   ├── alembic/                  # Database migrations and env.py
│   ├── app/
│   │   ├── core/                 # Firebase Admin SDK, auth & RBAC dependencies
│   │   ├── models/               # SQLAlchemy models (User, profiles, Job, JobApplication)
│   │   ├── routers/              # FastAPI route handlers (auth, admin, workers, employers, jobs)
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Business logic & transactional locking
│   │   ├── database.py           # Engine, SessionLocal, Base, get_db()
│   │   └── main.py               # FastAPI app, lifespan checks, error redaction
│   ├── scripts/
│   │   ├── create_firebase_admin.py
│   │   └── seed_demo_accounts.py
│   ├── tests/                    # unittest suite (app, Firebase auth, RBAC, profiles, jobs, applications)
│   ├── alembic.ini
│   └── requirements.txt
├── web/
│   ├── public/images/            # Logo, hero photograph, auth SVG illustration
│   ├── src/
│   │   ├── components/           # AuthLayout, Alert, ProtectedRoute, PublicEntryRoute
│   │   ├── config/               # Firebase Web SDK initialization (with emulator safety)
│   │   ├── hooks/                # AuthProvider, authContext, useAuth
│   │   ├── pages/                # Landing, auth, verification, onboarding, account pages
│   │   ├── services/             # Firebase auth helpers & API client
│   │   └── types/                # Shared TypeScript types
│   ├── .env.example
│   ├── package.json
│   └── vite.config.ts            # Dev server (strictPort 5173) & /api proxy to :8000
├── scripts/
│   └── start-demo.ps1            # One-command local demo launcher (PowerShell)
├── docs/                         # Project logbook
├── infrastructure/               # Reserved for deployment infrastructure
├── mobile/                       # Reserved for React Native / Expo app
├── research/                     # Reserved for AI experiments and datasets
├── .env.example
├── .firebaserc
├── compose.yaml                  # PostgreSQL 17 service
└── firebase.json                 # Localhost-only Auth Emulator config
```

## Prerequisites

- **Python 3.11** (virtual environment at `backend/.venv`)
- **Node.js & npm** (tested with Node 24 / npm 11)
- **Docker Desktop** (for PostgreSQL 17)
- **Firebase CLI** (`npm install -g firebase-tools`) for local Auth Emulator demo mode

## Local Setup

### Option A — Local Demo Mode (Firebase Auth Emulator + `shiftaro_demo`)

Demo mode uses an isolated local PostgreSQL database (`shiftaro_demo`) and the Firebase Auth Emulator (`demo-shiftaro`, bound strictly to `127.0.0.1:9099` with UI at `127.0.0.1:4000`). It never modifies the `shiftaro` database or cloud Firebase accounts.

1. **Create and migrate `shiftaro_demo`** (first-time setup, with Docker running):
   ```powershell
   docker compose up -d
   docker exec shiftaro-postgres createdb -U shiftaro shiftaro_demo
   Set-Location backend
   $env:POSTGRES_DB="shiftaro_demo"
   .\.venv\Scripts\alembic.exe upgrade head
   Set-Location ..
   ```
2. **Launch all local demo services** from the repository root:
   ```powershell
   .\scripts\start-demo.ps1
   ```
   This script verifies port `5173` is free and starts PostgreSQL, the Firebase Auth Emulator (persisting to `.firebase-emulator-data/`), FastAPI (`shiftaro_demo` on `http://127.0.0.1:8000`), and Vite (`http://localhost:5173`).
3. **Seed the persistent demo accounts** once the emulator is ready (safe to re-run):
   ```powershell
   Set-Location backend
   $env:POSTGRES_DB="shiftaro_demo"
   $env:FIREBASE_PROJECT_ID="demo-shiftaro"
   $env:FIREBASE_AUTH_EMULATOR_HOST="127.0.0.1:9099"
   $env:GOOGLE_APPLICATION_CREDENTIALS=""
   .\.venv\Scripts\python.exe -m scripts.seed_demo_accounts
   ```

The backend startup check and seed script both refuse to run emulator mode unless `FIREBASE_AUTH_EMULATOR_HOST` is a loopback address, `FIREBASE_PROJECT_ID=demo-shiftaro`, and `POSTGRES_DB=shiftaro_demo`. Production builds (`npm run build`) can never enable emulator mode.

#### Local Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Worker | `worker@shiftaro.test` | `123456` |
| Employer | `employer@shiftaro.test` | `123456` |
| Admin | `admin@shiftaro.test` | `123456` |

> **Warning:** These weak credentials exist **only** for the isolated local Firebase Auth Emulator and `shiftaro_demo` database. Never create these accounts or reuse these passwords in a cloud Firebase project or production environment.

### Option B — Real Firebase Mode (`shiftaro`)

1. Copy `.env.example` to `.env` and `web/.env.example` to `web/.env.local`, then fill in your own PostgreSQL and Firebase project values. Never commit `.env`, `.env.local`, or service account JSON files.
2. Start PostgreSQL and apply migrations:
   ```powershell
   docker compose up -d
   Set-Location backend
   .\.venv\Scripts\alembic.exe upgrade head
   ```
3. Start the FastAPI backend (from `backend/`):
   ```powershell
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
4. Start the web app (from `web/`):
   ```powershell
   npm install
   npm run dev
   ```
5. *(Optional)* Provision an administrator linked to an existing verified Firebase user:
   ```powershell
   Set-Location backend
   .\.venv\Scripts\python.exe -m scripts.create_firebase_admin
   ```

## API Documentation

When FastAPI is running on `http://127.0.0.1:8000`, interactive API docs are served at:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### Key Endpoint Groups

| Group | Endpoints | Access |
| --- | --- | --- |
| Health | `GET /`, `GET /health`, `GET /health/database` | Public |
| Onboarding | `POST /auth/firebase/onboard`, `GET /auth/firebase/me` | Verified Firebase user |
| Admin | `GET /admin/users` | Admin |
| Profiles | `GET/PUT /workers/me/profile`, `GET/PUT /employers/me/profile` | Matching role |
| Employer Jobs | `POST/GET /employers/me/jobs`, `GET/PUT /employers/me/jobs/{job_id}`, `PATCH /employers/me/jobs/{job_id}/status` | Employer (owner) |
| Worker Discovery | `GET /workers/jobs`, `GET /workers/jobs/{job_id}` | Worker |
| Applications | `POST /workers/jobs/{job_id}/applications`, `GET /workers/me/applications`, `POST /workers/me/applications/{application_id}/withdraw`, `GET /employers/me/jobs/{job_id}/applications`, `PATCH /employers/me/jobs/{job_id}/applications/{application_id}/status` | Worker / Employer (owner) |

## Testing & Verification

### Backend Tests (run against `shiftaro_demo`)
```powershell
Set-Location backend
$env:POSTGRES_DB="shiftaro_demo"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Tests run against PostgreSQL using rolled-back transactions (plus isolated sessions for concurrency tests) and mock Firebase ID token verification.

### Frontend Build & Lint
```powershell
Set-Location web
npm run build
npm run lint
```

## Roadmap

- Role-based dashboards for workers, employers, and administrators
- Shift scheduling and assignment management
- Attendance tracking and shift check-in/check-out
- Ratings and reviews between workers and employers
- Elasticsearch-powered job search
- AI-based shift recommendations (Sentence Transformers, scikit-learn)
- In-app messaging between employers and confirmed workers
- Android mobile application (React Native / Expo)
- Cloud deployment and CI/CD pipelines
