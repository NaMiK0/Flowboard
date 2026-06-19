
import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


async def send_email(*, to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    try:
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            use_tls=settings.SMTP_USE_TLS,
        )
        logger.info("Email sent to %s (subject=%r)", to, subject)
    except Exception:  # noqa: BLE001 — background task must not propagate
        logger.exception("Failed to send email to %s", to)


async def send_assignee_email(*, email: str, card_title: str, board_title: str) -> None:
    await send_email(
        to=email,
        subject=f"You were assigned to «{card_title}»",
        body=(
            f"Hi,\n\n"
            f"You have been assigned to the card «{card_title}» "
            f"on the board «{board_title}».\n\n"
            f"— {settings.EMAILS_FROM_NAME}"
        ),
    )
