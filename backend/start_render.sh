#!/bin/sh
set -eu

# Render supplies a driver-neutral PostgreSQL URL; SQLAlchemy's async engine needs asyncpg.
database_url="${SKILLMATCH_DATABASE_URL:-${DATABASE_URL:-}}"
if [ -z "$database_url" ]; then
    echo "A Render PostgreSQL connection URL must be configured." >&2
    exit 1
fi

case "$database_url" in
    postgres://*)
        export SKILLMATCH_DATABASE_URL="postgresql+asyncpg://${database_url#postgres://}"
        ;;
    postgresql://*)
        export SKILLMATCH_DATABASE_URL="postgresql+asyncpg://${database_url#postgresql://}"
        ;;
    *)
        export SKILLMATCH_DATABASE_URL="$database_url"
        ;;
esac

alembic upgrade head
exec uvicorn skillmatch.app:create_app --factory --host 0.0.0.0 --port "${PORT:-10000}"
