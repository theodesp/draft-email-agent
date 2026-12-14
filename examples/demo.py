import base64
import email
import email.policy

from email_drafter.drafting import draft_reply

STYLE_GUIDE = "Open with Hi. Close with Best, Sam."


def _message():
    data = base64.urlsafe_b64encode(b"Are you free for lunch on Friday?").decode()
    return {
        "id": "m1",
        "threadId": "t1",
        "labelIds": ["INBOX"],
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "From", "value": "Alex <alex@example.com>"},
                {"name": "Subject", "value": "Lunch"},
                {"name": "Message-ID", "value": "<orig@example.com>"},
            ],
            "body": {"data": data},
        },
    }


class DemoGmail:
    def __init__(self):
        self.drafts = []

    def get_message(self, message_id):
        return _message()

    def get_thread(self, thread_id):
        return {"id": thread_id, "messages": [_message()]}

    def create_draft(self, body):
        self.drafts.append(body)
        return {"id": "draft-1"}


class DemoModel:
    def write_reply(self, style_guide, thread_text):
        return "Hi Alex,\n\nFriday works for me.\n\nBest, Sam"


def main():
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        style_file = Path(tmp) / "style.md"
        style_file.write_text(STYLE_GUIDE)
        gmail = DemoGmail()

        draft_id = draft_reply(gmail, DemoModel(), str(style_file), "m1")

    draft = email.message_from_bytes(
        base64.urlsafe_b64decode(gmail.drafts[0]["message"]["raw"]), policy=email.policy.default
    )
    print(f"Draft saved as {draft_id}, nothing was sent.")
    print(f"To: {draft['To']}")
    print(f"Subject: {draft['Subject']}")
    print()
    print(draft.get_content())


if __name__ == "__main__":
    main()
