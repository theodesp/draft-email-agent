import dataclasses
import re
import stat
from pathlib import Path

import pytest

from email_drafter import config
from email_drafter.auth import save_token
from email_drafter.cli import build_parser
from email_drafter.config import ConfigError, load_config

SRC = Path(__file__).resolve().parent.parent / "src" / "email_drafter"
SEND_PATTERNS = [r"\.send\s*\(", r"/send\b", r"send_message", r"send_draft", r"\bsend\s*="]


def option_strings(parser):
    found = []
    for action in parser._actions:
        found.extend(action.option_strings)
        for sub in getattr(action, "choices", None) or {}:
            found.append(sub)
            found.extend(
                option for sub_action in action.choices[sub]._actions for option in sub_action.option_strings
            )
    return found


def test_loads_values_and_defaults():
    loaded = load_config({"ANTHROPIC_API_KEY": "sk-fake"})

    assert loaded.anthropic_api_key == "sk-fake"
    assert loaded.style_guide_path == "./style_guide.md"
    assert loaded.token_path == "./token.json"


def test_missing_model_key_is_named_without_printing_other_secrets():
    env = {"GOOGLE_TOKEN_FILE": "/secret/place/token.json"}

    with pytest.raises(ConfigError) as error:
        load_config(env)

    assert "ANTHROPIC_API_KEY" in str(error.value)
    assert "/secret/place" not in str(error.value)


def test_nothing_in_the_configuration_mentions_sending():
    names = [field.name for field in dataclasses.fields(config.Config)]
    names += list(config.ENV_NAMES)
    names += option_strings(build_parser())

    assert [name for name in names if "send" in name.lower()] == []


def test_command_line_has_no_option_to_swap_the_client_or_guard():
    options = option_strings(build_parser())

    assert not [o for o in options if re.search(r"fake|guard|client|service|http|unsafe", o)]


def test_no_gmail_send_call_exists_outside_the_guard_module():
    offenders = []
    for path in sorted(SRC.glob("*.py")):
        if path.name == "guard.py":
            continue
        text = path.read_text()
        for pattern in SEND_PATTERNS:
            if re.search(pattern, text):
                offenders.append((path.name, pattern))

    assert offenders == []


def test_token_file_is_saved_with_owner_only_permissions(tmp_path):
    class FakeCredentials:
        def to_json(self):
            return '{"token": "fake"}'

    path = tmp_path / "token.json"

    save_token(FakeCredentials(), str(path))

    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_command_reports_a_missing_model_key_and_exits_with_an_error(monkeypatch, capsys):
    from email_drafter.cli import main

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    assert main(["draft", "m1"]) == 1
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_empty_optional_variables_use_the_defaults():
    env = {
        "ANTHROPIC_API_KEY": "sk-fake",
        "EMAIL_DRAFTER_MODEL": "",
        "EMAIL_DRAFTER_STYLE_GUIDE": "",
        "GOOGLE_CLIENT_SECRET_FILE": "",
        "GOOGLE_TOKEN_FILE": "",
    }

    loaded = load_config(env)

    assert loaded.model_name == "claude-sonnet-5-5"
    assert loaded.style_guide_path == "./style_guide.md"
    assert loaded.client_secret_path == "./credentials.json"
    assert loaded.token_path == "./token.json"


def test_a_failed_login_shows_a_short_error_and_exits_with_an_error(monkeypatch, capsys):
    from google.auth.exceptions import RefreshError

    from email_drafter import auth
    from email_drafter.cli import main

    def revoked(*args, **kwargs):
        raise RefreshError("token revoked")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-fake")
    monkeypatch.setattr(auth, "load_credentials", revoked)

    assert main(["draft", "m1"]) == 1
    err = capsys.readouterr().err
    assert "token revoked" in err
    assert "Traceback" not in err


def test_a_refused_request_shows_a_short_error(monkeypatch, capsys):
    from email_drafter import drafting
    from email_drafter.cli import main
    from email_drafter.guard import GuardError

    def refused(*args, **kwargs):
        raise GuardError("request refused: POST /gmail/v1/users/me/messages/send")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-fake")
    monkeypatch.setattr("email_drafter.auth.load_credentials", lambda *a, **k: object())
    monkeypatch.setattr("email_drafter.gmail.build_service", lambda credentials: object())
    monkeypatch.setattr("email_drafter.cli.draft_reply", refused)

    assert main(["draft", "m1"]) == 1
    assert "request refused" in capsys.readouterr().err


def test_saving_a_token_over_a_loose_file_ends_with_owner_only_permissions(tmp_path):
    path = tmp_path / "token.json"
    path.write_text("old")
    path.chmod(0o644)

    class FakeCredentials:
        def to_json(self):
            return '{"token": "new"}'

    save_token(FakeCredentials(), str(path))

    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert path.read_text() == '{"token": "new"}'
    assert [p.name for p in tmp_path.iterdir()] == ["token.json"]


def test_a_failed_token_save_keeps_the_old_token_and_leaves_no_temp_file(tmp_path):
    path = tmp_path / "token.json"
    path.write_text("old")

    class BrokenCredentials:
        def to_json(self):
            raise RuntimeError("cannot serialize")

    with pytest.raises(RuntimeError):
        save_token(BrokenCredentials(), str(path))

    assert path.read_text() == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["token.json"]
