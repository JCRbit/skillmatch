# Demo runbook: clean setup and Render

This runbook uses only synthetic data. It covers a local clean install and a Render-hosted preview;
neither is a production deployment or a claim that the current seed supports a complete business
journey.

## Local clean install

Requirements: Git, Docker Engine/Desktop with Compose v2, and Bash (Git Bash on Windows).

From a fresh clone:

```bash
cp .env.example .env
# Set local-only POSTGRES_PASSWORD and SKILLMATCH_AUTH_SERVICE_SECRET in .env.
docker compose up --build -d
docker compose ps
docker compose exec api alembic upgrade head
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1 --dry-run
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1
docker compose exec api python -m skillmatch.cli.seed --dataset /app/data/synthetic/v1
curl --fail http://localhost:8000/health
curl --fail http://localhost:8000/ready
curl --fail http://localhost:5173/
```

The second applied seed must show `created: 0` for every persisted entity. The seed currently
persists candidate accounts, profiles and skills. Companies, vacancies and projects are validated
but reported as pending; seeded accounts have no password. To demonstrate registration, create
throwaway accounts through the UI. Do not describe the current dataset as a fully populated
candidate-company demo.

Profile deletion and consent withdrawal write the local change, audit event and outbox job in one
database transaction. The API schedules one processor pass after the response and runs another pass
at startup; no worker container or polling loop is required. If the process sleeps before the pass
finishes, the durable job remains pending until the next API startup or deletion trigger. For manual
recovery, run `docker compose exec api skillmatch-lifecycle --once`.

To repeat the CI clean-machine check without touching your normal Compose database:

```bash
bash scripts/verify_clean_install.sh
```

The script creates a unique Compose project and temporary environment file, checks migration,
seed idempotence, API readiness and the frontend, then deletes only its own project and volume.

## Deploy a preview on Render

The repository root contains `render.yaml`, a Render Blueprint defining a static frontend, Docker
API and PostgreSQL database. The API applies Alembic migrations before serving traffic. Its
driver-neutral Render Postgres URL is normalized to SQLAlchemy's `asyncpg` driver. The API allows
browser calls only from the configured frontend origin.

1. Push the reviewed branch to GitHub when you are ready to deploy; this task has not pushed it.
2. In Render, choose **New → Blueprint**, connect `JCRbit/skillmatch`, select the branch containing
   this Blueprint and approve the services declared in `render.yaml`.
3. Keep the service names `skillmatch-api` and `skillmatch-web` if available. The Blueprint uses
   `https://skillmatch-api.onrender.com` for `VITE_API_URL` and
   `https://skillmatch-web.onrender.com` as the API's allowed CORS origin. If Render assigns
   different hostnames, update both corresponding values and redeploy.
4. Render generates `SKILLMATCH_AUTH_SERVICE_SECRET` and `SKILLMATCH_AUDIT_PSEUDONYM_KEY`; keep
   them in Render's secret store. Do not copy them into Git or the local `.env`.
5. Wait for the database, API and static-site deploys to finish. Open the frontend URL and check
   `https://skillmatch-api.onrender.com/health`, `/ready` and `/version`.
6. Create a test account through the app. Do not load real user records or secrets into the demo.

The blueprint sets free plans for a short-lived preview. Render's free web services sleep after
inactivity and can restart. Free Postgres has a 1 GB limit, no backups and expires 30 days after
creation. Do not use this configuration for production or durable user data. Upgrade the database
and web service before relying on persistent data, backups, or always-on availability. A first
Render deployment has not been run as part of this code change.

Render does not run the local Compose seed automatically. This is intentional: the current seed
has no login credentials and does not persist company/vacancy/project records. Use the local seeded
environment for inspection and the Render preview for a fresh registration walkthrough.

## Shutdown and reset

To stop local services but keep local data:

```bash
docker compose down
```

To delete the local database volume as well (irreversible for that local database):

```bash
docker compose down --volumes
```

For a Render preview, use the service dashboard to suspend or delete the resources when finished;
deleting the Postgres resource deletes its stored data.
