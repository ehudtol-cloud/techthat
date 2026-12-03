import pytest

from app.services import email as email_service

pytestmark = pytest.mark.anyio

VALID = {"name": "Erin", "email": "erin@example.com", "message": "Hello there"}


class RecordingSender:
    """Stands in for the email sender so tests can read what would be emailed."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def send(self, to: str, subject: str, text: str) -> None:
        self.sent.append({"to": to, "subject": subject, "text": text})


@pytest.fixture
def mailbox(monkeypatch) -> RecordingSender:
    sender = RecordingSender()
    monkeypatch.setattr(email_service, "get_email_sender", lambda: sender)
    return sender


async def test_contact_sends_message_to_site_address(client, mailbox):
    response = await client.post("/api/contact", json=VALID)

    assert response.status_code == 200
    assert len(mailbox.sent) == 1
    assert mailbox.sent[0]["to"] == "ehudtol@gmail.com"
    assert "erin@example.com" in mailbox.sent[0]["text"]
    assert "Hello there" in mailbox.sent[0]["text"]


async def test_contact_rejects_invalid_email(client, mailbox):
    response = await client.post("/api/contact", json={**VALID, "email": "not-an-email"})

    assert response.status_code == 422
    assert mailbox.sent == []


async def test_contact_rejects_blank_message(client, mailbox):
    response = await client.post("/api/contact", json={**VALID, "message": "   "})

    assert response.status_code == 422
    assert mailbox.sent == []


async def test_contact_reports_delivery_failure(client, monkeypatch):
    class FailingSender:
        async def send(self, to: str, subject: str, text: str) -> None:
            raise RuntimeError("smtp unavailable")

    monkeypatch.setattr(email_service, "get_email_sender", lambda: FailingSender())

    response = await client.post("/api/contact", json=VALID)

    assert response.status_code == 503
