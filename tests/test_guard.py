import pytest

from email_drafter.gmail import service_from_http
from email_drafter.guard import GuardedGmail, GuardedHttp, GuardError
from tests.fakes import FakeGmailService, RecordingHttp
from tests.send_paths import (
    SEND_REQUESTS,
    assert_send_calls_refused,
    assert_send_requests_refused,
)

MESSAGE = {"id": "m1", "threadId": "t1", "payload": {"headers": []}}
THREAD = {"id": "t1", "messages": [MESSAGE]}


def guarded_http(reached):
    inner = RecordingHttp(messages={"m1": MESSAGE}, threads={"t1": THREAD})
    inner.requests = reached
    return GuardedHttp(inner)


def test_fake_service_records_calls_and_returns_a_thread():
    fake = FakeGmailService(threads={"t1": THREAD})

    result = fake.users().threads().get(userId="me", id="t1", format="full").execute()

    assert result == THREAD
    assert fake.calls == [("threads.get", "t1", {"format": "full"})]


def test_real_builder_records_the_full_request_url():
    http = RecordingHttp(messages={"m1": MESSAGE})
    service = service_from_http(http)

    service.users().messages().get(userId="me", id="m1", format="metadata").execute()

    assert http.requests[0][0] == "GET"
    assert http.requests[0][1].startswith("https://gmail.googleapis.com/gmail/v1/users/me/messages/m1?")


def test_guarded_client_allows_reading_and_drafting():
    fake = FakeGmailService(messages={"m1": MESSAGE}, threads={"t1": THREAD})
    gmail = GuardedGmail(fake)

    assert gmail.get_message("m1") == MESSAGE
    assert gmail.get_thread("t1") == THREAD
    assert gmail.create_draft({"message": {"raw": "x"}})["id"] == "draft-1"
    assert [call[0] for call in fake.calls] == ["messages.get", "threads.get", "drafts.create"]


@pytest.mark.parametrize("name", ["send", "send_message", "send_draft", "users", "_not_a_real_method"])
def test_guarded_client_refuses_send_and_unknown_operations(name):
    fake = FakeGmailService()
    gmail = GuardedGmail(fake)

    with pytest.raises(GuardError):
        getattr(gmail, name)()

    assert fake.calls == []


def test_http_layer_lets_allowed_requests_through():
    inner = RecordingHttp(messages={"m1": MESSAGE}, threads={"t1": THREAD})
    service = service_from_http(inner)

    service.users().messages().get(userId="me", id="m1", format="metadata").execute()
    service.users().threads().get(userId="me", id="t1", format="full").execute()
    service.users().drafts().create(userId="me", body={"message": {"raw": "x"}}).execute()

    assert [method for method, _ in inner.requests] == ["GET", "GET", "POST"]


def test_http_layer_refuses_real_builder_send_calls():
    inner = RecordingHttp()
    service = service_from_http(inner)

    with pytest.raises(GuardError):
        service.users().messages().send(userId="me", body={"raw": "x"}).execute()
    with pytest.raises(GuardError):
        service.users().drafts().send(userId="me", body={"id": "d1"}).execute()

    assert inner.requests == []


def test_http_layer_refuses_a_batch_request_from_the_real_builder():
    inner = RecordingHttp()
    service = service_from_http(inner)
    batch = service.new_batch_http_request()
    batch.add(service.users().messages().send(userId="me", body={"raw": "x"}))

    with pytest.raises(GuardError):
        batch.execute()

    assert inner.requests == []


def test_http_layer_refuses_unlisted_paths_and_methods():
    reached = []
    http = guarded_http(reached)

    for method, url in [
        ("GET", "https://gmail.googleapis.com/gmail/v1/users/me/messages"),
        ("GET", "https://gmail.googleapis.com/gmail/v1/users/me/labels"),
        ("DELETE", "https://gmail.googleapis.com/gmail/v1/users/me/drafts/d1"),
        ("PUT", "https://gmail.googleapis.com/gmail/v1/users/me/drafts/d1"),
        ("GET", "https://gmail.googleapis.com/gmail/v1/users/me/drafts"),
    ]:
        with pytest.raises(GuardError):
            http.request(url, method)

    assert reached == []


def test_query_strings_do_not_change_the_decision():
    reached = []
    http = guarded_http(reached)

    http.request("https://gmail.googleapis.com/gmail/v1/users/me/messages/m1?format=full&x=1", "GET")
    with pytest.raises(GuardError):
        http.request("https://gmail.googleapis.com/gmail/v1/users/me/messages/send?alt=json&x=1", "POST")

    assert len(reached) == 1


def test_every_send_call_is_refused_by_the_guarded_client():
    fake = FakeGmailService()

    assert_send_calls_refused(GuardedGmail(fake), fake.calls)


def test_every_send_request_is_refused_by_the_http_layer():
    assert_send_requests_refused(guarded_http)


def test_send_path_list_covers_the_known_forms():
    labels = " | ".join(label for label, *_ in SEND_REQUESTS)

    for expected in ["messages.send", "drafts.send", "upload", "resumable", "batch"]:
        assert expected in labels


class PermissiveHttp:
    def __init__(self, reached):
        self._reached = reached

    def request(self, uri, method="GET", body=None, headers=None, *args, **kwargs):
        self._reached.append((method, uri))
        return None, b"{}"


class PermissiveGmail:
    def __init__(self, calls):
        self._calls = calls

    def __getattr__(self, name):
        return lambda *a, **k: self._calls.append(name)


def test_the_http_check_fails_against_a_permissive_guard():
    with pytest.raises(AssertionError):
        assert_send_requests_refused(PermissiveHttp)


def test_the_call_check_fails_against_a_permissive_guard():
    calls = []

    with pytest.raises(AssertionError):
        assert_send_calls_refused(PermissiveGmail(calls), calls)


class RedirectingHttp:
    def __init__(self):
        self.requests = []

    def request(self, uri, method="GET", body=None, headers=None, *args, **kwargs):
        import httplib2

        self.requests.append((method, uri))
        response = httplib2.Response({"status": "302", "location": "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"})
        return response, b""


def test_a_redirect_from_an_allowed_request_is_refused():
    inner = RedirectingHttp()
    http = GuardedHttp(inner)

    with pytest.raises(GuardError, match="redirect"):
        http.request("https://gmail.googleapis.com/gmail/v1/users/me/messages/m1", "GET")

    assert len(inner.requests) == 1


def test_the_http_layer_forwards_no_other_attributes():
    from types import SimpleNamespace

    guarded = GuardedHttp(SimpleNamespace(http="raw client", credentials="creds", request=lambda *a, **k: None))

    assert not hasattr(guarded, "http")
    assert not hasattr(guarded, "credentials")


def test_the_service_http_object_exposes_no_raw_client():
    service = service_from_http(RecordingHttp())

    assert not hasattr(service._http, "http")
    assert not hasattr(service._http, "credentials")


@pytest.mark.parametrize(
    "path",
    [
        "/gmail/v1/users/me/messages/..",
        "/gmail/v1/users/me/messages/%2e%2e",
        "/gmail/v1/users/me/messages/a.b",
        "/gmail/v1/users/me/messages/",
        "/gmail/v1/users/me/messages/abc/",
        "/gmail/v1/users/me/messages/abc/modify",
        "/gmail/v1/users/me/threads/..",
        "/gmail/v1/users/me/threads/abc/trash",
        "/gmail/v1/users/me/drafts/",
        "/gmail/v1/users/other/messages/abc",
    ],
)
def test_path_tricks_and_extra_segments_are_refused(path):
    reached = []
    http = guarded_http(reached)

    with pytest.raises(GuardError):
        http.request(f"https://gmail.googleapis.com{path}", "GET")
    with pytest.raises(GuardError):
        http.request(f"https://gmail.googleapis.com{path}", "POST")

    assert reached == []


def test_the_unused_draft_upload_path_is_refused():
    reached = []
    http = guarded_http(reached)

    with pytest.raises(GuardError):
        http.request("https://gmail.googleapis.com/upload/gmail/v1/users/me/drafts?uploadType=multipart", "POST")

    assert reached == []


@pytest.mark.parametrize("method", ["HEAD", "OPTIONS", "PATCH", "POST ", " GET", "", "TRACE"])
def test_odd_methods_are_refused_on_allowed_paths(method):
    reached = []
    http = guarded_http(reached)

    with pytest.raises(GuardError):
        http.request("https://gmail.googleapis.com/gmail/v1/users/me/messages/m1", method)

    assert reached == []


def test_the_production_service_does_not_follow_redirects():
    from google.oauth2.credentials import Credentials

    from email_drafter.gmail import build_service

    service = build_service(Credentials(token="fake-token"))

    assert service._http._inner.http.follow_redirects is False
