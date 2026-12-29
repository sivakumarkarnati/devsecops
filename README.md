# EcoCollect

EcoCollect helps citizens book electronics pickups and drop-offs, track recycling progress, and view rewards. Administrators review bookings and assign verified partners to pickups and staff to drop-offs. The frontend uses React and TypeScript. The Flask API uses SQLAlchemy.

[Jenkins](Jenkinsfile) Â· [SonarQube Cloud](https://sonarcloud.io/project/overview?id=sivakumarkarnati_devsecops) Â· [Pipeline diagram](docs/pipeline-architecture.png)

## Choose how to run EcoCollect

Run the PowerShell commands below from the repository root unless a step changes directories. Choose one setup. Accounts belong to the database used by that setup.

**EcoCollect runs locally.** There is no public demo URL. A local address opens a service on the computer where you click it. Follow one setup guide before opening the app.

| Setup guide | Database |
| --- | --- |
| [Connect to an existing Docker Desktop Kubernetes deployment](#kubernetes) | PostgreSQL configured for the cluster (currently Neon) |
| [Docker Compose setup guide](docs/docker-compose.md) | PostgreSQL 17 in a local container |
| [Flask and Vite setup guide](docs/local-development.md) | SQLite by default |

## Kubernetes

The pipeline deploys to the cluster available to a self-hosted Windows agent. After deployment, use these links on the computer running Docker Desktop Kubernetes.

- **EcoCollect** — <http://127.0.0.1:3000/>
- **API health** — <http://127.0.0.1:3000/api/health> returns `{"status":"ok"}` when healthy.

The `frontend-web` LoadBalancer routes browser requests from port 3000 to the frontend pods on port 8080. Keep Docker Desktop and Kubernetes running. No manual port forwarding is needed.

If the page does not open, check the deployment with kubectl.

```powershell
kubectl --context docker-desktop -n ecocollect get pods,services
```

Check that the frontend and backend pods are ready and that `frontend-web` has an external address and lists port 3000. If the service is missing, check that the pipeline deployed the latest [Kubernetes manifest](kubernetes/app.yaml).

The `frontend` and `backend` services remain internal ClusterIP services. The [monitoring script](devsecops/monitoring.sh) checks `frontend:8080` through the Kubernetes API. The agent needs `get` access to `services/proxy` in the `ecocollect` namespace.

After the database initialization job completes, run this command to create the first administrator.

```powershell
kubectl --context docker-desktop -n ecocollect exec -it deployment/backend -- python -m flask --app app create-admin
```

## Sign in and try a booking

There is no default admin password. The `create-admin` command prompts for an email and a password of at least 12 characters. Use the regular sign-in form with those credentials.

1. As administrator, create verified partner and staff accounts and a collection centre.
2. Register a citizen account and submit a pickup or drop-off request.
3. As administrator, approve the booking and assign a partner for pickup or staff for drop-off.
4. As the assigned user, update the booking through recycling completion. Sign back in as the citizen to check rewards.

Seed prices are illustrative. Reward redemption is a demo and does not issue real vouchers. Location sharing uses manual updates and polling.

## Tests and build

After [setting up the local virtual environment](docs/local-development.md), run these checks from the repository root.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-ci.txt
$env:PYTHONPATH = 'backend'
.\backend\.venv\Scripts\python.exe -m pytest backend/tests
cd frontend
npm ci
npm run build
```

## Continuous integration and deployment

The [Jenkins pipeline](Jenkinsfile) runs on Windows and polls `main` every five minutes after the first manual build. It runs Pytest, builds the frontend, analyzes code with SonarQube, and checks security and dependencies with Bandit, pip-audit, npm audit and Safety. Docker images must pass the Trivy gate before publication.

The [SonarQube configuration](sonar-project.properties) uses [sivakumarkarnati_devsecops](https://sonarcloud.io/project/overview?id=sivakumarkarnati_devsecops). The scanner waits for that project's quality gate. Check the linked dashboard for current findings and coverage.

Eligible runs on `main` publish commit-tagged backend and frontend images to GitHub Container Registry and deploy to the `ecocollect` namespace. Pull requests do not publish or deploy. The deployment checks both rollouts and calls `/api/health` through the frontend.

See [DEVSECOPS.md](DEVSECOPS.md) for agent setup, secrets, and deployment details. The agent uses its local kubeconfig and prefers the `docker-desktop` context. For public hosting, plan for HTTPS ingress, database migrations, access controls, rate limiting, and privacy review.
