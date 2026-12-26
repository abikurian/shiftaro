# Shiftaro — Development Instructions

## Project

Shiftaro is a final-year B.Tech CSE project for local
workforce recruitment and management in the event
and hospitality industry.

## Technology Stack

- Web: React, TypeScript, Vite, Tailwind CSS
- Mobile: React Native, Expo, TypeScript
- Backend: Python 3.11, FastAPI
- Database: PostgreSQL 17, SQLAlchemy, Psycopg
- Migrations: Alembic
- Search: Elasticsearch
- AI: Sentence Transformers, scikit-learn
- Auth: Firebase Authentication (retaining PostgreSQL, SQLAlchemy, Alembic, FastAPI, and database-based role authorization)
- Local Demo Mode: Firebase Auth Emulator (`demo-shiftaro`, localhost only) + separate PostgreSQL database `shiftaro_demo`
- Infrastructure: Docker Compose

## Project Structure

- web/ — Web application
- mobile/ — Mobile application
- backend/ — Backend APIs and business logic
- infrastructure/ — Infrastructure configurations
- research/ — AI experiments and datasets
- docs/ — Project documentation and logbook

## Development Rules

1. Implement only the explicitly requested feature.
2. Do not change the approved technology stack.
3. Keep code simple, modular and understandable.
4. Explain important implementation decisions.
5. Do not expose passwords, API keys or secrets.
6. Do not read or print confidential .env values.
7. Use environment variables for configuration.
8. Use database migrations for schema changes.
9. Do not delete existing data without approval.
10. Do not introduce unnecessary dependencies.
11. Validate and test implemented features.
12. Do not commit or push without instructions.
13. Document significant architectural decisions.
14. Keep web and mobile business logic centralized
    in the backend.

## Current Development Status

- Git and GitHub configured.
- Docker and PostgreSQL configured.
- DBeaver connected.
- FastAPI initialized and database connection verified.
- Firebase Authentication (Admin + Web SDK) and PostgreSQL RBAC active.
- Legacy custom JWT, Argon2id hashing, and refresh-session code removed.
- Removal migration generated (not yet applied).
- Local Firebase Auth Emulator (`demo-shiftaro`) + `shiftaro_demo` verified.

## Next Milestone

Build role-specific dashboards and core recruitment workflows
(jobs, shifts, applications) on top of Firebase Auth + RBAC.
## Frontend Design Instructions

Before designing, implementing, or modifying any web
or mobile user interface, read and follow the rules.md
file in the project root.

These design rules are mandatory for all frontend work.

- Build original, professional, purpose-driven interfaces.
- Avoid generic AI-generated design patterns.
- Maintain consistent branding across web and mobile.
- Use genuine application data instead of invented statistics.
- Include loading, error, empty and success states.
- Prioritize accessibility and responsive design.
- Adapt web-specific rules appropriately for React Native.
- Visually inspect and test completed interfaces.
- Report which design checks were performed.
- Do not claim visual verification if it was not performed.

For backend-only tasks, prioritize the software engineering
instructions in AGENTS.md.