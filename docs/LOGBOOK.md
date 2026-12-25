Date: 25/12/2026

Phase: Requirement Analysis and Project Initialization

Activities Completed:
- Identified target users and employment categories.
- Defined worker, employer and administrator roles.
- Planned separate web and mobile applications with a shared backend.
- Discussed student verification and beginner-friendly recruitment.
Technical Decisions:
- Selected email-based account verification.
- Selected local PostgreSQL for initial development.
- Planned a centralized project repository with separate application folders.
Next Steps:
- Initialize the project workspace.
- Verify installed development tools.
- Configure Git and prepare the development environment.

Date: 25/12/2026

Phase: Project Initialization and Version Control

Activities Completed:
- Selected Shiftaro as the application name.
- Created the project workspace.
- Verified Git, Node.js, npm and Python installations.
- Initialized the Git repository with the main branch.
Technical Decisions:
- Selected Git for source code version control.
- Adopted a centralized repository for web, mobile and backend development.
Next Steps:
- Prepare initial project documentation.
- Create the first Git commit.
- Connect the local project to GitHub.


Logbook Entry #4
Date: 25/12/2026

Phase: Version Control and Repository Setup

Activities Completed:
- Created README and Git configuration files.
- Established the digital project logbook.
- Created the initial Git commit.
- Connected and uploaded the project to GitHub.
Technical Decisions: Selected a centralized GitHub repository to manage source code and maintain development history.

Next Steps: Configure Docker and initialize PostgreSQL and Elasticsearch.

Logbook Entry #6
Date: 25/12/2026

Phase: Database Infrastructure Setup

Activities Completed:
- Created the Docker Compose configuration.
- Configured PostgreSQL 17 and persistent database storage.
- Created the Shiftaro database.
- Configured database credentials using environment variables.
- Successfully verified database connectivity using an SQL query.
Technical Decisions:
- Selected PostgreSQL as the primary relational database.
- Used Docker volumes for persistent storage.
- Excluded confidential credentials from Git version control.
Next Steps:
- Configure DBeaver for visual database management.
- Initialize the FastAPI backend.

Logbook Entry #9
Date: 25/12/2026

Phase: Database Migration Infrastructure

Activities Completed:
- Installed and configured Alembic.
- Implemented SQLAlchemy declarative base and session management.
- Configured database dependency handling.
- Verified Alembic and existing backend health endpoints.
Technical Decisions:
- Selected version-controlled database migrations.
- Created .env.example for safe configuration documentation.
Next Steps:
- Define the initial user account model.
- Generate and review the first database migration.