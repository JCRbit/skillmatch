"""Opaque references for audit events: keyed hashes of identifiers, never the identifiers.

An audit event must let an investigator follow one user or one profile across events without
storing who that is. A keyed hash (HMAC-SHA256) gives a stable reference that cannot be reversed
or recomputed without the server key, and the ``kind`` separates the namespaces so the reference
of user 7 is unrelated to the reference of project 7.
"""

import hashlib
import hmac
from typing import Final, Self

from skillmatch.core.config import Environment, Settings

AUDIT_KEY_MIN_LENGTH: Final = 32
"""Minimum length of ``SKILLMATCH_AUDIT_PSEUDONYM_KEY`` in staging and production."""

_INSECURE_DEVELOPMENT_KEY: Final = b"skillmatch-insecure-development-audit-key"
"""Fallback for local development and tests only. It is public, so references computed with it
are not protected: staging and production refuse to use it."""


class AuditConfigurationError(RuntimeError):
    """The audit pseudonymisation key is missing or too weak for this environment."""


class Pseudonymizer:
    """Computes the opaque references stored in ``actor_ref`` and ``resource_ref``."""

    def __init__(self, key: bytes) -> None:
        """Create a pseudonymizer; an empty key is a configuration error."""
        if not key:
            msg = "The audit pseudonymisation key must not be empty."
            raise AuditConfigurationError(msg)
        self._key = key

    @classmethod
    def from_settings(cls, settings: Settings) -> Self:
        """Build the pseudonymizer for the configured environment.

        Raises:
            AuditConfigurationError: Staging or production without a key of at least
                :data:`AUDIT_KEY_MIN_LENGTH` characters.
        """
        key = settings.audit_pseudonym_key.get_secret_value()
        strict = settings.environment in {Environment.STAGING, Environment.PRODUCTION}
        if strict and len(key) < AUDIT_KEY_MIN_LENGTH:
            msg = (
                "SKILLMATCH_AUDIT_PSEUDONYM_KEY must be set to at least "
                f"{AUDIT_KEY_MIN_LENGTH} characters in staging and production."
            )
            raise AuditConfigurationError(msg)
        return cls(key.encode() if key else _INSECURE_DEVELOPMENT_KEY)

    def ref(self, kind: str, identifier: int) -> str:
        """Return the 64-character hexadecimal reference of ``identifier`` within ``kind``."""
        message = f"{kind}:{identifier}".encode()
        return hmac.new(self._key, message, hashlib.sha256).hexdigest()
