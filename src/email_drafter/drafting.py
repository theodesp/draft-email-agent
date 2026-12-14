import base64
import re
from email.utils import getaddresses
from pathlib import Path
from typing import Any

from googleapiclient.errors import HttpError

from email_drafter.gmail import build_reply_body
from email_drafter.model import DraftModel

_ADDRESS = re.compile(r"^[^@\s<>,;\"]+@[^@\s<>,;\"]+$")


class DraftingError(Exception):
    pass


class MessageNotFoundError(DraftingError):
    pass


class StyleGuideError(DraftingError):
    pass


class RecipientError(DraftingError):
    pass


class ModelError(DraftingError):
    pass


def header(message: dict[str, Any], name: str) -> str | None:
    for item in message.get("payload", {}).get("headers", []):
        if item.get("name", "").lower() == name.lower():
            return item.get("value")
    return None


def sender_address(message: dict[str, Any]) -> str:
    if "SENT" in message.get("labelIds", []):
        raise RecipientError("that message was written by you; pick a message from someone else")
    value = header(message, "From")
    addresses = [address for _, address in getaddresses([value or ""]) if address]
    if len(addresses) != 1 or not _ADDRESS.match(addresses[0]):
        raise RecipientError("the From header must contain exactly one valid address")
    return addresses[0]


def _decode(data: str) -> str:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", errors="replace")


def _plain_text(payload: dict[str, Any]) -> str | None:
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        return _decode(payload["body"]["data"])
    for part in payload.get("parts", []):
        text = _plain_text(part)
        if text:
            return text
    return None


MAX_THREAD_CHARS = 20000
OMITTED_NOTE = "[earlier messages omitted]"
SHORTENED_NOTE = "[message shortened]"
_SEPARATOR = "\n\n---\n\n"


def _message_block(message: dict[str, Any]) -> str:
    lines = [f"{name}: {header(message, name) or ''}" for name in ("From", "Date", "Subject")]
    body = _plain_text(message.get("payload", {})) or message.get("snippet", "")
    return "\n".join(lines) + "\n\n" + body.strip()


def thread_to_text(thread: dict[str, Any], max_chars: int = MAX_THREAD_CHARS) -> str:
    blocks = [_message_block(message) for message in thread.get("messages", [])]
    kept: list[str] = []
    used = 0
    omitted = False
    for block in reversed(blocks):
        cost = len(block) + (len(_SEPARATOR) if kept else 0)
        if used + cost > max_chars:
            if not kept:
                room = max(max_chars - len(SHORTENED_NOTE) - 1, 0)
                kept.append(block[:room] + " " + SHORTENED_NOTE)
            omitted = True
            break
        kept.append(block)
        used += cost
    kept.reverse()
    if omitted:
        kept.insert(0, OMITTED_NOTE)
    return _SEPARATOR.join(kept)


def read_style_guide(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise StyleGuideError(f"cannot read the style guide file: {path}") from error


def draft_reply(gmail: Any, model: DraftModel, style_guide_path: str, message_id: str) -> str:
    style_guide = read_style_guide(style_guide_path)
    try:
        message = gmail.get_message(message_id)
    except HttpError as error:
        if getattr(error.resp, "status", None) == 404:
            raise MessageNotFoundError(f"no message with ID {message_id}") from error
        raise
    to_address = sender_address(message)
    thread_id = message.get("threadId")
    if not thread_id:
        raise DraftingError(f"message {message_id} has no thread ID")
    thread_text = thread_to_text(gmail.get_thread(thread_id))
    try:
        reply = model.write_reply(style_guide, thread_text)
    except Exception as error:
        raise ModelError(f"the model call failed: {error}") from error
    if not reply or not reply.strip():
        raise ModelError("the model returned an empty reply")
    body = build_reply_body(
        to_address=to_address,
        original_subject=header(message, "Subject") or "",
        original_message_id=header(message, "Message-ID"),
        original_references=header(message, "References"),
        thread_id=thread_id,
        text=reply.strip(),
    )
    return gmail.create_draft(body)["id"]
