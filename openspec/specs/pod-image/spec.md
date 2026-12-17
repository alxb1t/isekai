# Capability: `pod-image`

## Purpose

The image a rented pod runs: what it is built from, how a build is asked for, and how a pod boots it — by
digest, never by a moving tag.

## Requirements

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

### Requirement: A boot prints when each step begins

The system SHALL print the UTC time at which each step of the pod's start-up begins.

Nobody knows what a boot's minutes are spent on, so every cut to it would be a guess. A timestamp per step,
read from the pod log, turns the guess into a measurement at no cost. The session's own lines carry their time too.

#### Scenario: each start-up step is timestamped
- **Key:** `pod-image:boot:each-step-is-timestamped`
- **Layers:** unit
- **WHEN** the pod starts
- **THEN** each of its steps prints a UTC time before it begins

### Requirement: A render session always tears its pod down

The system SHALL offer one verb, `isekai render`, that runs a whole render session: it assembles every prompt
before anything is rented, opens a session through gpunit, waits a bounded time for the endpoint to answer,
renders each named flow, and closes the session. The session SHALL be closed on every way out, including an
error and an interrupt.

```
assemble ──▶ gpunit.session() ──▶ await endpoint ──▶ render each flow ──▶ block ends
                     ▲                                                        │
                     └──── any exit, error or signal: the session closes ◀────┘
```

A pod left running is money and a personal photograph on someone else's machine. A session can stop at any step,
and the block that holds it closes on every one
([D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render)).

#### Scenario: every exit tears the pod down
- **Key:** `pod-image:session:every-exit-tears-down`
- **Layers:** unit
- **WHEN** a flow raises, the endpoint never answers, or `SIGTERM` arrives inside the session
- **THEN** the session's block is left, and the session closes
- **AND** nothing is rented before every prompt is assembled

#### Scenario: rendering waits for the endpoint, within a bound
- **Key:** `pod-image:session:the-endpoint-is-awaited`
- **Layers:** unit
- **WHEN** the session is open
- **THEN** the endpoint's report is asked for through the forwarded port before any render
- **AND** after a stated bound with no answer, `isekai render` refuses and the session closes

### Requirement: A render session reaches its tunnel without a proxy

`isekai render` SHALL reach the endpoint through its tunnel directly, ignoring any proxy the environment names.

The verb's own checks call the loopback address the tunnel listens on. A proxy exported for some other tool would
receive them, the endpoint would never seem to answer, and the session would bill its wait and refuse.

#### Scenario: the script's checks ignore an exported proxy
- **Key:** `pod-image:session:the-tunnel-is-reached-directly`
- **Layers:** unit
- **WHEN** `isekai render` asks the endpoint for its report with `http_proxy` exported
- **THEN** the request goes to the loopback address, through no proxy

#### Scenario: a port that already answers is refused before the session
- **Key:** `pod-image:session:a-busy-port-is-refused-before-the-session`
- **Layers:** unit
- **WHEN** something on this machine already answers on the port the tunnel listens on
- **THEN** `isekai render` is refused before any pod is rented
- **AND** the refusal names the command that shows what holds the port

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

### Requirement: Everything ComfyUI writes lives in the pod's memory

The pod SHALL start ComfyUI with its input, output, temp and user directories, and the directory its temporary
files go to, in the pod's memory-backed filesystem. It SHALL read that filesystem's type from the mount whose device
is the memory directory's, and SHALL hold instead of starting ComfyUI when it is not a tmpfs, when its type or its
free space cannot be read, or when it has less than 1 GB free. It SHALL print whether the container can swap, or
that it could not read it, and SHALL not hold for it.

The container disk outlives a render on a disk nobody can wipe. Memory dies with the pod. A mount table's text can
name a tmpfs that a later mount hides; the device is the filesystem actually under the directory. Memory the host
swaps out reaches its disk, and the host is the operator's boundary, so the pod reports swap rather than holding for
what it cannot change; a reading it could not make is said, never defaulted
([D35](../../../docs/decisions.md#d35--the-pods-operator-is-a-trust-boundary-accepted-knowingly)).

#### Scenario: ComfyUI writes to memory
- **Key:** `pod-image:memory:comfyui-writes-to-memory`
- **Layers:** unit
- **WHEN** the pod starts
- **THEN** ComfyUI starts with its input, output, temp and user directories under `/dev/shm`
- **AND** those directories exist before it starts

#### Scenario: too little memory holds the pod
- **Key:** `pod-image:memory:too-little-memory-holds`
- **Layers:** unit
- **WHEN** the pod's memory-backed filesystem has less than 1 GB free
- **THEN** the pod prints why and holds instead of starting ComfyUI

#### Scenario: an upload is spooled to memory
- **Key:** `pod-image:memory:uploads-spool-to-memory`
- **Layers:** unit
- **WHEN** the pod starts
- **THEN** ComfyUI starts with its temporary-file directory under `/dev/shm`
- **AND** that directory exists before it starts

#### Scenario: a /dev/shm that is not memory holds the pod
- **Key:** `pod-image:memory:a-disk-backed-shm-holds`
- **Layers:** unit
- **WHEN** `/dev/shm` is not a tmpfs
- **THEN** the pod prints what it is and holds instead of starting ComfyUI

#### Scenario: the type is the one under the memory directory
- **Key:** `pod-image:memory:the-type-is-read-by-device`
- **Layers:** unit
- **WHEN** the mount table names `/dev/shm` a tmpfs, and the memory directory's device is a mount that is not
- **THEN** the pod prints that mount's type and holds instead of starting ComfyUI

#### Scenario: an unreadable free figure holds the pod
- **Key:** `pod-image:memory:an-unread-figure-holds`
- **Layers:** unit
- **WHEN** `/dev/shm`'s free space cannot be read
- **THEN** the pod prints that it could not read it and holds instead of starting ComfyUI

#### Scenario: an unreadable filesystem type holds the pod
- **Key:** `pod-image:memory:an-unread-type-holds`
- **Layers:** unit
- **WHEN** `/dev/shm`'s filesystem type cannot be read
- **THEN** the pod prints that it could not read the type and holds instead of starting ComfyUI

#### Scenario: swap is reported, never held for
- **Key:** `pod-image:memory:swap-is-reported`
- **Layers:** unit
- **WHEN** the pod starts
- **THEN** it prints whether the container can swap
- **AND** it starts ComfyUI either way

#### Scenario: an unreadable swap table is reported as unread
- **Key:** `pod-image:memory:an-unread-swap-is-reported`
- **Layers:** unit
- **WHEN** the pod cannot read its swap table
- **THEN** it prints that it could not read whether the container can swap
- **AND** it starts ComfyUI

### Requirement: No render carries metadata

The pod SHALL start ComfyUI so that no image it saves carries the prompt or any other text metadata.

The saved image travels to the operator's machine and may be shared. The prompt holds the approved sheet's tags.

#### Scenario: ComfyUI writes no metadata
- **Key:** `pod-image:render-metadata:none-is-written`
- **Layers:** unit
- **WHEN** the pod starts
- **THEN** ComfyUI starts with its metadata turned off

### Requirement: A pod sends no usage report its libraries can be told not to send

The image SHALL carry the telemetry and update-check switches of the libraries it runs, turned off, so every pod
runs with them off. The session's spec SHALL NOT set them a second time.

The pod renders a person's likeness; nothing on it needs to report anything to anyone. A switch declared in the image
holds for every pod made from it.

#### Scenario: the pod is created with telemetry off
- **Key:** `pod-image:telemetry:the-switches-are-off`
- **Layers:** unit
- **WHEN** the image's build file is read
- **THEN** its environment turns off onnxruntime's and the Hugging Face hub's telemetry and albumentations' update
  check, and sets `DO_NOT_TRACK`
- **AND** `gpunit.toml`'s `[env]` sets none of them

### Requirement: A render session's watchdog ends with it

The system SHALL bound a render session with a ceiling watchdog that starts before the session opens, ends the
session by `SIGTERM` at its ceiling, and stops within seconds of the session's end, however it ends.

A watchdog that outlives a killed session later signals whatever process holds the session's id. One started after
the pod exists would count from too late, and the pod's own stop would come first.

#### Scenario: the watchdog ends with its session
- **Key:** `pod-image:session:the-watchdog-ends-with-its-session`
- **Layers:** unit
- **WHEN** a render session ends, however it ends
- **THEN** its watchdog is cancelled and signals nothing

#### Scenario: the watchdog ends a session at its ceiling
- **Key:** `pod-image:session:the-watchdog-ends-the-session`
- **Layers:** unit
- **WHEN** the ceiling passes with the session still open
- **THEN** `isekai render` writes a refusal naming the ceiling to the collection's log
- **AND** the session closes, and it exits `143`

### Requirement: The session's spec asks for a host that can render

The session's spec SHALL ask for a card with at least the stated memory, a host with at least the stated memory, and
a CUDA version the image's PyTorch build can run.

A host the render cannot use still boots, pulls and bills before anything fails.

#### Scenario: the create asks for host memory and a CUDA version
- **Key:** `pod-image:placement:the-create-carries-the-floors`
- **Layers:** unit
- **WHEN** `gpunit.toml` is read
- **THEN** it names `vram_gb` and `ram_gb` of at least 24 and `cuda` of `12.8`

### Requirement: The pod stops itself through gpunit's boot at its ceiling

The pod SHALL stop itself through gpunit's boot script at the session's own ceiling, its limit, whatever happens to
the machine that opened it; no session's ceiling SHALL exceed the hard maximum `gpunit.toml` names, and that maximum
with gpunit's timeout SHALL end before a fresh volume window does. The start-up script SHALL end every boot that does
not serve by exiting, so the boot script stops the pod, and SHALL hand its process to ComfyUI, so ComfyUI's exit is
the end of the boot.

A watchdog on the laptop dies with the laptop, and a pod left running bills with a photograph in its memory. A boot
that held forever, or a ComfyUI left running after its script was told to stop, would bill with nothing watching. A
window that ends before the longest session can is a session gpunit refuses to open.

#### Scenario: the pod arms its stop first
- **Key:** `pod-image:stop:armed-at-boot`
- **Layers:** unit
- **WHEN** `gpunit.toml` and the image's build file are read
- **THEN** the ceiling is no longer than three hours, and the image's entrypoint is gpunit's boot script

#### Scenario: every hold ends in the stop
- **Key:** `pod-image:stop:a-hold-ends-in-the-stop`
- **Layers:** unit
- **WHEN** the start-up script holds the pod, for any reason
- **THEN** once its window has passed it exits non-zero, so the boot script stops the pod

#### Scenario: a boot that ends stops the pod
- **Key:** `pod-image:stop:a-boot-that-ends-stops-the-pod`
- **Layers:** unit
- **WHEN** the start-up script reaches ComfyUI, or a step before it fails
- **THEN** ComfyUI replaces the script's process, or the script exits non-zero

#### Scenario: a session's ceiling is its limit
- **Key:** `pod-image:stop:a-sessions-ceiling-is-its-limit`
- **Layers:** unit
- **WHEN** a render session opens with a limit
- **THEN** the spec gpunit receives carries that limit as its ceiling
- **AND** a limit over the hard maximum is refused before anything is rented

#### Scenario: the window outlasts the longest session
- **Key:** `pod-image:stop:the-window-outlasts-the-longest-session`
- **Layers:** unit
- **WHEN** `gpunit.toml` is read
- **THEN** its ceiling plus its timeout is shorter than its volume ceiling

