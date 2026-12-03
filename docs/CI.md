# Continuous integration

The pipeline lives in `.github/workflows/ci.yml` and runs on every pull request, on pushes to
`main` and on demand (`workflow_dispatch`). A pull request can only be merged when the single
required check **`CI · gate`** is green; that check succeeds only if every job below succeeded.

## Jobs

| Job (check name) | What it verifies | Run it locally |
|---|---|---|
| `Docs · enlaces internos` | Internal Markdown links resolve | — |
| `Security · escaneo heurístico de secretos` | Fast regex scan for well-known secret formats | — |
| `Security · gitleaks` | Full Git history scanned for secrets | `gitleaks detect --source .` |
| `Code · lint y tests` | Backend: ruff, format, mypy (strict), pytest + coverage ≥ 85 %. Frontend: lint, type check, unit tests, build | see below |
| `Audit · dependency vulnerabilities` | Known CVEs in locked **runtime** dependencies (`pip-audit`, `npm audit --audit-level=high`) | see below |
| `Database · migrations on a temporary database` | `alembic upgrade head`, `downgrade base`, `upgrade head` and `alembic check` on a throwaway PostgreSQL | see below |
| `Infra · compose config and API/web image build` | `docker compose config` is valid; the API development image builds; the API **production** image builds and passes `scripts/smoke_test_image.sh`; the **web** image builds and passes `scripts/smoke_test_web_image.sh`; the demo stack (`deploy/compose.demo.yaml`, with and without the TLS overlay) is valid and rejects Compose configuration when the required authentication secret is missing; the deployment scripts pass `shellcheck` and `scripts/test_deploy.sh` | `docker compose config -q && docker compose build api`, then the production commands below |
| `Contract · compatibilidad` | `backend/openapi.json` is not stale; the published contract (`docs/api/openapi-v1.json`) loses nothing a consumer relies on; the mocks in `docs/api/examples/` follow it (`C-01`) | see below |
| `E2E · camino feliz candidato y empresa` | Playwright drives both authenticated dashboards against a fresh PostgreSQL database and verifies contact remains private until candidate approval | see below |
| `CI · gate` | Aggregates all of the above; the only check that needs to be required | — |

The `gate` job runs after all constituent jobs and requires every result to be `success`. A failed or skipped job therefore blocks the aggregate check instead of allowing the pull request to pass silently.
Jobs whose required components are not configured print a `notice` annotation and skip their
steps, so a skipped step is always visible in the run summary instead of passing silently.

### Local equivalents

```bash
# Backend (from backend/)
uv sync --locked
uv run ruff check . && uv run ruff format --check . && uv run mypy
uv run pytest --cov --cov-report=term-missing

# Contract C-01 (from backend/)
uv run python scripts/export_openapi.py --check
uv run python scripts/check_contract_compatibility.py
uv run python scripts/generate_contract_examples.py --check

# Dependency audit (from backend/)
uv export --locked --no-dev --no-emit-project --format requirements-txt -o /tmp/requirements.txt
uvx pip-audit --strict --no-deps --disable-pip --requirement /tmp/requirements.txt

# Frontend (from frontend/)
npm ci && npm run lint && npm run typecheck --if-present && npm test && npm run build
npm audit --omit=dev --audit-level=high

# Browser journey (from frontend/, with a fresh PostgreSQL DB and API on :8000)
npx playwright install chromium
npm run test:e2e

# Production image (from the repository root; needs Docker and curl)
docker build backend --target production --build-arg GIT_SHA="$(git rev-parse HEAD)" --tag skillmatch-api:local
bash scripts/smoke_test_image.sh skillmatch-api:local "$(git rev-parse HEAD)"

# Web image and deployment scripts (task P-07)
docker build frontend --build-arg GIT_SHA="$(git rev-parse HEAD)" --tag skillmatch-web:local
bash scripts/smoke_test_web_image.sh skillmatch-web:local "$(git rev-parse HEAD)"
shellcheck --severity=warning deploy/deploy.sh scripts/smoke_test_deployment.sh scripts/smoke_test_web_image.sh scripts/test_deploy.sh
bash scripts/test_deploy.sh                                   # needs bash, python3, flock, gzip; no Docker

# Migrations (from backend/, with the stack running: docker compose up -d db)
export SKILLMATCH_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/DB
uv run alembic upgrade head && uv run alembic downgrade base && uv run alembic upgrade head
uv run alembic check
```

The E2E scenario creates only synthetic accounts and interests through the API, then publishes the
vacancy in the company dashboard. Its database must be empty: the first profile gets the first
profile id, because self-profile responses intentionally do not expose internal candidate
identifiers. CI provides a fresh, isolated PostgreSQL service.

## Contracts with other tasks

| Task | What the pipeline expects |
|---|---|
| P-02 (frontend) | `frontend/package-lock.json` committed; npm scripts `lint`, `test` (single run, no watch mode) and `build`; compatible with Node 22 (`NODE_VERSION` in `ci.yml`). A separate `typecheck` script is optional: type checking already runs inside `npm run build` (`tsc -b && vite build`) |
| B-01 (data model) | `backend/alembic.ini`; Alembic's `env.py` reads the database URL from `SKILLMATCH_DATABASE_URL` and exposes `target_metadata` so `alembic check` can detect drift |
| P-03 (compose) | `compose.yaml` and `.env.example` at the repository root; `.env.example` must contain placeholders only |

## Publishing the image (task P-06)

`.github/workflows/publish-image.yml` is **not** part of the CI gate: it never runs on pull requests or
pushes, only on demand (`workflow_dispatch`). See [`DEPLOYMENT.md`](DEPLOYMENT.md) for the one-time setup.

| Job | What it does |
|---|---|
| `Verify · main y CI en verde` | Fails unless the run is on `main` and `CI · gate` finished with `success` for the exact commit being published |
| `Publish · build, smoke test y push` | Waits for approval of the `docker-hub` environment, builds the API (`production` target) and web images, smoke-tests both, refuses to overwrite an existing tag and pushes `<namespace>/<repository>:<full commit SHA>` for each (same SHA for both) |

Rules that keep releases traceable: the tag is always the full commit SHA (no `latest`), the image carries the
`org.opencontainers.image.revision` label, and the Docker Hub credentials exist only as secrets of the
`docker-hub` environment, so they are never exposed to pull requests or to the `verify` job.

If you rename the `CI · gate` job, update the check name used by `verify`.

## Required checks and branch protection

Require only `CI · gate`. This aggregate check already blocks merging when any constituent job fails.
Job names are the check names, so renaming a job requires updating the protection rule.

Classic branch protection (needs admin rights). Replace `OWNER/REPO`:

```powershell
@'
{ "strict": true, "contexts": ["CI · gate"] }
'@ | Set-Content -Encoding utf8 required-checks.json

gh api --method PATCH repos/OWNER/REPO/branches/main/protection/required_status_checks --input required-checks.json
gh api repos/OWNER/REPO/branches/main/protection/required_status_checks
```

If the repository uses a **ruleset** instead (the endpoint above returns 404), edit it under
*Settings → Rules → Rulesets → Require status checks to pass* and add `CI · gate`.

`strict: true` forces branches to be up to date with `main` before merging. Set it to `false` if the
rebase overhead outweighs the benefit for the team.

### Verify that a red pull request cannot be merged

1. Create a branch, break one test on purpose and open a regular (non-draft) pull request.
   A draft cannot be merged regardless of its checks, so it would not prove anything.
2. Wait for the run: `CI · gate` must be red and the pull request's merge state must be
   `BLOCKED` (`gh pr view --json mergeStateStatus`). Do not try to merge it.
3. Close the pull request and delete the branch.

If the protection rule does not apply to administrators, an admin can still bypass it. Enable
*Do not allow bypassing the above settings* (classic: *Include administrators*) so the rule holds
for everyone.

## Secret scanning

- `Security · gitleaks` is free for personal accounts. Organisation accounts need a
  `GITLEAKS_LICENSE` repository secret.
- If it reports a harmless placeholder, add a targeted allowlist in `.gitleaks.toml` (one rule or
  path) instead of disabling the job. If the finding is a real credential, **rotate it first**; removing
  it from the latest commit does not remove it from history.

## Dependency updates

`.github/dependabot.yml` opens one grouped pull request per ecosystem every Monday, with
Conventional Commit prefixes (`uv`, `npm`, Docker, Docker Compose and GitHub Actions). GitHub raises
security updates separately and immediately.

## Known limitations

- Actions are pinned to major tags (`@v7` and `@v3`), not to commit SHAs. Pinning to SHAs is
  the stricter option; Dependabot can keep SHA pins up to date.
- `uvx pip-audit` installs the latest `pip-audit` on every run. Pin it (`uvx pip-audit==X.Y.Z`) if
  the tool itself must be reproducible.
- Only runtime dependencies are audited. Development tooling is covered by Dependabot alerts.
- The frontend checks were verified on Node 22 in a clean container (`node:22-alpine`), the version used by CI and by the `web` service in `compose.yaml`.
- The migration job needs `psycopg` and Alembic as project dependencies (task B-01).
- The production image is built for `linux/amd64` only and published without SBOM or provenance attestations; the smoke test checks runtime properties but does not scan the image for CVEs (runtime dependencies are audited separately by the `audit` job).

## Changing the pipeline

1. Keep every new job under `needs:` of `gate`, otherwise it will not block merging.
2. Give every job a `timeout-minutes`.
3. Keep `permissions` minimal; widen them per job, never globally.
4. Document the job and its local equivalent in this file.
