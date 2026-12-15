# DevSecOps setup

Use `EcoCollect-Unified` as the GitHub repository root. The workflow at `.github/workflows/devsecops.yml` runs tests and the frontend build, applies Bandit, pip-audit, Safety, SonarQube, and Trivy gates, publishes approved images to GHCR, and deploys from `main` to the `production` environment.

## GitHub configuration

Configure these repository secrets:

- `SAFETY_API_KEY`
- `SONAR_TOKEN`
- `KUBE_CONFIG` (kubeconfig content for the deployment runner)

Set repository variable `SONAR_HOST_URL`, create the SonarQube project `ecocollect`, and configure a quality gate. Protect `main` with required checks. Add approval rules to the `production` environment. Secret-dependent checks fail closed when a required secret is unavailable.

## Kubernetes prerequisites

Provision a reachable cluster, a PostgreSQL database, and a strong `JWT_SECRET_KEY`. Create the Kubernetes secret `ecocollect-secrets` in namespace `ecocollect` with `DATABASE_URL` and `JWT_SECRET_KEY`. The manifest creates the namespace, but does not create secrets. Initialize the database once using the backend image and the same database secret before the first rollout. Configure image pull access if GHCR packages are private.

The workflow deploys internal services only. Configure TLS ingress separately before public use. SQLite is for local development only; the Kubernetes backend must use PostgreSQL. There are no automated schema migrations.

## Local checks

From the `EcoCollect-Unified` project root:

```powershell
python -m pip install -r backend/requirements-ci.txt
$env:PYTHONPATH = 'backend'
python -m pytest backend/tests
Push-Location frontend
npm ci
npm run build
Pop-Location
```

For local development, follow the setup in `README.md`. The health route reports process health; it does not prove that the database schema is initialized.

## Individual tool files
Run Bash scripts from Git Bash on Windows or a Linux CI runner after installing dependencies. Each script is also called by the central workflow. SonarQube uses sonar-project.properties and its native GitHub action; Trivy uses .github/actions/trivy/action.yml. Docker requires one Dockerfile per application image. Kubernetes uses kubernetes/app.yaml and its deployment script. Old reports, local database and installed dependencies are excluded. Regenerate reports and initialize a new database.
