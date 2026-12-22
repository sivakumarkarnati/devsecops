# Run EcoCollect with Flask and Vite

Open PowerShell in the repository root, the folder containing `docker-compose.yml`.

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

[Sign in and try a booking](../README.md#sign-in-and-try-a-booking) ? [All setup options](../README.md#choose-how-to-run-ecocollect)
