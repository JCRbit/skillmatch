# SkillMatch runbook: local setup and Railway deployment

This runbook uses only synthetic data. It covers a local clean install and the operation of the Railway deployment. Railway is the current deployed environment; this does not mean that backup, database recovery or rollback procedures have all been tested.

The current seed persists candidate accounts, profiles and skills. Companies, vacancies and projects are validated but reported as pending. Seeded accounts have no password. Do not describe the current dataset as a fully populated candidate-company demo.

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

The second applied seed must show `created: 0` for every persisted entity. The seed currently persists candidate accounts, profiles and skills. Companies, vacancies and projects are validated but reported as pending; seeded accounts have no password. To demonstrate registration, create throwaway accounts through the UI. Do not describe the current dataset as a fully populated candidate-company demo.

Profile deletion and consent withdrawal write the local change, audit event and outbox job in one database transaction. The API schedules one processor pass after the response and runs another pass at startup; no worker container or polling loop is required. If the process sleeps before the pass finishes, the durable job remains pending until the next API startup or deletion trigger. For manual recovery, run:

    docker compose exec api skillmatch-lifecycle --once

To repeat the CI clean-machine check without touching your normal Compose database:

    bash scripts/verify_clean_install.sh

The script creates a unique Compose project and temporary environment file, checks migration, seed idempotence, API readiness and the frontend, then deletes only its own project and volume.

## Deploy and operate on Railway

Railway is the current deployment platform for SkillMatch.

The deployed application URLs are:

- Frontend: <https://skillmatch-web.up.railway.app/>
- Backend: <https://api-skillmatch.up.railway.app/>

The deployment was verified during Sprint Review C. The deployed commit recorded at that verification was `344d890098132ebca531d5703ff357fba4b9fe0a`. The backend health and readiness endpoints were checked, and `/ready` returned `status: ok`, including the database readiness check. These checks document the state observed at that time; they do not guarantee that a later deployment is healthy.

### Deployment verification

After a deployment, open the frontend and check the backend endpoints:

- Frontend: <https://skillmatch-web.up.railway.app/>
- Backend health: <https://api-skillmatch.up.railway.app/health>
- Backend readiness: <https://api-skillmatch.up.railway.app/ready>
- Backend version: <https://api-skillmatch.up.railway.app/version>

Confirm that:

1. The frontend loads without an application error.
2. `/health` responds successfully.
3. `/ready` responds successfully and reports `status: ok`.
4. The readiness response confirms that the database is available.
5. `/version` reports the expected deployed version.
6. The frontend can communicate with the backend and the browser console shows no CORS errors.

If any check fails, treat the deployment as not verified. Check the relevant service's deployment logs and runtime logs in Railway before considering the deployment healthy.


## Rollback and database recovery

### Application rollback

If a Railway deployment causes an application failure:

1. Open the SkillMatch project in Railway.
2. Select the affected service (`frontend` or `backend`).
3. Open **Deployments**.
4. Locate the last known successful deployment.
5. Open its actions menu and select **Rollback**, if the option is available for that deployment.
6. Confirm the operation.
7. Wait until Railway completes the rollback.

After rollback, verify:

- Frontend: <https://skillmatch-web.up.railway.app/>
- Backend health: <https://api-skillmatch.up.railway.app/health>
- Backend readiness: <https://api-skillmatch.up.railway.app/ready>
- Backend version: <https://api-skillmatch.up.railway.app/version>

Check compatibility between the frontend and backend after rollback. Rolling back only one service may leave the application running with incompatible frontend and backend versions. If the failure involves an API contract or a coordinated application change, assess both services and roll them back to compatible deployments.

A successful application rollback does not reverse database migrations or restore database contents.

### Database backup and recovery

Application rollback and database recovery are separate operations. Rolling back a Railway application deployment must not be treated as a database restore.

Before relying on Railway database recovery:

1. Open the PostgreSQL service in the Railway project.
2. Inspect the database's available backup and recovery configuration.
3. Confirm whether backups or point-in-time recovery (PITR) are enabled for the current plan.
4. Check the effective retention period and the available recovery points.
5. Document the actual restore procedure and the impact on the current database.

Do not assume that backups or PITR are enabled, or that a particular retention period applies. These settings must be confirmed in the Railway project.

A controlled database restoration has not yet been verified as part of this runbook. Until that test has been completed, database recovery must be considered an operational limitation. Do not claim that database restoration has been tested.

Before any restore operation, identify the intended recovery point and assess the potential loss of data written after that point. Coordinate the recovery with the application version and its database schema. Verify database readiness and application behavior after the restoration.

### Synthetic data and registration

The current seed is not automatically run as part of the Railway deployment. It currently does not persist company, vacancy or project records, and seeded accounts have no password. Use the application's registration flow to create a test account when checking the deployed application.

Do not load real user records, credentials or other sensitive data into this environment.

## Alternative deployment configuration: Render

The repository contains a `render.yaml` Blueprint defining a static frontend, Docker API and PostgreSQL database. This is an alternative deployment configuration retained in the repository; it is not the current SkillMatch deployment platform.

The Blueprint describes Render-specific configuration, including the API, frontend, database, CORS origin and environment variables. Its presence does not mean that a current Render deployment exists or that its deployment procedure has been verified.

Do not use the Render Blueprint instructions as the procedure for deploying or operating the Railway environment.

## Alternative deployment implementation: Docker Compose and host deployment

The repository also contains a Docker Compose/Caddy-based deployment implementation under `deploy/`. Its deployment, rollback and seed commands apply to that host-based deployment approach. They are not Railway commands and must not be used as Railway rollback or database recovery instructions.

For the host deployment procedure and its limitations, see [`DEPLOYMENT.md`](DEPLOYMENT.md).

## Shutdown and reset

To stop local services but keep local data:

   ```bash
    docker compose down
   ```

To delete the local database volume as well (irreversible for that local database):

   ```bash
    docker compose down --volumes
   ```

These commands affect the local Compose environment only. They do not stop, reset or delete Railway services or data.

Manage the Railway services through the Railway project dashboard. Do not delete or reset the Railway PostgreSQL service as part of routine cleanup: deleting the database resource can delete its stored data. Confirm the impact and recovery options before making any destructive change.
