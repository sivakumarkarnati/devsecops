# EcoCollect DevSecOps pipeline

![Pipeline](docs/pipeline-architecture.png)

Use `EcoCollect-Unified` as the GitHub repository root. Workflow: `.github/workflows/devsecops.yml`.

## Stage map

| # | Diagram stage | Workflow job | Script / file | Blocks pipeline on |
|---|---|---|---|---|
| 1 | Unit testing (Pytest) | `unit-test` | `devsecops/pytest.sh`, `frontend-build.sh` | failing test, frontend build/type error |
| 2 | Code quality (SonarQube) | `code-quality` | `sonar-project.properties` | SonarQube quality gate |
| 3 | Static security (Bandit) | `static-security` | `devsecops/bandit.sh` | medium/high findings |
| 4 | Dependency scanning | `dependency-scan` | `pip-audit.sh`, `npm-audit.sh`, `safety.sh` (optional) | any Python CVE, high/critical npm advisory |
| - | **Quality & Security Gate** | `quality-gate` | (inline) | any of 1-4 not successful |
| 5 | Docker build | `containerize` | `devsecops/docker.sh`, `backend/Dockerfile`, `frontend/Dockerfile` | build failure |
| 6 | Trivy scan / **Vulnerability Gate** | `containerize` | `.github/actions/trivy` | fixable HIGH/CRITICAL in either image |
| 7 | Kubernetes deployment | `deploy` | `devsecops/kubernetes.sh`, `kubernetes/*.yaml` | failed DB init or rollout |
| 8 | Running application | `deploy` | `devsecops/monitoring.sh` | failed end-to-end health check |
| 9 | Monitoring & logs | `deploy` | `reports/monitoring.txt` artifact + job summary | - |

Stages 1-4 run in parallel so a developer sees every problem in one run (the "report issues, fix and commit again" loop).
Images that pass the Trivy gate are pushed to GHCR and deployed only from `main`. The deploy job refreshes a namespace pull secret using its `GITHUB_TOKEN`; pull requests run everything up to and including the Trivy gate.

## GitHub configuration

| Kind | Name | Purpose |
|---|---|---|
| Secret | `SONAR_TOKEN` | SonarQube analysis token |
| Variable | `SONAR_HOST_URL` | SonarQube server URL (create project `ecocollect`) |
| Secret | `DATABASE_URL` | `postgresql+psycopg://USER:PASS@HOST:5432/DB` (written to the cluster secret) |
| Secret | `JWT_SECRET_KEY` | long random string, required so tokens work across workers/pods |
| Secret (optional) | `SAFETY_API_KEY` | enables the extra Safety scan; skipped if absent |

Also: protect `main` with the required checks, and add approval rules to the `production` environment.
If you prefer to manage the cluster secret yourself, leave `DATABASE_URL`/`JWT_SECRET_KEY` unset and create `ecocollect-secrets` in namespace `ecocollect` manually; the deploy script then only verifies it exists.
For local deployment, set `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GHCR_USERNAME`, and `GHCR_TOKEN` to an account with pull access, or create the `ghcr-pull-secret` in namespace `ecocollect` manually.

## Deployment notes

The self-hosted Windows runner uses the runner account's local kubeconfig. The setup script prefers `docker-desktop` and otherwise uses the current context. To select another configured context, set `KUBE_CONTEXT` in the runner's environment. The workflow does not read GitHub settings named `KUBE_CONFIG` or `KUBE_CONTEXT`.
- The `db-init` Job (`flask --app app init-db`, idempotent) runs before each rollout.
- Create the first admin once: `kubectl -n ecocollect exec deploy/backend -it -- flask --app app create-admin`.
- Services are internal. Reach the app with `kubectl -n ecocollect port-forward svc/frontend 8080:8080`, or add a TLS ingress.
- GHCR packages are private by default; the deploy job configures `ghcr-pull-secret` for Kubernetes image pulls.
- No cluster yet? Try minikube/kind plus `kubernetes/optional/postgres-demo.yaml` (demo only).

## Run locally
```bash
pip install -r backend/requirements-ci.txt
bash devsecops/pytest.sh && bash devsecops/bandit.sh && bash devsecops/pip-audit.sh && bash devsecops/npm-audit.sh
bash devsecops/frontend-build.sh
```
Full stack with PostgreSQL: `cp .env.example .env`, edit it, `docker compose up --build -d`, `docker compose run --rm backend flask --app app init-db`, open http://localhost:8080.

## Changes made to the supplied project
1. **Pillow upgraded to 13.x** (`requirements.txt`). pip-audit found 42 known vulnerabilities in Pillow 12.3.0, fixed only in 13.0.0, so the dependency gate would have failed.
2. **`frontend/package-lock.json` repointed to `registry.npmjs.org`.** All 151 `resolved` URLs pointed at a `pkgs.safetycli.com` proxy, which breaks `npm ci` in CI and in the frontend Docker build.
3. Five new backend tests (registration, image upload via Pillow, GPS rules): 4 -> 9 tests, coverage 64% -> 72%.
4. Sonar: tests excluded from main sources, coverage path and xunit report configured, relative coverage paths via `.coveragerc`.
5. Bandit now scans all of `backend/`, not just `app.py`.
6. Safety is optional instead of fail-closed; `npm audit` added for the frontend.
7. Trivy uses `ignore-unfixed` so the gate only blocks on vulnerabilities that have a fix available.
8. Kubernetes: 2 replicas, backend HPA, DB-init Job, secret creation from GitHub secrets, end-to-end health check.
