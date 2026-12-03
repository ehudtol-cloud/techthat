import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.config import get_settings

logger = logging.getLogger("app.email")


class EmailSender(Protocol):
    async def send(self, to: str, subject: str, text: str) -> None:
        """Sends a plain-text email. Errors: raises on delivery failure."""
        ...


class ConsoleEmailSender:
    """Development sender. Logs the message instead of sending it."""

    async def send(self, to: str, subject: str, text: str) -> None:
        logger.info("email to=%s subject=%r body=%s", to, subject, text)


class SmtpEmailSender:
    """Sends mail over SMTP. The blocking client runs in a worker thread."""

    def __init__(self) -> None:
        settings = get_settings()
        self._host = settings.smtp_host
        self._port = settings.smtp_port
        self._user = settings.smtp_user
        self._password = settings.smtp_password
        self._starttls = settings.smtp_use_starttls
        self._from = settings.smtp_from or settings.smtp_user or "VibeDir <no-reply@vibedir.local>"

    async def send(self, to: str, subject: str, text: str) -> None:
        message = EmailMessage()
        message["From"] = self._from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(text)
        await asyncio.to_thread(self._send_blocking, message)

    def _send_blocking(self, message: EmailMessage) -> None:
        with smtplib.SMTP(self._host, self._port, timeout=10) as smtp:
            if self._starttls:
                smtp.starttls()
            if self._user:
                smtp.login(self._user, self._password)
            smtp.send_message(message)


def get_email_sender() -> EmailSender:
    """Returns the SMTP sender when SMTP_HOST is set, otherwise the console sender."""
    if get_settings().smtp_host:
        return SmtpEmailSender()
    return ConsoleEmailSender()
