# Proposal

## Why

People want an AI agent to write email replies for them, but not to send them. A wrong email that goes out cannot be taken back. Gmail gives us no way to enforce this by scope: the compose scope lets an app create drafts and also send them. So the "never send" rule has to live in our code, and we need a test that proves it holds.

## What Changes

- Add a Python library and a small command that take a Gmail message ID, read the thread, and save a reply as a Gmail draft in that thread.
- Write the reply in the user's voice, using a style guide file the user provides.
- Block every send path in code. The Gmail client that the rest of the code can reach only offers draft and read operations.
- Treat the text of incoming email as untrusted. It cannot turn on sending, change the style guide, or make the agent do anything except write a draft.
- Put the language model behind a small interface, so the provider can change and tests can use a fake.
- Ship tests that use a fake Gmail client and fake emails only.

Out of scope for this change:

- Watching the inbox and drafting automatically when mail arrives.
- Sending, scheduling, or auto-approving any email.
- Attachments, labels, and calendar actions.
- More than one Gmail account.
- A web interface.

## Capabilities

### New Capabilities
- `reply-drafting`: reading an email thread and saving a reply, written in the user's style, as a draft in the same thread.
- `send-protection`: the guarantee that the code can never send an email, and the test that proves it.
- `untrusted-email-handling`: treating incoming email text as data, so it cannot change what the agent is allowed to do.

### Modified Capabilities

None. This is a new project and has no existing specs.

## Impact

- New Python package using the Gmail API (`google-api-python-client`) and Google's OAuth libraries.
- Needs a Google Cloud project with the Gmail API turned on, and an OAuth client for the user's own mailbox.
- Needs a model provider key for the draft text. It is supplied through an environment variable.
- The OAuth scope still allows sending, because Gmail has no drafts-only scope. The README must say this plainly, and the protection is the code guard plus its test.
