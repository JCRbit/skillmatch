"""Errors of the audit module."""


class AuditImmutableError(RuntimeError):
    """An attempt was made to change or delete an audit event.

    Audit events are append-only. This is a programming error, not a user error, so it is never
    mapped to an HTTP response: it surfaces as a server error and is logged.
    """
