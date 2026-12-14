import argparse
import os
import sys

from google.auth.exceptions import GoogleAuthError
from googleapiclient.errors import HttpError

from email_drafter.config import ConfigError, load_config
from email_drafter.drafting import DraftingError, draft_reply
from email_drafter.guard import GuardError

EXPECTED_ERRORS = (ConfigError, DraftingError, GuardError, HttpError, GoogleAuthError, OSError, ValueError)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="email_drafter", description="Write a reply draft in Gmail.")
    commands = parser.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("draft", help="Write a reply draft for one message")
    draft.add_argument("message_id", help="The Gmail message ID to reply to")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(os.environ)
        from anthropic import Anthropic

        from email_drafter.auth import load_credentials
        from email_drafter.gmail import build_service
        from email_drafter.guard import GuardedGmail
        from email_drafter.model import ClaudeModel

        credentials = load_credentials(config.client_secret_path, config.token_path)
        gmail = GuardedGmail(build_service(credentials))
        model = ClaudeModel(Anthropic(api_key=config.anthropic_api_key), config.model_name)
        draft_id = draft_reply(gmail, model, config.style_guide_path, args.message_id)
    except EXPECTED_ERRORS as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Draft created: {draft_id}")
    return 0
