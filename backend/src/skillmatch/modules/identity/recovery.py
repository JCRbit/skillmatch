"""Email verification and password reset flows."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.core.config import Settings
from skillmatch.modules.identity.email import send_auth_email
from skillmatch.modules.identity.models import (
    AuthEmailVerificationToken,
    AuthPasswordResetToken,
    User,
)
from skillmatch.modules.identity.passwords import PasswordHasher


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _new_token() -> str:
    return secrets.token_urlsafe(32)


@dataclass(frozen=True, slots=True)
class IssuedActionToken:
    """Raw one-time token and its expiry."""

    raw: str
    expires_at: datetime


async def issue_email_verification(
    session: AsyncSession, settings: Settings, user: User
) -> IssuedActionToken:
    """Create and persist an email verification token."""
    raw = _new_token()
    token = AuthEmailVerificationToken(
        user_id=user.id,
        token_hash=_hash_token(raw),
        expires_at=_utc_now() + timedelta(seconds=settings.email_verification_ttl_seconds),
    )
    session.add(token)
    await session.flush()
    return IssuedActionToken(raw=raw, expires_at=token.expires_at)


async def issue_password_reset(
    session: AsyncSession, settings: Settings, user: User
) -> IssuedActionToken | None:
    """Issue a reset token only for accounts that already have a password configured."""
    if not user.password_hash:
        return None
    raw = _new_token()
    token = AuthPasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw),
        expires_at=_utc_now() + timedelta(seconds=settings.password_reset_ttl_seconds),
    )
    session.add(token)
    await session.flush()
    return IssuedActionToken(raw=raw, expires_at=token.expires_at)


async def confirm_email_verification(session: AsyncSession, raw_token: str) -> User | None:
    """Mark email as verified when token is valid."""
    now = _utc_now()
    stmt = select(AuthEmailVerificationToken).where(
        AuthEmailVerificationToken.token_hash == _hash_token(raw_token)
    )
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None or row.used_at is not None or _as_utc(row.expires_at) <= now:
        return None
    user = await session.get(User, row.user_id)
    if user is None:
        return None
    row.used_at = now
    if user.email_verified_at is None:
        user.email_verified_at = now
    await session.flush()
    return user


async def confirm_password_reset(
    session: AsyncSession,
    *,
    raw_token: str,
    new_password: str,
    hasher: PasswordHasher,
) -> User | None:
    """Reset password and rotate token version when token is valid."""
    now = _utc_now()
    stmt = select(AuthPasswordResetToken).where(
        AuthPasswordResetToken.token_hash == _hash_token(raw_token)
    )
    row = (await session.execute(stmt)).scalar_one_or_none()
    if row is None or row.used_at is not None or _as_utc(row.expires_at) <= now:
        return None
    user = await session.get(User, row.user_id)
    if user is None:
        return None
    row.used_at = now
    user.password_hash = await hasher.hash_async(new_password)
    user.token_version = getattr(user, "token_version", 0) + 1
    await session.flush()
    return user


def send_verification_email(*, settings: Settings, to_email: str, raw_token: str) -> None:
    """Send email verification link."""
    base = settings.frontend_base_url.rstrip("/")
    path = "/verify-email?token="
    link = f"{base}{path}{raw_token}"
    body = (
        "Verifica tu correo en SkillMatch / Verify your SkillMatch email\n\n"
        f"ES: Abre este enlace para verificar tu cuenta:\n{link}\n"
        f"EN: Open this link to verify your account:\n{link}\n\n"
        "Si no solicitaste esta acci?n, ignora este mensaje. / "
        "If you did not request this, ignore this message."
    )
    send_auth_email(
        settings=settings,
        to_email=to_email,
        subject="Verifica tu correo / Verify your email",
        text_body=body,
    )


def send_password_reset_email(*, settings: Settings, to_email: str, raw_token: str) -> None:
    """Send password reset link."""
    base = settings.frontend_base_url.rstrip("/")
    path = "/reset-password?token="
    link = f"{base}{path}{raw_token}"
    body = (
        "Restablece tu contrase?a en SkillMatch / "
        "Reset your SkillMatch password\n\n"
        f"ES: Abre este enlace para restablecer tu contrase?a:\n{link}\n"
        f"EN: Open this link to reset your password:\n{link}\n\n"
        "Si no solicitaste esta acci?n, ignora este mensaje. / "
        "If you did not request this, ignore this message."
    )
    send_auth_email(
        settings=settings,
        to_email=to_email,
        subject="Restablece tu contrase?a / Reset your password",
        text_body=body,
    )
