#!/usr/bin/env bash
set -euo pipefail

# Q-04 prep: local demo smoke checklist/script (draft).
# Usage: ./scripts/demo_smoke.sh [dataset]
# Default dataset: /app/data/synthetic/v1 (inside docker compose api service)

DATASET="${1:-/app/data/synthetic/v1}"
COMPOSE="docker compose"

echo "==> [1/6] Build and start stack"
$COMPOSE up -d --build

echo "==> [2/6] Wait for API health"
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null; then
    echo "API healthy"
    break
  fi
  sleep 2
  if [ "$i" -eq 30 ]; then
    echo "API did not become healthy in time" >&2
    exit 1
  fi
done

echo "==> [3/6] Run migrations"
$COMPOSE exec -T api alembic upgrade head

echo "==> [4/6] Seed synthetic dataset (dry-run then apply)"
$COMPOSE exec -T api python -m skillmatch.cli.seed --dataset "$DATASET" --dry-run
$COMPOSE exec -T api python -m skillmatch.cli.seed --dataset "$DATASET"

echo "==> [5/6] Check endpoints"
curl -fsS http://127.0.0.1:8000/health
echo
curl -fsS http://127.0.0.1:8000/ready
echo
curl -fsS http://127.0.0.1:8000/version
echo

echo "==> [6/6] Smoke complete"
echo "Next: run the manual demo flow 3 times and record results for Q-04."
