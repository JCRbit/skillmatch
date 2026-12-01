"""Errors of the lifecycle module."""

from typing import ClassVar

from skillmatch.core.errors import ConflictError


class LifecycleConfigurationError(RuntimeError):
    """The deletion processor was set up in a way that cannot confirm anything."""


class DeletionJobNotRetryableError(ConflictError):
    """Only a dead deletion job can be put back in the queue by hand."""

    code: ClassVar[str] = "deletion_job_not_retryable"
    title: ClassVar[str] = "Deletion job cannot be retried"
