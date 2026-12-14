import pytest
from google.oauth2.credentials import Credentials

from email_drafter.gmail import build_service
from email_drafter.guard import GuardedGmail, GuardError, GuardedHttp


def test_the_production_service_builder_installs_the_http_guard():
    service = build_service(Credentials(token="fake-token"))

    assert isinstance(service._http, GuardedHttp)


def test_a_send_through_the_production_service_is_refused_before_any_network_call():
    service = build_service(Credentials(token="fake-token"))

    with pytest.raises(GuardError):
        service.users().messages().send(userId="me", body={"raw": "x"}).execute()
    with pytest.raises(GuardError):
        service.users().drafts().send(userId="me", body={"id": "d"}).execute()


def test_the_guarded_client_wraps_the_production_service():
    gmail = GuardedGmail(build_service(Credentials(token="fake-token")))

    with pytest.raises(GuardError):
        gmail.send()
