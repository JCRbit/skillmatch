"""Continuous processor of deletion jobs (FR-019): the operational side of the outbox.

Deleting a profile or withdrawing a consent queues a *deletion job* in the request transaction.
This command is what actually works the queue: it claims due jobs, makes every registered
destination purge and verify, and marks a job completed only when all of them confirm.

The API normally runs one pass after a deletion/withdrawal and at startup. This command remains
available for manual recovery or an explicitly operated continuous processor::

    skillmatch-lifecycle --once       # one pass, then exit (manual recovery)
    skillmatch-lifecycle              # optional loop, polling every few seconds

Several instances may run at once: the claim is atomic and every step is idempotent. A crashed
instance loses its lease and its job is claimed again.

Destinations registered today (see :func:`build_adapters`): the candidates' own tables. There is
no external search or vector index, so none is registered, and nothing here claims to purge one.
"""

import argparse
import asyncio
import logging
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from skillmatch.core.config import get_settings
from skillmatch.modules.audit import AuditConfigurationError, Pseudonymizer
from skillmatch.modules.candidates.lifecycle import CandidateResidueAdapter
from skillmatch.modules.lifecycle import DeletionProcessor, DerivedIndexPort
from skillmatch.modules.lifecycle.processor import RunSummary

LOGGER = logging.getLogger("skillmatch.lifecycle")

DEFAULT_INTERVAL_SECONDS = 5.0
DEFAULT_BATCH_SIZE = 20


def build_adapters(session_factory: async_sessionmaker[AsyncSession]) -> list[DerivedIndexPort]:
    """Return the destinations of derived data that exist in this deployment.

    This is the single place to register a new destination (an external index, for example).
    """
    return [CandidateResidueAdapter(session_factory)]


async def _run(args: argparse.Namespace) -> int:
    """Run the processor once or forever."""
    settings = get_settings()
    # Fail fast: processing audits its result, which needs a usable pseudonymisation key.
    Pseudonymizer.from_settings(settings)

    engine = create_async_engine(args.database_url or settings.database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    processor = DeletionProcessor(session_factory, build_adapters(session_factory))
    try:
        if args.once:
            once_summary = await processor.run_once(args.batch_size)
            LOGGER.info("Deletion pass finished: %s", once_summary)
            return 1 if once_summary.dead else 0

        summary: RunSummary | None = None
        while True:
            try:
                summary = await processor.run_once(args.batch_size)
            except Exception as exc:
                # A database outage must not stop the worker: log the type only (a message could
                # contain personal data) and try again after the interval.
                LOGGER.error("Deletion pass failed (%s); retrying.", type(exc).__name__)
                summary = None
            if summary is None or summary.claimed == 0:
                await asyncio.sleep(args.interval)
            else:
                LOGGER.info("Deletion pass finished: %s", summary)
    finally:
        await engine.dispose()


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(description="Process pending deletion jobs.")
    parser.add_argument(
        "--once", action="store_true", help="Run a single pass and exit instead of looping."
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=DEFAULT_INTERVAL_SECONDS,
        help=f"Seconds to wait when the queue is empty (default: {DEFAULT_INTERVAL_SECONDS}).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help=f"Jobs to process per pass (default: {DEFAULT_BATCH_SIZE}).",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Database URL override. Defaults to SKILLMATCH_DATABASE_URL/settings.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint. Exit code 1 means a configuration error or, with ``--once``, dead jobs."""
    logging.basicConfig(level=logging.INFO)
    args = build_parser().parse_args(argv)
    try:
        return asyncio.run(_run(args))
    except AuditConfigurationError as exc:
        LOGGER.error("Cannot start: %s", exc)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
