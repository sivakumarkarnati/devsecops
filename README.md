# EcoCollect Professional — development build
React/TypeScript + Flask REST API. The duplicate and legacy projects are excluded from this distribution. This is a replacement implementation, not an automatic database migration.

## VS Code (Windows)
Open this folder. In terminal 1:
```
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app create-admin
.\.venv\Scripts\python.exe -m flask --app app run
```
In terminal 2:
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. Sign in as admin, create verified partner and staff accounts and verified centres. Register a citizen, create pickup/drop-off, approve and assign as admin, advance status as assigned staff/partner, then check citizen rewards.

SQLite is the local default. For PostgreSQL create a database and set DATABASE_URL to postgresql+psycopg://USER:PASSWORD@HOST:5432/DB before init-db. Set JWT_SECRET_KEY to a strong random secret before starting for persistent tokens. Do not commit secrets. Production hosting requires HTTPS, rate limiting, migrations, privacy controls, secure token lifecycle and further testing.

## DevSecOps
The full CI/CD pipeline (Pytest, SonarQube, Bandit, pip-audit/npm audit, quality gate, Docker, Trivy gate, Kubernetes deploy, monitoring) is documented in `DEVSECOPS.md`, with the architecture diagram in `docs/pipeline-architecture.png`. Use `EcoCollect-Unified` as the GitHub repository root. For a local full stack run `docker compose up --build` (see `DEVSECOPS.md`).

To run tests locally from this project root:
```
python -m pip install -r backend/requirements-ci.txt
$env:PYTHONPATH='backend'
python -m pytest backend/tests
```

Implemented in code: role-based API, booking state transitions, catalog, image validation/storage, manual GPS sharing with polling, rewards ledger with unique booking constraint, demo redemption, leaderboard, notifications, complaints submission, CSV, React responsive dashboards and chart. Seed category rates are illustrative. No real vouchers. No continuous GPS/WebSockets, Google Maps embedded API, password reset, image classification model/rules, full centre-specific access, complaint resolution, or Swagger. Production still requires migrations, privacy controls, secure token lifecycle, TLS ingress, and environment-specific validation.
