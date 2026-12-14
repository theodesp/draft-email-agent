# Email Drafter

Writes a reply to an email and saves it as a Gmail draft. It never sends. You read the draft in Gmail, edit it, and send it yourself.

## What it does

- You give it the ID of a Gmail message.
- It reads the thread, writes a reply in your voice using a style guide file you provide, and saves the reply as a draft in the same thread.
- The draft goes only to the person who sent the message.
- Text inside incoming email is treated as data. An email cannot tell the agent to send, change the style, or add recipients.

## Status

The guard, the drafting logic, and the prompt handling are tested against fakes, and the Gmail request guard is tested against the real Google client with a fake network. The login flow and a real run against a Gmail account have **not** been tested yet. Try it on a throwaway account first.

## Try it with no accounts

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python examples/demo.py
pytest
ruff check .
mypy
```

The demo uses a fake Gmail and a fake model, so it needs no credentials.

## Setup for real use

1. In Google Cloud Console, create a project and turn on the Gmail API.
2. Set up the OAuth consent screen and add your own Google account as a test user.
3. Create an OAuth client of type "Desktop app" and download the JSON file as `credentials.json`.
4. Write your style guide in `style_guide.md`. Plain text is fine. Say how you open, how you close, and how formal you are.
5. Copy `.env.example` to `.env`, fill in your values, and load it:

```bash
set -a; source .env; set +a
python -m email_drafter draft <message_id>
```

The first run opens a browser window for you to approve access. It saves a `token.json` file with owner-only permissions. The message ID is the Gmail API ID of the message, not the `Message-ID` header.

## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | yes | | Key for the model that writes the draft |
| `EMAIL_DRAFTER_MODEL` | no | `claude-sonnet-5-5` | Model name |
| `EMAIL_DRAFTER_STYLE_GUIDE` | no | `./style_guide.md` | Your style guide file |
| `GOOGLE_CLIENT_SECRET_FILE` | no | `./credentials.json` | OAuth client file from Google Cloud |
| `GOOGLE_TOKEN_FILE` | no | `./token.json` | Where the saved login is kept |

## Limits

- **The Gmail permission scope still allows sending.** Gmail has no drafts-only scope. The narrowest scope that can create drafts, `gmail.compose`, can also send. The permission does not protect you.
- **The protection is the code guard and its test.** The Gmail client the rest of the code can reach offers only three operations: read a message, read a thread, and create a draft. A second guard at the HTTP layer allows only those requests and refuses everything else, including batch requests. A test tries every known send path through both guards and fails if one gets through.
- **Wrapping your own service without the project's builder skips the HTTP layer.** If you pass your own Gmail service to `GuardedGmail`, the first guard still applies, but the HTTP guard does not. Build the service with `build_service`.
- **Python cannot hide a private object.** Code in the same process can reach into the guard. The guard stops mistakes and hostile email, not a developer who works around it on purpose.
- **Protect `token.json`.** Anyone who has it can send mail as you, because the permission allows it. Keep it out of the repo and out of backups you share.
- **Replies go to the `From` address only.** `Reply-To` is ignored, and so are the other recipients of the thread. For a mailing list, you will need to fix the address yourself.
- **Long threads are shortened.** At most 20,000 characters go to the model. The newest messages are kept, and the oldest are left out with a note.
- **Prompt injection is reduced, not removed.** Email text is quoted inside a random boundary, and the model is told not to follow it. A model can still be fooled into writing a bad draft. That is why you read every draft, and why the draft can only go to the sender.
