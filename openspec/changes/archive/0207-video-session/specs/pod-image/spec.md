## MODIFIED Requirements

### Requirement: A pod boots only the image the repository pins by digest

The system SHALL boot a pod only from the image its session's spec names by digest, `gpunit.toml` or
`video/gpunit.toml`, SHALL offer no way to boot another from the environment, and `config/image.json` SHALL name the
same digest as each spec. A render SHALL record the image its session booted.

A moving tag names a new image with every build, so no record can say which one a render ran on
([D28](../../../docs/decisions.md#d28--the-image-carries-code-the-volume-carries-weights)). A digest names one
image forever, a spec is the one place a session reads it from, and the build record says what it was built from.

#### Scenario: the pod is created from the pinned digest
- **Key:** `pod-image:boot:the-pinned-digest-is-booted`
- **Layers:** unit
- **WHEN** `gpunit.toml` and `video/gpunit.toml` are read
- **THEN** each `image` is a reference with a digest, equal to the reference and digest `config/image.json` records
- **AND** no moving tag appears in either

#### Scenario: nothing in the environment overrides the image
- **Key:** `pod-image:boot:no-override`
- **Layers:** unit
- **WHEN** `isekai render` opens a session
- **THEN** it names its spec, and no environment variable or argument changes the image it boots

#### Scenario: the booted reference is recorded and removed with the pod
- **Key:** `pod-image:boot:the-booted-image-is-recorded`
- **Layers:** unit
- **WHEN** `isekai render` renders inside a session
- **THEN** each render records the image the session names
