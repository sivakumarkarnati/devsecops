# EcoCollect Jenkins pipeline

## Jenkins setup

1. Install Jenkins Declarative Pipeline, Git, Credentials Binding and JUnit. Create a Pipeline job using Pipeline script from SCM, Git branch specifier `*/main` and script path `Jenkinsfile`. Use a full checkout. Run Build Now once to register five-minute SCM polling. Main builds can publish and deploy immediately.
2. Assign the Windows node the label `ecocollect-windows`. Install Git for Windows at `C:\Program Files\Git`. The job invokes Bash scripts through that installation. Put Python 3.12 (`python`), Node 22 with npm, SonarScanner CLI (`sonar-scanner.bat`), Docker, Trivy, jq and kubectl on the Jenkins account's PATH. Enable Docker access for Linux containers.
3. The pipeline passes `https://sonarcloud.io` directly to the scanner and binds `sonar-token` as SONAR_TOKEN. Project settings are in sonar-project.properties.
4. Configure kubeconfig for the Jenkins service account. Set KUBE_CONTEXT to select a cluster explicitly. Otherwise the script prefers docker-desktop and falls back to the current context. Verify node access, namespace and workload management, secret management, logs and services/proxy access.
5. Create these credentials in Jenkins. Use separate GHCR tokens for publication and cluster pulls.

| ID | Jenkins type | Value |
|---|---|---|
| sonar-token | Secret text | Project analysis token |
| safety-api-key | Secret text | Required Safety key |
| ghcr-push | Username with password | GitHub username and package write token |
| ghcr-pull | Username with password | GitHub username and package read token |
| database-url | Secret text | postgresql+psycopg://USER:PASS@HOST:5432/DB |
| jwt-secret-key | Secret text | Long random signing key |

Only run trusted code in this job. A modified Jenkinsfile can request credentials or access Docker. Keep untrusted PRs on isolated agents in a separate job without production credentials or deployment access. Replace required GitHub Actions checks with Jenkins status checks and configure any required production approvals in Jenkins before enabling main builds.

## Build behavior

Jenkins cancels superseded builds of this job. Tests and the frontend build precede SonarQube. Bandit and dependency checks run alongside that sequence. Any failed check blocks Docker. Trivy scans both images and blocks fixable HIGH or CRITICAL findings. See Jenkins test results and archived reports for details.

Only main builds outside pull requests push commit-tagged images and deploy the matching manifests. Kubernetes receives the read-only registry credentials. The Windows agent checks rollouts and frontend health and archives monitoring output.

## Deployment notes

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
