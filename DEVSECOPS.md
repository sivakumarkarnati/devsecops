# EcoCollect Jenkins pipeline

## Jenkins setup

1. Use this directory as the repository root. Install Pipeline (including Declarative and Multibranch), Git, GitHub Branch Source, Credentials Binding and JUnit.
2. Create a Multibranch Pipeline with GitHub as the source and `Jenkinsfile` as the script path. Discover main and trusted pull requests (filter for `main PR-*`). Disable shallow clones for SonarQube. Configure a GitHub webhook for push and pull request events at `https://YOUR-JENKINS/github-webhook/`, then scan the project. Use Build Now on a branch for manual runs.
3. Assign a Linux agent the label `linux-docker`. Provide Git, Bash, Python 3.12 with venv, Node 22 with npm, SonarScanner CLI, Docker with daemon access, Trivy and jq. Set the agent environment variable `SONAR_HOST_URL` to `https://sonarcloud.io` for the project in sonar-project.properties. Adjust IMAGE in Jenkinsfile if the GHCR owner or repository differs.
4. Assign a Windows agent the label `windows-kubernetes`. Install Git for Windows under C:\Program Files\Git and put kubectl on PATH. Configure kubeconfig for the Jenkins service account. Set KUBE_CONTEXT to select a cluster explicitly. Otherwise the script prefers docker-desktop and falls back to the current context. Verify node access, namespace and workload management, secret management, logs and services/proxy access.
5. Create these credentials in Jenkins. Use separate GHCR tokens for publication and cluster pulls.

| ID | Jenkins type | Value |
|---|---|---|
| SONAR_TOKEN | Secret text | Project analysis token |
| SAFETY_API_KEY | Secret text | Required Safety key |
| ghcr-push | Username with password | GitHub username and package write token |
| ghcr-pull | Username with password | GitHub username and package read token |
| DATABASE_URL | Secret text | postgresql+psycopg://USER:PASS@HOST:5432/DB |
| JWT_SECRET_KEY | Secret text | Long random signing key |

Only run trusted code in this job. A modified Jenkinsfile can request credentials or access Docker. Keep untrusted PRs on isolated agents in a separate job without production credentials or deployment access. Replace required GitHub Actions checks with Jenkins status checks and configure any required production approvals in Jenkins before enabling main builds.

## Build behavior

Jenkins cancels superseded builds per branch. Tests and the frontend build precede SonarQube. Bandit and dependency checks run alongside that sequence. Any failed check blocks Docker. Trivy scans both images and blocks fixable HIGH or CRITICAL findings. See Jenkins test results and archived reports for details.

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
