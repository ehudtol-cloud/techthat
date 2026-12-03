import logging

from fastapi import APIRouter, HTTPException, Request

from app.auth.ratelimit import limiter
from app.config import get_settings
from app.schemas.auth import OkOut
from app.schemas.contact import ContactIn
from app.services import email as email_service

router = APIRouter(tags=["contact"])

CONTACT_LIMIT = "5/minute"
logger = logging.getLogger("app.contact")


@router.post("/contact", response_model=OkOut)
@limiter.limit(CONTACT_LIMIT)
async def send_contact_message(request: Request, payload: ContactIn) -> OkOut:
    """Emails a visitor's message to the site contact address.

    The sender's address is written in the body, not the headers, so the reply address cannot inject headers.
    Input: name, email, message.
    Output: {"ok": true} once the email is handed to the sender.
    Errors: 422 for invalid input. 429 when rate limited. 503 when the email could not be sent.
    """
    try:
        await email_service.get_email_sender().send(
            to=get_settings().contact_email,
            subject="TechThat contact form message",
            text=f"From: {payload.name} <{payload.email}>\n\n{payload.message}",
        )
    except Exception:
        logger.exception("contact message could not be sent")
        raise HTTPException(status_code=503, detail="Message could not be sent")
    return OkOut()
