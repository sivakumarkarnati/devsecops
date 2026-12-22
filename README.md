# EcoCollect

EcoCollect helps citizens book electronics pickups and drop-offs, track recycling progress, and view rewards. Administrators review bookings and assign verified partners to pickups and staff to drop-offs. The frontend uses React and TypeScript. The Flask API uses SQLAlchemy.

[GitHub Actions](https://github.com/sivakumarkarnati/devsecops/actions/workflows/devsecops.yml) Â· [SonarQube Cloud](https://sonarcloud.io/project/overview?id=sivakumarkarnati_devsecops) Â· [Pipeline diagram](docs/pipeline-architecture.png)

## Choose how to run EcoCollect

Run the PowerShell commands below from the repository root unless a step changes directories. Choose one setup. Accounts belong to the database used by that setup.

**EcoCollect runs locally.** There is no public demo URL. A local address opens a service on the computer where you click it. Follow one setup guide before opening the app.

| Setup guide | Database |
| --- | --- |
| [Connect to an existing Docker Desktop Kubernetes deployment](#kubernetes) | PostgreSQL configured for the cluster (currently Neon) |
| [Start Docker Compose](#docker-compose) | PostgreSQL 17 in a local container |
| [Start Flask and Vite for local development](#local-development) | SQLite by default |

## Kubernetes

The workflow deploys to the cluster available to a self-hosted Windows runner. The frontend and backend are internal ClusterIP services. A successful deployment does not create a public website. The runner checks the frontend through the Kubernetes API and needs `get` access to `services/proxy` in the `ecocollect` namespace.

With Docker Desktop Kubernetes running and kubectl installed, check the pods and open your own connection.

```powershell
kubectl --context docker-desktop -n ecocollect get pods
kubectl --context docker-desktop -n ecocollect port-forward --address 127.0.0.1 svc/frontend 18080:8080
```

Keep that terminal open. Once kubectl reports `Forwarding from 127.0.0.1:18080`, [open EcoCollect on this computer](http://127.0.0.1:18080) or check [API health](http://127.0.0.1:18080/api/health). If the connection stops after a restart or rollout, run the port-forward command again. Press Ctrl+C to close it.

The deployment runs a database initialization job. To create the first administrator, run this in a second terminal.

```powershell
kubectl --context docker-desktop -n ecocollect exec -it deployment/backend -- python -m flask --app app create-admin
```

## Docker Compose

Start Docker Desktop. If you do not already have a local `.env` file, create one from the template.

```powershell
Copy-Item .env.example .env
```

Set `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` in `.env` to separate random values. Use a URL-safe password because Compose inserts it into the database URL. Keep the file out of version control.

```powershell
docker compose up --build -d
docker compose exec backend python -m flask --app app init-db
docker compose exec backend python -m flask --app app create-admin
```

Once the Compose stack is running, enter `http://localhost:8080` in your browser. Create an administrator only once per database. Run `docker compose down` to stop the stack and retain the database volume.

## Local development

Use Python 3.12 and Node.js 22 to match CI. In the first PowerShell terminal, install the backend dependencies and initialize the database. Skip `create-admin` if you already have an administrator.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app create-admin
.\.venv\Scripts\python.exe -m flask --app app run
```

In a second terminal, start Vite. It proxies `/api` to Flask on port 5000.

```powershell
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite, normally `http://localhost:5173`.

To use PostgreSQL instead of SQLite, set `DATABASE_URL` in the backend environment before initialization and use the same value when starting Flask. The installed driver expects `postgresql+psycopg://USER:PASSWORD@HOST:5432/DB`. For Neon, keep the connection string's query parameters when changing the driver prefix. MongoDB URLs are unsupported. Set a stable random `JWT_SECRET_KEY` to keep tokens valid across restarts.

## Sign in and try a booking

There is no default admin password. The `create-admin` command prompts for an email and a password of at least 12 characters. Use the regular sign-in form with those credentials.

1. As administrator, create verified partner and staff accounts and a collection centre.
2. Register a citizen account and submit a pickup or drop-off request.
3. As administrator, approve the booking and assign a partner for pickup or staff for drop-off.
4. As the assigned user, update the booking through recycling completion. Sign back in as the citizen to check rewards.

Seed prices are illustrative. Reward redemption is a demo and does not issue real vouchers. Location sharing uses manual updates and polling.

## Tests and build

After setting up the local virtual environment, run these checks from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-ci.txt
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m pytest backend/tests
cd frontend
npm ci
npm run build
```

## Continuous integration and deployment

The [workflow](.github/workflows/devsecops.yml) runs on pushes to `main`, pull requests, and manual dispatches. It runs Pytest, builds the frontend, analyzes code with SonarQube, and checks security and dependencies with Bandit, pip-audit, and npm audit. Docker images must pass the Trivy gate before publication.

The [SonarQube configuration](sonar-project.properties) and workflow both use [sivakumarkarnati_devsecops](https://sonarcloud.io/project/overview?id=sivakumarkarnati_devsecops). The scanner waits for that project's quality gate. Check the linked dashboard for current findings and coverage.

Eligible runs on `main` publish commit-tagged backend and frontend images to GitHub Container Registry and deploy to the `ecocollect` namespace. Pull requests do not publish or deploy. The deployment checks both rollouts and calls `/api/health` through the frontend.

See [DEVSECOPS.md](DEVSECOPS.md) for runner setup, secrets, and deployment details. The runner uses its local kubeconfig and prefers the `docker-desktop` context. For public hosting, plan for HTTPS ingress, database migrations, access controls, rate limiting, and privacy review.
