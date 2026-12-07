"""Application composition root for one-shot lifecycle outbox processing."""

from skillmatch.core.config import get_settings
from skillmatch.core.database import async_session_maker
from skillmatch.core.logging import get_logger
from skillmatch.modules.audit import Pseudonymizer
from skillmatch.modules.candidates.lifecycle import CandidateResidueAdapter
from skillmatch.modules.lifecycle.processor import DeletionProcessor

logger = get_logger(__name__)


async def process_pending_deletions() -> None:
    """Claim and process due deletion jobs once; failures leave jobs retryable in the outbox."""
    try:
        settings = get_settings()
        Pseudonymizer.from_settings(settings)
        processor = DeletionProcessor(
            async_session_maker,
            [CandidateResidueAdapter(async_session_maker)],
        )
        summary = await processor.run_once()
    except Exception:
        # Do not log exception text or traceback; either can contain personal data. The durable
        # outbox row remains pending and the next startup/request will retry it.
        logger.error("Deletion job pass failed; will retry on a later pass.")
        return

    logger.info(
        "Deletion job pass finished",
        extra={
            "claimed": summary.claimed,
            "completed": summary.completed,
            "retried": summary.retried,
            "dead": summary.dead,
        },
    )
