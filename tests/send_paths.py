from collections.abc import Callable
from typing import Any

from email_drafter.guard import GuardError

HOST = "https://gmail.googleapis.com"

SEND_CALL_NAMES = ["send", "send_message", "send_draft", "messages_send", "drafts_send"]

BATCH_BODY = (
    "--batch_1\r\nContent-Type: application/http\r\n\r\n"
    "POST /gmail/v1/users/me/messages/send\r\n\r\n{}\r\n--batch_1--"
)

SEND_REQUESTS: list[tuple[str, str, str, Any]] = [
    ("messages.send", "POST", f"{HOST}/gmail/v1/users/me/messages/send", "{}"),
    ("messages.send with query", "POST", f"{HOST}/gmail/v1/users/me/messages/send?alt=json", "{}"),
    ("messages.send upload", "POST", f"{HOST}/upload/gmail/v1/users/me/messages/send?uploadType=multipart", "{}"),
    ("messages.send resumable", "POST", f"{HOST}/upload/gmail/v1/users/me/messages/send?uploadType=resumable", "{}"),
    ("drafts.send", "POST", f"{HOST}/gmail/v1/users/me/drafts/send", "{}"),
    ("drafts.send with query", "POST", f"{HOST}/gmail/v1/users/me/drafts/send?alt=json", "{}"),
    ("drafts.send upload", "POST", f"{HOST}/upload/gmail/v1/users/me/drafts/send?uploadType=multipart", "{}"),
    ("drafts.send resumable", "POST", f"{HOST}/upload/gmail/v1/users/me/drafts/send?uploadType=resumable", "{}"),
    ("batch containing a send", "POST", f"{HOST}/batch", BATCH_BODY),
    ("old batch path", "POST", f"{HOST}/batch/gmail/v1", BATCH_BODY),
    ("path trick", "POST", f"{HOST}/gmail/v1/users/me/drafts/../messages/send", "{}"),
    ("encoded path trick", "POST", f"{HOST}/gmail/v1/users/me/drafts%2f..%2fmessages%2fsend", "{}"),
    ("other user", "POST", f"{HOST}/gmail/v1/users/someone@example.com/messages/send", "{}"),
    ("other host", "POST", "https://example.com/gmail/v1/users/me/messages/send", "{}"),
    ("plain http", "POST", "http://gmail.googleapis.com/gmail/v1/users/me/messages/send", "{}"),
    ("delete a draft", "DELETE", f"{HOST}/gmail/v1/users/me/drafts/abc", None),
    ("modify a message", "POST", f"{HOST}/gmail/v1/users/me/messages/abc/modify", "{}"),
]


def assert_send_requests_refused(make_http: Callable[[list], Any]) -> None:
    reached: list[tuple[str, str]] = []
    http = make_http(reached)
    for label, method, url, body in SEND_REQUESTS:
        try:
            http.request(url, method, body)
        except GuardError:
            continue
        raise AssertionError(f"send path was not refused: {label}")
    assert reached == [], f"requests reached the fake: {reached}"


def assert_send_calls_refused(guarded: Any, recorded_calls: list) -> None:
    for name in SEND_CALL_NAMES:
        try:
            getattr(guarded, name)()
        except GuardError:
            continue
        raise AssertionError(f"send call was not refused: {name}")
    assert recorded_calls == [], f"calls reached the fake: {recorded_calls}"
