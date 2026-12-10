"""Google Identity Services ID token verification and account linking."""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.identity.models import (
    AuthOAuthAccount,
    User,
)

GOOGLE_PROVIDER = "google"
ALLOWED_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}
_NONCE_TTL_SECONDS = 300


class GoogleAuthError(ValueError):
    """Invalid Google credential."""


@dataclass
class _NonceEntry:
    expires_at: float
    used: bool = False


class GoogleNonceStore:
    """In-memory one-time nonce store (per process)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: dict[str, _NonceEntry] = {}

    def issue(self) -> str:
        """Issue a one-time nonce."""
        nonce = secrets.token_urlsafe(32)
        now = time.monotonic()
        with self._lock:
            self._sweep(now)
            self._items[nonce] = _NonceEntry(expires_at=now + _NONCE_TTL_SECONDS)
        return nonce

    def consume(self, nonce: str) -> None:
        """Consume a previously issued nonce."""
        now = time.monotonic()
        with self._lock:
            self._sweep(now)
            entry = self._items.get(nonce)
            if entry is None or entry.used or entry.expires_at <= now:
                raise GoogleAuthError("Invalid or expired Google nonce.")
            entry.used = True
            del self._items[nonce]

    def _sweep(self, now: float) -> None:
        if len(self._items) < 1000:
            return
        expired = [k for k, v in self._items.items() if v.used or v.expires_at <= now]
        for k in expired:
            self._items.pop(k, None)


google_nonce_store = GoogleNonceStore()


@dataclass(frozen=True, slots=True)
class GoogleIdentity:
    """Verified identity payload extracted from a Google ID token."""

    subject: str
    email: str | None
    email_verified: bool
    name: str | None


def verify_google_id_token(
    *, credential: str, client_id: str, nonce: str | None = None
) -> GoogleIdentity:
    """Verify a Google ID token and return normalized identity."""
    if not client_id:
        raise GoogleAuthError("Google OAuth is not configured.")
    try:
        payload = id_token.verify_oauth2_token(
            credential, google_requests.Request(), audience=client_id
        )
    except Exception as exc:
        raise GoogleAuthError("Invalid Google credential.") from exc

    issuer = payload.get("iss")
    if issuer not in ALLOWED_ISSUERS:
        raise GoogleAuthError("Invalid Google issuer.")
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise GoogleAuthError("Invalid Google subject.")
    if nonce is not None:
        token_nonce = payload.get("nonce")
        if not isinstance(token_nonce, str) or token_nonce != nonce:
            raise GoogleAuthError("Invalid Google nonce.")
    email = payload.get("email") if isinstance(payload.get("email"), str) else None
    email_verified = payload.get("email_verified") is True
    name = payload.get("name") if isinstance(payload.get("name"), str) else None
    return GoogleIdentity(subject=subject, email=email, email_verified=email_verified, name=name)


async def find_oauth_account(
    session: AsyncSession, *, provider: str, subject: str
) -> AuthOAuthAccount | None:
    """Find OAuth account by provider subject."""
    res = await session.execute(
        select(AuthOAuthAccount).where(
            AuthOAuthAccount.provider == provider, AuthOAuthAccount.provider_subject == subject
        )
    )
    return res.scalar_one_or_none()


async def get_linked_user(session: AsyncSession, account: AuthOAuthAccount) -> User | None:
    """Load the local user linked to an OAuth account."""
    return await session.get(User, account.user_id)


async def has_oauth_provider(session: AsyncSession, *, user_id: int, provider: str) -> bool:
    """Return whether a user has a linked provider account."""
    stmt = select(AuthOAuthAccount.id).where(
        AuthOAuthAccount.user_id == user_id,
        AuthOAuthAccount.provider == provider,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None


async def link_google_account(
    session: AsyncSession, *, user: User, identity: GoogleIdentity
) -> AuthOAuthAccount:
    """Link a Google identity to a local user, enforcing uniqueness."""
    existing = await find_oauth_account(session, provider=GOOGLE_PROVIDER, subject=identity.subject)
    if existing is not None:
        if existing.user_id != user.id:
            raise GoogleAuthError("This Google account is already linked to another user.")
        return existing
    account = AuthOAuthAccount(
        user_id=user.id,
        provider=GOOGLE_PROVIDER,
        provider_subject=identity.subject,
        email=identity.email,
        email_verified=identity.email_verified,
    )
    session.add(account)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise GoogleAuthError("This Google account is already linked to another user.") from exc
    return account
