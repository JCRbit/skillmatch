"""Minimal email delivery for auth flows (console default, SMTP optional)."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from skillmatch.core.config import Settings
from skillmatch.core.logging import get_logger

logger = get_logger(__name__)


class EmailDeliveryError(RuntimeError):
    """Raised when an email cannot be delivered."""


def send_auth_email(*, settings: Settings, to_email: str, subject: str, text_body: str) -> None:
    """Send an auth email via SMTP or log it in console mode."""
    mode = (settings.email_delivery_mode or "console").lower()
    if mode == "console":
        # Never log secrets/tokens. Only log metadata for local/dev troubleshooting.
        logger.info("Auth email (console mode)", extra={"to": to_email, "subject": subject})
        return
    if mode == "smtp":
        if not settings.smtp_host:
            raise EmailDeliveryError("SMTP no está configurado.")
        msg = EmailMessage()
        msg["From"] = settings.email_from
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(text_body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            username = settings.smtp_username
            password = settings.smtp_password.get_secret_value()
            if username:
                smtp.login(username, password)
            smtp.send_message(msg)
        return
    raise EmailDeliveryError(f"Modo de email no soportado: {mode}")
