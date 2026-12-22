# Run EcoCollect with Docker Compose

Open PowerShell in the repository root, the folder containing `docker-compose.yml`.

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

[Sign in and try a booking](../README.md#sign-in-and-try-a-booking) ? [All setup options](../README.md#choose-how-to-run-ecocollect)
