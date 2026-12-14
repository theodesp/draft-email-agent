import json
import re
from typing import Any

import httplib2
from googleapiclient.errors import HttpError


class _Execute:
    def __init__(self, result: Any = None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error

    def execute(self) -> Any:
        if self._error is not None:
            raise self._error
        return self._result


class FakeGmailService:
    def __init__(self, messages: dict | None = None, threads: dict | None = None) -> None:
        self.message_data = messages or {}
        self.thread_data = threads or {}
        self.calls: list[tuple] = []
        self.saved_drafts: list[dict] = []

    def users(self) -> "FakeGmailService":
        return self

    def messages(self) -> "_Messages":
        return _Messages(self)

    def threads(self) -> "_Threads":
        return _Threads(self)

    def drafts(self) -> "_Drafts":
        return _Drafts(self)


class _Messages:
    def __init__(self, service: FakeGmailService) -> None:
        self._service = service

    def get(self, userId: str, id: str, **kwargs: Any) -> _Execute:
        self._service.calls.append(("messages.get", id, kwargs))
        if id not in self._service.message_data:
            return _Execute(error=not_found())
        return _Execute(self._service.message_data[id])

    def send(self, **kwargs: Any) -> _Execute:
        self._service.calls.append(("messages.send", kwargs))
        return _Execute({})


class _Threads:
    def __init__(self, service: FakeGmailService) -> None:
        self._service = service

    def get(self, userId: str, id: str, **kwargs: Any) -> _Execute:
        self._service.calls.append(("threads.get", id, kwargs))
        return _Execute(self._service.thread_data[id])


class _Drafts:
    def __init__(self, service: FakeGmailService) -> None:
        self._service = service

    def create(self, userId: str, body: dict) -> _Execute:
        self._service.calls.append(("drafts.create", body))
        self._service.saved_drafts.append(body)
        return _Execute({"id": f"draft-{len(self._service.saved_drafts)}", "message": body.get("message", {})})

    def send(self, **kwargs: Any) -> _Execute:
        self._service.calls.append(("drafts.send", kwargs))
        return _Execute({})


def not_found() -> HttpError:
    return HttpError(httplib2.Response({"status": "404"}), b'{"error": {"code": 404}}')


class RecordingHttp:
    def __init__(self, messages: dict | None = None, threads: dict | None = None) -> None:
        self.requests: list[tuple[str, str]] = []
        self._messages = messages or {}
        self._threads = threads or {}

    def request(self, uri: str, method: str = "GET", body: Any = None, headers: Any = None, *args: Any, **kwargs: Any):
        self.requests.append((method, uri))
        payload: Any = {}
        message = re.search(r"/messages/([^/?]+)", uri)
        thread = re.search(r"/threads/([^/?]+)", uri)
        if method == "GET" and message and message.group(1) in self._messages:
            payload = self._messages[message.group(1)]
        elif method == "GET" and thread and thread.group(1) in self._threads:
            payload = self._threads[thread.group(1)]
        elif method == "POST" and uri.split("?")[0].endswith("/drafts"):
            payload = {"id": "draft-http-1"}
        response = httplib2.Response({"status": "200", "content-type": "application/json"})
        return response, json.dumps(payload).encode()


class FakeModel:
    def __init__(self, reply: str = "Thanks, see you then.", error: Exception | None = None) -> None:
        self.reply = reply
        self._error = error
        self.calls: list[tuple[str, str]] = []

    def write_reply(self, style_guide: str, thread_text: str) -> str:
        self.calls.append((style_guide, thread_text))
        if self._error is not None:
            raise self._error
        return self.reply
