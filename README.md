# Shiftaro

An AI-powered local workforce recruitment and
management platform for event and hospitality services.

## Project Overview

Shiftaro connects employers with students, freelancers
and part-time workers seeking local employment opportunities.

## Technology Stack

- Web: React and TypeScript
- Mobile: React Native and Expo
- Backend: FastAPI and Python
- Auth: Firebase Authentication + PostgreSQL RBAC
- Database: PostgreSQL
- Search: Elasticsearch
- AI: Sentence Transformers
- Infrastructure: Docker

## Running Locally

### Option A — Local Demo Mode (Firebase Auth Emulator + `shiftaro_demo`)

Demo mode uses an isolated local PostgreSQL database (`shiftaro_demo`) and the
Firebase Auth Emulator (`demo-shiftaro`, bound strictly to `127.0.0.1:9099`).
It never modifies the real `shiftaro` database or cloud Firebase accounts.

1. Launch PostgreSQL, Firebase Auth Emulator, FastAPI, and Vite:
   ```powershell
   .\scripts\start-demo.ps1
   ```
2. Seed the persistent demo accounts (safe to re-run anytime):
   ```powershell
   Set-Location backend
   $env:POSTGRES_DB="shiftaro_demo"
   $env:FIREBASE_PROJECT_ID="demo-shiftaro"
   $env:FIREBASE_AUTH_EMULATOR_HOST="127.0.0.1:9099"
   $env:GOOGLE_APPLICATION_CREDENTIALS=""
   .\.venv\Scripts\python.exe -m scripts.seed_demo_accounts
   ```

Demo accounts (local emulator only):
- Worker: `worker@shiftaro.test` / `123456`
- Employer: `employer@shiftaro.test` / `123456`
- Admin: `admin@shiftaro.test` / `123456`

Emulator accounts persist in `.firebase-emulator-data/` (ignored by Git).
Production builds (`npm run build`) can never enable emulator mode.

### Option B — Real Firebase Mode (`shiftaro`)

1. Start PostgreSQL: `docker compose up -d`
2. Ensure root `.env` (from `.env.example`) and `web/.env.local` (from `web/.env.example`) are configured.
3. Start FastAPI from `backend/`: `.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000`
4. Start Vite from `web/`: `npm run dev`

## Project Status

Under active development.