import base64
import email
import email.policy
from typing import Any

from email_drafter.guard import GuardedGmail
from tests.fakes import FakeGmailService


def make_message(
    message_id: str = "m1",
    thread_id: str = "t1",
    from_: str = "Alex <alex@example.com>",
    subject: str = "Lunch",
    labels: list[str] | None = None,
    rfc_id: str | None = "<orig@example.com>",
    references: str | None = None,
    body: str = "Are you free for lunch on Friday?",
) -> dict[str, Any]:
    headers = [{"name": "From", "value": from_}, {"name": "Subject", "value": subject}]
    if rfc_id:
        headers.append({"name": "Message-ID", "value": rfc_id})
    if references:
        headers.append({"name": "References", "value": references})
    data = base64.urlsafe_b64encode(body.encode()).decode()
    return {
        "id": message_id,
        "threadId": thread_id,
        "labelIds": labels if labels is not None else ["INBOX"],
        "snippet": body[:40],
        "payload": {
            "mimeType": "text/plain",
            "headers": headers,
            "body": {"data": data},
        },
    }


def make_gmail(message: dict[str, Any] | None = None, thread_messages: list | None = None):
    message = message or make_message()
    thread_id = message.get("threadId", "t1")
    thread = {"id": thread_id, "messages": thread_messages or [message]}
    fake = FakeGmailService(messages={message["id"]: message}, threads={thread_id: thread})
    return fake, GuardedGmail(fake)


def decode_draft(body: dict[str, Any]):
    raw = body["message"]["raw"]
    return email.message_from_bytes(base64.urlsafe_b64decode(raw), policy=email.policy.default)
