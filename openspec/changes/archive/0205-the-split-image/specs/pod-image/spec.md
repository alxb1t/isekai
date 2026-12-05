## MODIFIED Requirements

### Requirement: The image is built only on request, from inputs pinned by digest and a locked environment

The system SHALL build the image only on a manual request naming a tag other than the released one, and
SHALL report the digest the build produced and the SHA-256 of every file the build copies. The image's base and
its build tool SHALL be named by digest, a file it adds from a URL SHALL carry a checksum, and its Python
environment SHALL be installed from a lock that carries every package's hash, with no resolution at build time.
The tools that build its source-only packages SHALL be checked by hash. `config/image.json` SHALL record the
SHA-256 of the build file and of every file it copies, and SHALL agree with the tree.

A build on request means every image that exists was asked for, and its digest is known
([D28](../../../docs/decisions.md#d28--the-image-carries-code-the-volume-carries-weights)). The lock makes two
builds of one commit install the same packages; a build tool fetched by version alone runs code the lock never
checked. A record of the copied files is what says an image is no longer built from this tree. The environment is
installed in layers, the CUDA libraries first, so a host pulls several at once and a dropped pull costs one layer.

#### Scenario: a merge builds nothing
- **Key:** `pod-image:build:only-a-request-builds`
- **Layers:** unit
- **WHEN** the image workflow's triggers are read
- **THEN** a manual request is the only one
- **AND** the build reports its digest

#### Scenario: the base and the build tool are named by digest
- **Key:** `pod-image:build:inputs-are-named-by-digest`
- **Layers:** unit
- **WHEN** the image's build file is read
- **THEN** every image it builds from or copies from carries a digest
- **AND** every file it adds from a URL carries a checksum

#### Scenario: the environment is installed from the lock
- **Key:** `pod-image:build:the-environment-is-locked`
- **Layers:** unit
- **WHEN** the image's build file is read
- **THEN** its Python environment is installed from the committed lock, refusing a lock that is out of date
- **AND** no requirements file is resolved at build time

#### Scenario: the environment is installed in layers
- **Key:** `pod-image:build:the-environment-is-layered`
- **Layers:** unit
- **WHEN** the image's build file and the image project are read beside the deriver's groups
- **THEN** the project declares those groups, in their order
- **AND** the build file installs each group on its own line, in that order, keeping the groups installed before it
- **AND** the line that installs the rest comes after the last group's

#### Scenario: the build tools are checked by hash
- **Key:** `pod-image:build:the-build-tools-are-hashed`
- **Layers:** unit
- **WHEN** the image project's build constraints are read
- **THEN** every build tool is named with its version and at least one hash

#### Scenario: the build record agrees with the tree
- **Key:** `pod-image:build:the-record-matches-the-tree`
- **Layers:** unit
- **WHEN** `config/image.json` is read beside the build file
- **THEN** it holds a SHA-256 for the build file and for every file the build file copies, each equal to the tree's

#### Scenario: the workflow prints the record
- **Key:** `pod-image:build:the-workflow-prints-the-record`
- **Layers:** unit
- **WHEN** the image workflow is read
- **THEN** it writes the SHA-256 of the build file and of every file it copies to its summary, from its own checkout

### Requirement: A pod makes its own host key and prints its fingerprint

The image SHALL carry no SSH host key, and SHALL boot through gpunit's boot script, added at a pinned tag with its
checksum, which makes each pod's host key and prints its fingerprint for the session to check.

A key baked into a public image is held by anyone who pulls it, so every pod presents the same identity and no check
against it proves anything. A key made at boot is the pod's own, and the printed line is what a client reads to
check it. The boot script's tag is pinned on its own, so the laptop's gpunit moves without a rebuild.

#### Scenario: the image carries no host key
- **Key:** `pod-image:host-key:the-image-carries-none`
- **Layers:** unit
- **WHEN** the image's build file is read
- **THEN** the step that installs the SSH server deletes the host keys it made, in the same step

#### Scenario: each boot makes and prints its own key
- **Key:** `pod-image:host-key:each-boot-makes-and-prints-one`
- **Layers:** unit
- **WHEN** the image's build file is read
- **THEN** its entrypoint is `python3` running gpunit's boot script, followed by `--`, the script added from a pinned
  gpunit tag, with a checksum
