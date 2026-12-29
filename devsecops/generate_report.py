import json
import os
import html
from pathlib import Path
from datetime import datetime
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
OUTPUT = REPORTS / "html"

OUTPUT.mkdir(parents=True, exist_ok=True)


def escape(value):
    return html.escape(str(value))


def read_json(filename):
    try:
        return json.loads(
            (REPORTS / filename).read_text(encoding="utf-8-sig")
        )
    except (OSError, ValueError):
        return None


def metric(label, value):
    return f"""
    <div class="card">
        <p>{escape(label)}</p>
        <h2>{escape(value)}</h2>
    </div>
    """


def section(title, content):
    return f"""
    <section>
        <h2>{escape(title)}</h2>
        {content}
    </section>
    """


def table(headers, rows):
    result = "<table><tr>"
    for header in headers:
        result += f"<th>{escape(header)}</th>"

    result += "</tr>"

    for row in rows:
        result += "<tr>"
        for value in row:
            result += f"<td>{escape(value)}</td>"
        result += "</tr>"

    return result + "</table>"


def report_link(filename):
    if (REPORTS / filename).is_file():
        return (
            f'<a href="../artifact/reports/{escape(filename)}">'
            f'View {escape(filename)}</a>'
        )

    return "Report not generated"


# Application testing

test_rows = []
total = passed = failed = errors = skipped = "N/A"

try:
    root = ET.parse(REPORTS / "tests.xml").getroot()
    cases = root.findall(".//testcase")

    total = len(cases)
    passed = failed = errors = skipped = 0

    for case in cases:
        if case.find("failure") is not None:
            result = "Failed"
            failed += 1
        elif case.find("error") is not None:
            result = "Error"
            errors += 1
        elif case.find("skipped") is not None:
            result = "Skipped"
            skipped += 1
        else:
            result = "Passed"
            passed += 1

        test_rows.append([
            case.get("name", ""),
            result,
            case.get("time", "")
        ])

except (OSError, ET.ParseError):
    pass


# Python code coverage

coverage = "N/A"

try:
    root = ET.parse(REPORTS / "coverage.xml").getroot()
    coverage = f"{float(root.attrib['line-rate']) * 100:.2f}%"
except (OSError, ET.ParseError, ValueError, KeyError):
    pass


# Security reports

bandit = read_json("bandit.json")
pip_audit = read_json("pip-audit.json")
npm_audit = read_json("npm-audit.json")
safety = read_json("safety.json")

bandit_count = "N/A"
pip_count = "N/A"
npm_count = "N/A"

if isinstance(bandit, dict):
    results = bandit.get("results")
    if isinstance(results, list):
        bandit_count = len(results)

if isinstance(pip_audit, dict):
    dependencies = pip_audit.get("dependencies")
    if isinstance(dependencies, list):
        pip_count = sum(
            len(dep.get("vulns", []))
            for dep in dependencies
        )

if isinstance(npm_audit, dict):
    npm_count = (
        npm_audit.get("metadata", {})
        .get("vulnerabilities", {})
        .get("total", "N/A")
    )


# Docker image vulnerability scanning

def trivy_count(filename):
    data = read_json(filename)

    if not isinstance(data, dict):
        return "N/A"

    results = data.get("Results")

    if not isinstance(results, list):
        return "N/A"

    return sum(
        len(result.get("Vulnerabilities") or [])
        for result in results
    )


backend_vulnerabilities = trivy_count("trivy-backend.json")
frontend_vulnerabilities = trivy_count("trivy-frontend.json")


# Kubernetes monitoring

health = "Not verified"
pod_rows = []

try:
    monitoring = (REPORTS / "monitoring.txt").read_text(
        encoding="utf-8",
        errors="replace"
    )

    if "Application health: OK" in monitoring:
        health = "Internal health check passed"

    elif "Application health check FAILED" in monitoring:
        health = "Health check failed"

    for line in monitoring.splitlines():
        columns = line.split()

        if len(columns) >= 4 and columns[0].startswith("pod/"):
            pod_rows.append(columns[:4])

except OSError:
    pass


# Build information

build_number = os.getenv("BUILD_NUMBER", "Local")
build_status = os.getenv("REPORT_BUILD_RESULT", "Unknown")
commit = os.getenv("IMAGE_TAG", "Not recorded")


# HTML dashboard

page = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport"
          content="width=device-width, initial-scale=1">

    <title>EcoCollect DevSecOps Report</title>
    <link rel="stylesheet" href="style.css">
</head>

<body>

<header>
    <h1>EcoCollect DevSecOps Dashboard</h1>
    <p>Automated testing, security and deployment report</p>
    <p>Build {escape(build_number)} |
       {escape(datetime.now().strftime("%d-%m-%Y %H:%M"))}</p>
    <p>Commit: {escape(commit)}</p>
</header>

<main>

<h2>Pipeline Overview</h2>

<p>
GitHub → Jenkins → Testing → Security → Docker
→ GHCR → Kubernetes
</p>

<div class="grid">
    {metric("Pipeline Status", build_status)}
    {metric("Total Tests", total)}
    {metric("Tests Passed", passed)}
    {metric("Tests Failed", failed)}
    {metric("Test Errors", errors)}
    {metric("Tests Skipped", skipped)}
    {metric("Python Line Coverage", coverage)}
</div>
"""

page += section(
    "Application Test Cases",
    table(["Test Case", "Result", "Time (Seconds)"], test_rows)
)

page += section(
    "Security Analysis",
    table(
        ["Tool", "Reported Findings", "Detailed Report"],
        [
            ["Bandit", bandit_count, "bandit.json"],
            ["pip-audit", pip_count, "pip-audit.json"],
            ["npm audit", npm_count, "npm-audit.json"],
            [
                "Safety",
                "See report" if safety is not None else "N/A",
                "safety.json"
            ],
            ["Trivy Backend", backend_vulnerabilities,
             "trivy-backend.json"],
            ["Trivy Frontend", frontend_vulnerabilities,
             "trivy-frontend.json"]
        ]
    )
    + """
    <p>Finding counts reflect each scanner's configured scope.
    A successful build does not guarantee zero vulnerabilities.
    N/A means the result was not available.</p>
    """
)

page += section(
    "SonarQube Cloud",
    """
    <p>Code quality, quality gate, duplication,
    maintainability and security analysis.</p>

    <a href="https://sonarcloud.io/project/overview?id=sivakumarkarnati_devsecops">
        Open SonarQube Cloud Dashboard
    </a>
    """
)

page += section(
    "Kubernetes Deployment",
    metric("Application Health", health)
    + table(
        ["Pod", "Ready", "Status", "Restarts"],
        pod_rows
    )
    + """
    <p>Configured local website:</p>
    <a href="http://127.0.0.1:3000">
        Open EcoCollect Application
    </a>
    <p>Windows browser connectivity must be verified separately.</p>
    """
)

files = [
    "tests.xml",
    "coverage.xml",
    "bandit.json",
    "pip-audit.json",
    "npm-audit.json",
    "safety.json",
    "trivy-backend.json",
    "trivy-frontend.json",
    "monitoring.txt"
]

page += section(
    "Detailed Reports",
    "".join(f"<p>{report_link(f)}</p>" for f in files)
)

page += """
<footer>
    EcoCollect | Jenkins Automated DevSecOps Report
    <p>Pipeline status recorded before report publication.</p>
</footer>

</main>
</body>
</html>
"""


# Dashboard styling

css = """
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
}

header {
    background: #064e3b;
    color: white;
    padding: 30px;
    overflow-wrap: anywhere;
}

main {
    max-width: 1300px;
    margin: auto;
    padding: 25px;
}

.grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(190px, 1fr));
    gap: 15px;
}

.card {
    background: white;
    border-radius: 10px;
    padding: 20px;
    border-left: 5px solid #059669;
    box-shadow: 0 2px 6px #dbe3e8;
}

.card h2 {
    color: #047857;
    overflow-wrap: anywhere;
}

section {
    background: white;
    padding: 24px;
    margin: 22px 0;
    border-radius: 10px;
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
}

th {
    background: #064e3b;
    color: white;
}

th, td {
    padding: 14px;
    border-bottom: 1px solid #ddd;
    text-align: left;
}

tr:nth-child(even) {
    background: #f8fafc;
}

a {
    color: #047857;
    font-weight: bold;
}

footer {
    text-align: center;
    padding: 25px;
    color: #64748b;
}
"""

(OUTPUT / "index.html").write_text(page, encoding="utf-8")
(OUTPUT / "style.css").write_text(css, encoding="utf-8")

print("EcoCollect HTML report generated successfully.")
