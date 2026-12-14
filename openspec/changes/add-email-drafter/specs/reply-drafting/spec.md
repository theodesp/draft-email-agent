# Spec Delta

## Purpose

Turns an email thread into a reply draft, written in the user's own voice and saved in Gmail for the user to review and send by hand.

## ADDED Requirements

### Requirement: Draft a reply from a message ID
The system SHALL accept the ID of a Gmail message, read the thread that contains it, and save one reply as a Gmail draft in that thread.

#### Scenario: Draft is created in the thread
- **WHEN** a caller asks for a reply to a message in a thread
- **THEN** one draft appears in Gmail's Drafts folder, in the same thread, addressed to the sender of that message

#### Scenario: Subject follows the original
- **GIVEN** an original subject of "Lunch" or "RE: Re: Lunch"
- **WHEN** the draft is created
- **THEN** the draft's subject is "Re: Lunch", with one "Re: " prefix

#### Scenario: Threading headers are derived from the original
- **GIVEN** an original with `Message-ID` M and `References` R
- **WHEN** the draft is created
- **THEN** `In-Reply-To` is M, `References` is R followed by M, and the draft carries the original's thread ID

#### Scenario: Original has no Message-ID
- **GIVEN** an original with no `Message-ID` header
- **WHEN** the draft is created
- **THEN** the draft omits `In-Reply-To` and `References` and still carries the thread ID

#### Scenario: Message has no thread ID
- **GIVEN** a message that has no thread ID
- **WHEN** a reply is requested
- **THEN** the system stops with an error and creates no draft

#### Scenario: Header values with line breaks
- **GIVEN** an original whose subject, message ID or references contain line breaks
- **WHEN** the draft is created
- **THEN** the line breaks are replaced by spaces and no extra header is added to the draft

#### Scenario: Unknown message ID
- **WHEN** a caller asks for a reply to a message ID that does not exist
- **THEN** the system returns an error that names the ID and creates no draft

### Requirement: Drafts follow the user's style guide
The system SHALL write each draft following a style guide file that the user provides, and SHALL stop with an error if the file is missing.

#### Scenario: Style guide is used
- **GIVEN** a style guide file with known text
- **WHEN** a draft is created
- **THEN** the model receives that text unchanged, together with the thread, and the draft body is the model's reply

#### Scenario: Style guide is missing
- **WHEN** the style guide file cannot be found
- **THEN** the system stops with an error that names the file and creates no draft

### Requirement: Long threads are shortened
The system SHALL limit the thread text sent to the model to a fixed number of characters. It SHALL keep the most recent messages, drop the oldest ones first, and mark that earlier messages were left out.

#### Scenario: Short thread is unchanged
- **GIVEN** a thread shorter than the limit
- **WHEN** the model is called
- **THEN** it receives every message and no omission note

#### Scenario: Long thread loses its oldest messages
- **GIVEN** a thread longer than the limit
- **WHEN** the model is called
- **THEN** it receives the newest messages that fit, a note that earlier messages were omitted, and nothing older

#### Scenario: One message is longer than the limit
- **GIVEN** a thread whose newest message alone is longer than the limit
- **WHEN** the model is called
- **THEN** that message is cut to the limit and marked as shortened

### Requirement: The user decides what is sent
The system SHALL leave every draft unsent and unchanged after it is saved, so that only the user can edit or send it in Gmail.

#### Scenario: Draft stays a draft
- **WHEN** a draft has been created
- **THEN** it remains in the Drafts folder and no message appears in Sent Mail

### Requirement: Model failures create no draft
The system SHALL create no draft when the model call fails or returns an empty reply.

#### Scenario: Model call fails
- **GIVEN** a model that raises an error
- **WHEN** a caller asks for a reply
- **THEN** the system returns an error and no draft is created

#### Scenario: Model stops at its length limit
- **GIVEN** a model that stops because it reached its length limit
- **WHEN** a caller asks for a reply
- **THEN** the system returns an error that says the reply is incomplete and no draft is created

#### Scenario: Model returns nothing
- **GIVEN** a model that returns an empty reply
- **WHEN** a caller asks for a reply
- **THEN** the system returns an error and no draft is created

### Requirement: Credentials come from the environment
The system SHALL read the model key and the Gmail credentials location from environment variables or an ignored local file, and SHALL NOT include any real credential in the repository.

#### Scenario: Missing model key
- **WHEN** the system starts without the model key
- **THEN** it stops with an error that names the missing variable and does not print other secret values

#### Scenario: Empty optional variable
- **GIVEN** an optional variable that is set to an empty value
- **WHEN** the configuration is loaded
- **THEN** the default value is used

#### Scenario: Token file permissions
- **WHEN** the login token is saved, even over an existing file with wider permissions
- **THEN** the file is readable only by its owner, and an interrupted save leaves the old token intact

### Requirement: Failures are reported briefly
The command SHALL print a short error message and exit with a failure status for expected failures, and SHALL NOT print a stack trace for them.

#### Scenario: Login fails
- **GIVEN** a login token that has been revoked
- **WHEN** the command runs
- **THEN** it prints a short error and exits with a failure status

#### Scenario: A request is refused by the guard
- **WHEN** the guard refuses a request during a command
- **THEN** the command prints the refusal and exits with a failure status
