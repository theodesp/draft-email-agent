# Spec Delta

## Purpose

Guarantees in code that the system can never send an email, even though Gmail's permission scope would allow it, and proves that guarantee with a test that cannot pass by accident.

## ADDED Requirements

### Requirement: No send operation is reachable
The system SHALL give the rest of the code a Gmail client that offers only read and draft operations. It SHALL NOT expose any operation that sends a message or a draft.

#### Scenario: Send message is refused
- **WHEN** any code calls a send-message operation on the guarded client
- **THEN** the call raises an error and no request reaches Gmail

#### Scenario: Send draft is refused
- **WHEN** any code calls a send-draft operation on the guarded client
- **THEN** the call raises an error and no request reaches Gmail

#### Scenario: Unknown operations are refused
- **WHEN** code calls an operation that is not on the allowed list
- **THEN** the call raises an error and no request reaches Gmail

### Requirement: The HTTP layer allows only known requests
The system SHALL send Gmail requests through an HTTP layer that allows only reading one message, reading one thread, and creating a draft, matched on method and path. It SHALL refuse every other request, including batch requests.

#### Scenario: Allowed requests pass
- **WHEN** the service reads one message, reads one thread, or creates a draft
- **THEN** the HTTP layer lets each request through

#### Scenario: Batch request is refused
- **WHEN** a batch request is sent to the batch endpoint, whatever its body contains
- **THEN** the HTTP layer refuses it and nothing reaches Gmail

#### Scenario: Unlisted path is refused
- **WHEN** a request uses a method and path that are not on the allowed list
- **THEN** the HTTP layer refuses it

#### Scenario: Redirects are refused
- **GIVEN** an allowed request that the server answers with a redirect
- **WHEN** the answer arrives
- **THEN** the HTTP layer raises an error and the redirect is not followed

#### Scenario: Path tricks are refused
- **WHEN** a request uses an ID containing dots, encoded characters, a trailing slash, or extra path segments
- **THEN** the HTTP layer refuses it

#### Scenario: Draft upload path is refused
- **WHEN** a request is made to the upload form of the draft path
- **THEN** the HTTP layer refuses it

#### Scenario: Odd methods are refused
- **WHEN** a request uses a method other than the one listed for its path, including empty or padded method names
- **THEN** the HTTP layer refuses it

#### Scenario: The raw client is not forwarded
- **WHEN** code asks the HTTP layer for any attribute other than its request method
- **THEN** the attribute is not provided

#### Scenario: Query strings do not change the decision
- **WHEN** an allowed path is called with extra query parameters, or a send path is called with them
- **THEN** the allowed request still passes and the send request is still refused

### Requirement: Nothing configures sending
The system SHALL have no configuration field, environment variable, command-line option, or function argument that relates to sending, and the code outside the guard module SHALL contain no call to a Gmail send operation.

#### Scenario: Configuration has no send option
- **WHEN** the configuration fields, environment variable names, and command-line options are listed
- **THEN** none of them mentions sending

#### Scenario: No send call outside the guard
- **WHEN** the source files outside the guard module are searched for Gmail send operations
- **THEN** none are found

### Requirement: One list of send paths drives the proof
The project SHALL keep a single list of send paths, covering message send, draft send, their upload and resumable-upload forms, and a batch request that contains a send. A test SHALL run every entry through both guards and fail if any request reaches the fake.

#### Scenario: Every listed path is refused
- **WHEN** the test runs each entry in the list through the guarded client and through the HTTP layer
- **THEN** no request reaches the recording fake

### Requirement: The proof detects a broken guard
The project SHALL include a test that runs the send-path check against a deliberately permissive guard and passes only if the check fails.

#### Scenario: Check catches a permissive guard
- **GIVEN** a guard that lets send requests through
- **WHEN** the send-path check runs against it
- **THEN** the check fails

### Requirement: The README states the limit
The README SHALL state that the Gmail permission scope used still allows sending, that the protection is the code guard and its test, and that wrapping your own service without the project's service builder skips the HTTP layer.

#### Scenario: Reader checks the limits
- **WHEN** a reader opens the README
- **THEN** it contains each of those three statements
