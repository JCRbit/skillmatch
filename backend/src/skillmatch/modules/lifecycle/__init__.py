"""Lifecycle: deletion of data and of the copies derived from it (FR-019).

Depends only on the audit module. Modules that own data (candidates) depend on this one to request
deletions and to implement the destinations that clean their data; this module never imports them.
"""

from skillmatch.modules.lifecycle.errors import (
    DeletionJobNotRetryableError,
    LifecycleConfigurationError,
)
from skillmatch.modules.lifecycle.models import (
    DEFAULT_MAX_ATTEMPTS,
    DeletionJob,
    DeletionJobTarget,
    FailureCode,
    JobKind,
    JobState,
    PurgeScope,
    TargetState,
)
from skillmatch.modules.lifecycle.outbox import LifecycleOutbox
from skillmatch.modules.lifecycle.ports import DerivedIndexPort, PurgeRequest, Verification
from skillmatch.modules.lifecycle.processor import (
    DEFAULT_LEASE,
    DeletionProcessor,
    RunSummary,
    default_backoff,
)
from skillmatch.modules.lifecycle.schemas import (
    DeletionJobPage,
    DeletionJobRead,
    DeletionTargetRead,
    LifecycleSummary,
)
from skillmatch.modules.lifecycle.service import LifecycleAdminService

__all__ = [
    "DEFAULT_LEASE",
    "DEFAULT_MAX_ATTEMPTS",
    "DeletionJob",
    "DeletionJobNotRetryableError",
    "DeletionJobPage",
    "DeletionJobRead",
    "DeletionJobTarget",
    "DeletionProcessor",
    "DeletionTargetRead",
    "DerivedIndexPort",
    "FailureCode",
    "JobKind",
    "JobState",
    "LifecycleAdminService",
    "LifecycleConfigurationError",
    "LifecycleOutbox",
    "LifecycleSummary",
    "PurgeRequest",
    "PurgeScope",
    "RunSummary",
    "TargetState",
    "Verification",
    "default_backoff",
]
