"""Alembic environment configuration for database migrations."""

import os
import sys
from logging.config import fileConfig

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from alembic import context

# --- CAMBIO 1: Importar nuestra Base y la URL ---
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from skillmatch.core.database import DATABASE_URL, Base
from skillmatch.modules.audit.models import AuditEvent  # noqa: F401
from skillmatch.modules.candidates.models import (  # noqa: F401
    CandidateProfile,
    CandidateProject,
    CandidateProjectEvidence,
    CandidateProjectEvidenceAudit,
    CandidateSkill,
)
from skillmatch.modules.companies.models import Company  # noqa: F401
from skillmatch.modules.identity.models import User  # noqa: F401
from skillmatch.modules.interactions.models import Interest, MutualMatch  # noqa: F401
from skillmatch.modules.jobs.models import Vacancy  # noqa: F401
from skillmatch.modules.lifecycle.models import DeletionJob, DeletionJobTarget  # noqa: F401
from skillmatch.modules.matching.models import MatchRun  # noqa: F401

# ------------------------------------------------

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# --- CAMBIO 2: Conectar Alembic con nuestros modelos ---
target_metadata = Base.metadata
# -------------------------------------------------------


def get_sync_database_url() -> str:
    """Convert the application database URL for synchronous Alembic migrations."""
    url = make_url(DATABASE_URL)
    query = dict(url.query)

    if url.drivername == "postgresql+asyncpg":
        url = url.set(drivername="postgresql+psycopg2")

        if "ssl" in query:
            query["sslmode"] = query.pop("ssl")

    elif url.drivername == "sqlite+aiosqlite":
        url = url.set(drivername="sqlite")

    return url.set(query=query).render_as_string(hide_password=False)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    sync_url = get_sync_database_url()

    context.configure(
        url=sync_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    sync_url = get_sync_database_url()
    connectable = create_engine(sync_url)

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
