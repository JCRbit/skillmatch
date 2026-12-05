#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT="skillmatch-clean-${GITHUB_RUN_ID:-local}-$$"
ENV_FILE="$(mktemp)"
BASE_PORT=$((20000 + ($$ % 20000)))
API_PORT="$BASE_PORT"
DB_PORT="$((BASE_PORT + 1))"
WEB_PORT="$((BASE_PORT + 2))"

cat >"$ENV_FILE" <<ENV
POSTGRES_DB=skillmatch_clean
POSTGRES_USER=skillmatch
POSTGRES_PASSWORD=clean-install-only
SKILLMATCH_AUTH_SERVICE_SECRET=clean-install-secret-0123456789abcdef
SKILLMATCH_AUDIT_PSEUDONYM_KEY=clean-install-audit-key-0123456789abcdef
API_PORT=${API_PORT}
DB_PORT=${DB_PORT}
WEB_PORT=${WEB_PORT}
ENV

compose() {
    docker compose --project-name "$PROJECT" --file "$ROOT/compose.yaml" --env-file "$ENV_FILE" "$@"
}

cleanup() {
    compose down --volumes --remove-orphans >/dev/null 2>&1 || true
    rm -f "$ENV_FILE"
}
trap cleanup EXIT INT TERM

wait_for_url() {
    local url="$1"
    local attempt
    for attempt in $(seq 1 60); do
        if curl --fail --silent --show-error "$url" >/dev/null 2>&1; then
            return 0
        fi
        sleep 2
    done
    echo "Timed out waiting for $url" >&2
    compose ps
    compose logs --tail=80 api db web >&2 || true
    return 1
}

cd "$ROOT"
echo "Starting clean Compose project ${PROJECT}"
compose up --build --detach

echo "Applying database migrations"
compose exec --no-TTY api alembic upgrade head

API_URL="http://127.0.0.1:${API_PORT}"
WEB_URL="http://127.0.0.1:${WEB_PORT}"
wait_for_url "$API_URL/ready"
wait_for_url "$WEB_URL/"

echo "Validating and loading the versioned synthetic dataset"
compose exec --no-TTY api python -m skillmatch.cli.seed \
    --dataset /app/data/synthetic/v1 --dry-run
compose exec --no-TTY api python -m skillmatch.cli.seed \
    --dataset /app/data/synthetic/v1

echo "Checking idempotence: a second load must create no rows"
compose exec --no-TTY api python -m skillmatch.cli.seed \
    --dataset /app/data/synthetic/v1 |
    python -c 'import json, sys; report=json.load(sys.stdin); created={name: row["created"] for name, row in report["entities"].items() if row["created"]}; assert not created, f"seed created rows on repeat: {created}"; print("Second seed created no rows.")'

echo "Checking operational endpoints"
curl --fail --silent --show-error "$API_URL/health"
curl --fail --silent --show-error "$API_URL/ready"
curl --fail --silent --show-error "$API_URL/version"
echo
echo "Clean install, migrations, seed idempotence, API and frontend checks passed."
