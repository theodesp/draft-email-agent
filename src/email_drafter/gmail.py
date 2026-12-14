import base64
import re
from email.message import EmailMessage
from typing import Any

from googleapiclient.discovery import build

from email_drafter.guard import GuardedHttp

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
]

_REPLY_PREFIX = re.compile(r"^\s*re\s*:\s*", re.IGNORECASE)


def service_from_http(http: Any) -> Any:
    return build("gmail", "v1", http=GuardedHttp(http), static_discovery=True, cache_discovery=False)


def build_service(credentials: Any) -> Any:
    import google_auth_httplib2
    import httplib2

    base = httplib2.Http()
    base.follow_redirects = False
    return service_from_http(google_auth_httplib2.AuthorizedHttp(credentials, http=base))


def _one_line(value: str) -> str:
    return " ".join(value.split())


def reply_subject(original: str) -> str:
    subject = _one_line(original)
    while _REPLY_PREFIX.match(subject):
        subject = _REPLY_PREFIX.sub("", subject, count=1)
    return f"Re: {subject.strip()}"


def build_reply_body(
    to_address: str,
    original_subject: str,
    original_message_id: str | None,
    original_references: str | None,
    thread_id: str,
    text: str,
) -> dict[str, Any]:
    message = EmailMessage()
    message["To"] = to_address
    message["Subject"] = reply_subject(original_subject)
    if original_message_id:
        original_message_id = _one_line(original_message_id)
        message["In-Reply-To"] = original_message_id
        references = f"{_one_line(original_references)} {original_message_id}" if original_references else original_message_id
        message["References"] = references
    message.set_content(text)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
    return {"message": {"raw": raw, "threadId": thread_id}}
