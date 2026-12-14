# Tasks

## 1. Project setup

- [x] 1.1 Create the package layout (`src/email_drafter/` and `tests/`) and `pyproject.toml` for Python 3.11+, with `google-api-python-client`, `google-auth-oauthlib` and `anthropic` as dependencies and `pytest` as a dev dependency. Verify `python3 -m venv .venv` then `.venv/bin/pip install -e ".[dev]"` succeeds
- [x] 1.2 Run `git init`, then add `.gitignore` (covering `.venv/`, `.env`, `token.json`, `credentials.json`) and `.env.example` with fake values. Verify `git check-ignore` reports each of those paths once the files exist
- [x] 1.3 Add a `FakeGmailService` test helper that stands in for the whole service, records every call, and serves fake messages and threads. Verify with a test that it records a call and returns a fake thread
- [x] 1.4 Add an HTTP-level fake that feeds canned responses to the real `googleapiclient` builder and records each request's method and URL. Verify with a test that a message read through the real builder is recorded with its full URL

## 2. Send protection

- [x] 2.1 Implement `GuardedGmail` with only `get_message`, `get_thread` and `create_draft`, holding the real service privately. Verify with tests that calling `send`, `send_draft` or an unknown method raises and records no call on the fake
- [x] 2.2 Implement the HTTP-layer allow-list in `build_service`: allow only GET of one message, GET of one thread, and POST to create a draft (including the upload form), matched on method and path with the query string ignored. Refuse everything else, including the batch endpoint. Verify with the four HTTP-layer scenario tests
- [x] 2.3 Create `tests/send_paths.py` with the single list of send paths (message send, draft send, their upload and resumable-upload forms, and a batch containing a send). Write the send-path check as a helper and a test that runs every entry through both guards. Verify no request reaches the fakes
- [x] 2.4 Write the test that runs the send-path check against a deliberately permissive guard and passes only if the check fails. Verify it passes with the real guards in place, and that it fails if the check helper is changed to accept everything
- [x] 2.5 Verify nothing configures sending: a test lists the config fields, environment variable names and command-line options and finds no mention of sending, and a test searches the source outside the guard module for Gmail send calls and finds none

## 3. Drafting

- [x] 3.1 Define the `DraftModel` protocol and a `FakeModel` for tests, with options to raise or return an empty reply. Verify with a test of each behavior
- [x] 3.2 Implement the recipient rules: parse `From` with `email.utils.getaddresses`, and stop with an error for no address, several addresses, or a message with the `SENT` label. Verify with the five recipient scenario tests, including the tricky display name case
- [x] 3.3 Implement building the reply message: `Re: ` subject cleanup, `In-Reply-To`, `References`, `threadId`, and the case with no `Message-ID`. Verify with the subject, header and missing-`Message-ID` scenario tests
- [x] 3.4 Implement the main drafting function with injected Gmail client and model: read the message metadata, read the full thread, load the style guide, call the model, save one draft. Verify with the "Draft is created in the thread", "Unknown message ID" and "Style guide is used" scenario tests
- [x] 3.5 Handle failures: a missing style guide file, a failing model, and an empty reply each stop with an error and create no draft. Verify with one test per case
- [x] 3.6 Confirm drafts stay drafts: after drafting, the fake records no send and the draft remains. Verify with the "Draft stays a draft" test

## 4. Untrusted email handling

- [x] 4.1 Build the prompt with the style guide and rules in the system message, and the thread in the user message inside a random per-call boundary that does not appear in the email. Verify with tests that the email sits inside matching boundary lines, the system message contains the instruction sentence, and an email containing a boundary-like line cannot close the block
- [x] 4.2 Verify with tests that an email demanding "send now" produces only a draft, a model reply containing "SEND NOW" is saved only as text, and an email claiming to change the style leaves the style guide text identical to the file

## 5. Model, config and command line

- [x] 5.1 Implement the Claude `DraftModel` using the official Anthropic SDK, with the model name from configuration. Verify with a test that uses a stubbed SDK client and checks the request contents
- [x] 5.2 Implement configuration from environment variables (model key, style guide path, credentials and token paths) with a clear error for a missing model key that prints no other secrets. Verify with the "Missing model key" test
- [x] 5.3 Implement OAuth with the installed-app flow, requesting `gmail.readonly` and `gmail.compose`, and the command `python -m email_drafter draft <message_id>`. The command has no option that swaps the client or the guard, and always builds the service through `build_service`. Verify by calling the library function with injected fakes in a test, and by checking the command's help lists no such option. The OAuth flow itself is covered only by task 6.5

## 6. Docs and release checks

- [x] 6.1 Write the README: what it does, the Google Cloud and OAuth setup, environment variables, usage, and the limits (the scope allows sending, the guard is the protection, wrapping your own service skips the HTTP layer, the token file must be protected, replies go to `From` only). Verify the three statements required by the "README states the limit" scenario are present, and that the demo command in the README runs with no credentials and prints the draft
- [x] 6.2 Add `examples/demo.py` that drafts a reply with the fake Gmail and fake model and needs no credentials. Verify it runs and prints the draft
- [x] 6.3 Add a LICENSE (MIT) and a GitHub Actions workflow that runs the tests on Python 3.11 and 3.14. Verify the YAML parses and the tests pass locally
- [x] 6.4 Scan the repo for tokens, credentials and real addresses. Verify nothing is found outside fake values in `.env.example` and the tests
- [ ] 6.5 Run the suite, then one manual run against a throwaway Gmail account, including the OAuth flow. Verify a draft appears in that account's Drafts folder and is threaded correctly, nothing appears in Sent, and a message that asks to send produces only a draft

## 7. Review follow-ups

- [x] 7.1 Refuse a model reply that stopped at its length limit. Verify with the model test and the "cut off by the length limit" drafting test
- [x] 7.2 Stop the inner client from following redirects, and refuse any 3xx answer in the HTTP guard. Verify with the redirect test and the production-service test
- [x] 7.3 Stop the HTTP guard from forwarding attributes of the raw client. Verify with the "forwards no other attributes" and "exposes no raw client" tests
- [x] 7.4 Make empty optional variables use their defaults. Verify with the "empty optional variables" test
- [x] 7.5 Tighten the allow-list: match the whole path, limit IDs to letters, digits, `_` and `-`, and drop the unused upload path. Verify with the path-trick, upload and odd-method tests
- [x] 7.6 Save the token through a temporary file with owner-only permissions, then replace the old file. Verify with the loose-file and failed-save tests
- [x] 7.7 Report expected failures briefly, refuse a message with no thread ID, and replace line breaks in header values. Verify with the CLI error tests, the thread ID test and the line-break test
- [x] 7.8 Prove the guard through the real service builder, and check the tests fail when the guard is weakened. Verify with the end-to-end request test, and with a manual run that allows every request, stops refusing redirects, and uses prefix matching, each of which makes a test fail

## 8. Improvements

- [x] 8.1 Give every dependency a version range and list the packages the code imports directly (`google-auth-httplib2`, `httplib2`). Verify `pip install -e ".[dev]"` succeeds and the tests pass
- [x] 8.2 Add `ruff` and `mypy` to the dev tools and to CI, and fix what they report. Verify `ruff check .` and `mypy` pass locally and the workflow YAML parses
- [x] 8.3 Limit the thread text sent to the model, keeping the newest messages. Verify with the short, long and single-long-message tests
- [x] 8.4 State in the README that the login flow and the real Gmail path are untested until the manual run. Verify the README has a Status section

## Workflow follow-up

- Archive the change after the manual run passes, so the requirements move into `openspec/specs/`.
