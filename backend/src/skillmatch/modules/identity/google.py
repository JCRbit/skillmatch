"""Google Identity Services ID token verification and account linking."""

from __future__ import annotations

from dataclasses import dataclass

from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.identity.models import ACTIVE_ACCOUNT_STATUS, AuthOAuthAccount, User, UserRole

GOOGLE_PROVIDER = "google"
ALLOWED_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class GoogleAuthError(ValueError):
    """Invalid Google credential."""


@dataclass(frozen=True, slots=True)
class GoogleIdentity:
    subject: str
    email: str | None
    email_verified: bool
    name: str | None


def verify_google_id_token(*, credential: str, client_id: str) -> GoogleIdentity:
    if not client_id:
        raise GoogleAuthError("Google OAuth is not configured.")
    try:
        payload = id_token.verify_oauth2_token(credential, google_requests.Request(), audience=client_id)
    except Exception as exc:
        raise GoogleAuthError("Invalid Google credential.") from exc

    issuer = payload.get("iss")
    if issuer not in ALLOWED_ISSUERS:
        raise GoogleAuthError("Invalid Google issuer.")
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise GoogleAuthError("Invalid Google subject.")
    email = payload.get("email") if isinstance(payload.get("email"), str) else None
    email_verified = payload.get("email_verified") is True
    name = payload.get("name") if isinstance(payload.get("name"), str) else None
    return GoogleIdentity(subject=subject, email=email, email_verified=email_verified, name=name)


async def find_oauth_account(session: AsyncSession, *, provider: str, subject: str) -> AuthOAuthAccount | None:
    res = await session.execute(
        select(AuthOAuthAccount).where(AuthOAuthAccount.provider == provider, AuthOAuthAccount.provider_subject == subject)
    )
    return res.scalar_one_or_none()


async def get_linked_user(session: AsyncSession, account: AuthOAuthAccount) -> User | None:
    return await session.get(User, account.user_id)


async def link_google_account(session: AsyncSession, *, user: User, identity: GoogleIdentity) -> AuthOAuthAccount:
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
