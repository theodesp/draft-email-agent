import re
from typing import Any
from urllib.parse import urlsplit

GMAIL_HOST = "gmail.googleapis.com"

_ID = r"[A-Za-z0-9_-]+"

_ALLOWED_REQUESTS = (
    ("GET", re.compile(rf"/gmail/v1/users/me/messages/{_ID}")),
    ("GET", re.compile(rf"/gmail/v1/users/me/threads/{_ID}")),
    ("POST", re.compile(r"/gmail/v1/users/me/drafts")),
)

_MESSAGE_FORMAT = "metadata"
_METADATA_HEADERS = ["From", "Subject", "Message-ID", "References"]


class GuardError(Exception):
    pass


class OperationNotAllowed(GuardError, AttributeError):
    pass


class GuardedHttp:
    def __init__(self, inner: Any) -> None:
        self._inner = inner

    def request(self, uri: str, method: str = "GET", *args: Any, **kwargs: Any) -> Any:
        if not _is_allowed(uri, method):
            raise GuardError(f"request refused: {method} {_without_query(uri)}")
        response, content = self._inner.request(uri, method, *args, **kwargs)
        status = getattr(response, "status", 200)
        if isinstance(status, int) and 300 <= status < 400:
            raise GuardError(f"redirect refused: {status} from {_without_query(uri)}")
        return response, content


def _without_query(uri: str) -> str:
    parts = urlsplit(uri)
    return f"{parts.scheme}://{parts.netloc}{parts.path}"


def _is_allowed(uri: str, method: str) -> bool:
    parts = urlsplit(uri)
    if parts.scheme != "https" or parts.hostname != GMAIL_HOST:
        return False
    wanted = method.upper()
    return any(
        wanted == allowed_method and pattern.fullmatch(parts.path)
        for allowed_method, pattern in _ALLOWED_REQUESTS
    )


class GuardedGmail:
    def __init__(self, service: Any) -> None:
        self._service = service

    def get_message(self, message_id: str) -> dict[str, Any]:
        request = self._service.users().messages().get(
            userId="me",
            id=message_id,
            format=_MESSAGE_FORMAT,
            metadataHeaders=_METADATA_HEADERS,
        )
        return request.execute()

    def get_thread(self, thread_id: str) -> dict[str, Any]:
        request = self._service.users().threads().get(userId="me", id=thread_id, format="full")
        return request.execute()

    def create_draft(self, body: dict[str, Any]) -> dict[str, Any]:
        return self._service.users().drafts().create(userId="me", body=body).execute()

    def __getattr__(self, name: str) -> Any:
        raise OperationNotAllowed(f"operation not allowed: {name}")
