# Design

## Context

New project with no code. See proposal.md for the motivation. Gmail has no drafts-only permission. The scopes that let us read mail and create drafts also let an app send, so the rule "never send" must be enforced by our own code and proven by a test.

Decisions made when this change was proposed. Change them here if they are wrong:
- The caller gives a Gmail message ID. The system reads that message's metadata to find its thread, then reads the full thread.
- The model sits behind a small interface, with one Claude implementation and a fake for tests.

## Goals / Non-Goals

**Goals:**
- Make it hard to send by accident, and impossible through the library's own API.
- Keep the guard small enough to read in one sitting.
- Test everything against a fake Gmail service with no network.

**Non-Goals:**
- Stopping a person who edits the source and removes the guard. The guard protects against mistakes and hostile email, not against the code's own owner.
- Watching the inbox. This change only drafts on request.

## Decisions

**1. The guarded client is an allow-list by construction.**
A `GuardedGmail` class has exactly three methods: `get_message`, `get_thread`, and `create_draft`. It holds the real Gmail service privately and never forwards unknown attribute access.
Alternative: a proxy that forwards everything and blocks names like `send`. Rejected, because any new or misspelled Gmail method would pass through. An allow-list refuses by default.

**2. A second guard at the HTTP layer, as an allow-list.**
`build_service` creates the Gmail service with an HTTP object that allows only these requests, matched on the HTTP method and the whole URL path (the query string is ignored):
- `GET` of one message (`/gmail/v1/users/me/messages/{id}`) and one thread (`/gmail/v1/users/me/threads/{id}`), where `{id}` is only letters, digits, `_` and `-`. Dots, encoded characters and extra segments are refused.
- `POST` to create a draft (`/gmail/v1/users/me/drafts`). The upload form of that path is not allowed, because we never upload media.
- The host must be `gmail.googleapis.com` over HTTPS, and the user must be `me`.

The inner client does not follow redirects, and the guard refuses any 3xx answer. Otherwise a redirect target would skip the check.

Everything else is refused, including the batch endpoint (`https://gmail.googleapis.com/batch` in the current client; older documents show `/batch/gmail/v1`). A batch request hides its inner calls in the request body, so the outer path says nothing about what it sends. A deny-list of `/send` paths would let it through.
If the first guard is ever bypassed, this one still stops the request before it leaves the machine.
Alternative: only one layer, or a deny-list. Rejected, because both fail open when a new route appears.
Limit: code that wraps its own service in `GuardedGmail` without using `build_service` skips this layer. The README says so.

**3. Python cannot hide a private object.**
Code in the same process can still reach `_service` and the guard's `_inner` client. We say so in the README. The HTTP guard forwards no attributes of the raw client, so the Google client cannot pick up the raw client by accident. The guard stops mistakes and hostile content, not a developer who deliberately works around it.

**4. Scopes: read and compose.**
We request `gmail.readonly` and `gmail.compose`. The compose scope allows sending, so it does not protect us. We pick it because it is the narrowest scope that can create drafts. The README states this limit.

**5. The model is a protocol with one method.**
`DraftModel.write_reply(style_guide, thread_text) -> str`. The Claude implementation uses the official Anthropic SDK. Tests use a fake that returns fixed text or raises.

**6. Untrusted text is quoted with a random boundary.**
The prompt puts the style guide and rules in the system message. The thread goes in the user message between boundary lines that contain a random token chosen per call, so email text cannot close the block early. The system message says that text inside the boundary is data and not instructions.
This lowers the risk of prompt injection. It does not remove it, which is why sending is blocked in code and recipients are set by code.

**7. Recipients are set by code, from one parsed address.**
The model returns body text only. The draft's `To` is the address in the `From` header of the message being answered, read with `email.utils.getaddresses`. The display name is dropped.
- If the header yields no address, or more than one, the system stops with an error and creates no draft.
- If the message carries the `SENT` label, it was written by the user. The system stops with an error that says to pick a message from someone else.
- `Reply-To` is ignored in this version, because it is a way for an email to name another address.

**8. Threading and headers.**
The system reads the target message with `format=metadata` and the headers `From`, `Subject`, `Message-ID` and `References`, plus its `threadId` and labels. It then reads the thread with `format=full` for the text sent to the model.
- `In-Reply-To` is the original `Message-ID`.
- `References` is the original `References` with the original `Message-ID` added at the end.
- If the original has no `Message-ID`, both headers are left out and the draft is still placed by `threadId`.
- The subject has any leading `Re:` prefixes removed (any case, repeated), then one `Re: ` is added. Gmail only threads a draft when the subject matches.

**9. OAuth through the installed-app flow.**
The token is stored in a local file that is ignored by git. The path comes from an environment variable.

**10. Layout.**
`src/email_drafter/` with modules: `guard.py` (guarded client and HTTP guard), `gmail.py` (build the service and the draft message), `model.py` (protocol and Claude implementation), `drafting.py` (the main function), `config.py`, `cli.py`.

**11. Two kinds of test fake, one list of send paths.**
- `FakeGmailService` stands in for the whole service. It tests `GuardedGmail` and the drafting logic.
- An HTTP-level fake feeds recorded responses to the real `googleapiclient` builder through the HTTP guard, and records each request. It tests the HTTP guard against real request URLs.
- `tests/send_paths.py` holds the one list of send paths: `messages.send`, its upload and resumable-upload forms, `drafts.send` and its upload forms, and a batch request containing a send. The guard test runs every entry through both layers.
- The check that every path is refused is a helper function. A second test runs that helper against a deliberately permissive guard and expects it to fail. This keeps the proof from passing by accident.

**12. The command line has no fake and no switches for the guard.**
The CLI only builds the real service through `build_service`. Tests call the library function with injected dependencies, so no flag or environment variable can swap the client. The OAuth flow and the real Gmail path are covered only by the manual run in the last task.

## Risks / Trade-offs

- [Prompt injection makes the model write something harmful in a draft] → The user reads every draft before sending. The draft can only go to the original sender.
- [A new Gmail endpoint for sending appears later] → Both guards are allow-lists, so an unknown route is refused by default.
- [The OAuth token file is stolen] → Anyone with it could send mail as the user, because the scope allows it. Keep it out of the repo and give it tight file permissions. Document this.
- [Replying only to `From` is wrong for mailing lists] → Accepted for this version. It errs toward fewer recipients.
- [Fake Gmail drifts from real Gmail] → Do one manual run against a test mailbox before release.
