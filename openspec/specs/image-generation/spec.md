# Capability: `image-generation`

## Purpose

Stage ④: a flow declares what it needs and the dials it runs at, prompts are assembled from an approved sheet
before any GPU is rented, and each render records what identifies the configuration that produced it.

## Requirements

### Requirement: A flow is pinned by equality; changing any file in it is an explicit act

The system SHALL hold each tracked flow against a committed digest computed over every file in its
directory, so that altering a dial, a prompt fragment, the graph or the schema fails the suite naming
the flow. Re-pinning SHALL be possible only as a deliberate edit to the committed digest, in
a change that states what moved and why.

The freeze makes nothing change silently; it does not stop change. Where the old configuration is still wanted — a
variant, another base, a second generation — the answer is a new flow, because two flows are compared only while an
identifier means one configuration ([D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is)). Where it
is abandoned, a re-pin records what moved in one place, and each sheet, prompt and render records the flow's digest,
so it shows which side of a re-pin it falls on.

#### Scenario: editing any file in a tracked flow fails the suite
- **Key:** `image-generation:immutability:flow-manifest-is-pinned-by-equality`
- **Layers:** unit
- **WHEN** any file in a tracked flow directory differs from its committed digest
- **THEN** the suite fails naming the flow

#### Scenario: adding a file to a flow moves its digest
- **Key:** `image-generation:immutability:a-new-file-moves-the-digest`
- **Layers:** unit
- **WHEN** a file is added to a tracked flow's directory
- **THEN** that flow's digest differs from the committed one
- **AND** the suite fails naming the flow

#### Scenario: an output's provenance carries the graph digest
- **Key:** `image-generation:immutability:output-records-the-graph-digest`
- **Layers:** unit
- **WHEN** a render is written
- **THEN** its provenance records the flow identifier, the flow's digest, the seed, the sheet it came from
  and the digest of the submitted graph
- **AND** two renders from the same flow identifier with different graphs are distinguishable

#### Scenario: a re-pin states what moved
- **Key:** `image-generation:immutability:a-re-pin-is-recorded`
- **Layers:** unit
- **WHEN** a tracked flow's committed digest is changed
- **THEN** every tracked flow still matches its committed digest
- **AND** the change that moved it records which flow moved and what changed in it

### Requirement: Assembly is pure, local and happens before the session opens

The system SHALL assemble every prompt from its approved sheet and its flow's dials without a network
call or a rented machine, SHALL write each assembled prompt as an artifact, and SHALL complete assembly
for the whole batch before acquiring any endpoint.

Assembly is free and rendering is not, so a malformed sheet should cost nothing rather than a boot and
several minutes. Doing the whole batch first is what turns that from a per-item saving into a
guarantee, and it makes the entirety of prompt construction testable offline.

#### Scenario: assembly needs no endpoint
- **Key:** `image-generation:assembly:assembly-is-local-and-free`
- **Layers:** unit
- **WHEN** prompts are assembled
- **THEN** no endpoint is contacted and no machine is acquired
- **AND** each assembled prompt is written as an artifact

#### Scenario: a malformed sheet is caught before anything is rented
- **Key:** `image-generation:assembly:bad-sheet-fails-before-the-session`
- **Layers:** unit
- **WHEN** one photograph's approved sheet cannot be assembled
- **THEN** the failure is reported before any endpoint is acquired
- **AND** the remaining photographs' prompts are still assembled

#### Scenario: the prompt is built from the sheet and the flow's dials only
- **Key:** `image-generation:assembly:prompt-comes-from-sheet-and-dials`
- **Layers:** unit
- **WHEN** a prompt is assembled
- **THEN** its content is the flow's declared fragments and the sheet's fields in the schema's order
- **AND** no text is taken from the graph's own committed strings

### Requirement: Only an approved sheet is rendered

The system SHALL render from an approved artifact only, and SHALL refuse a flow that has none, naming
the commands that would produce one.

A person's correction is what the render is for
([D33](../../../docs/decisions.md#d33--the-operator-decides-what-is-rendered)). Rendering an unapproved draft spends
money on the result the correction exists to improve, and leaves the two indistinguishable afterwards.

#### Scenario: an unapproved flow is refused
- **Key:** `image-generation:inputs:unapproved-flow-is-refused`
- **Layers:** unit
- **WHEN** a run has no approved artifact for a flow
- **THEN** rendering is refused naming that flow
- **AND** the message names the commands that would produce one

#### Scenario: every flow with an approved artifact renders
- **Key:** `image-generation:inputs:every-approved-flow-renders`
- **Layers:** unit
- **WHEN** a run has approved artifacts for more than one flow, and the invocation names them
- **THEN** each of them is rendered
- **AND** an approved flow the invocation does not name is not rendered

### Requirement: Rendering is idempotent per image

The system SHALL treat a render whose output already exists as complete, and SHALL decide that from the
output directory's contents rather than by re-rendering.

Rendering is the only step in the pipeline that costs money on every pass, so it is the one where
idempotence is worth the most. Deciding it from the directory keeps the rule the same as every other
stage's: a listing, never a parse.

#### Scenario: a named seed already rendered is skipped
- **Key:** `image-generation:idempotence:existing-seed-is-not-rerendered`
- **Layers:** unit
- **WHEN** an explicitly named seed's output already exists
- **THEN** it is not rendered again
- **AND** no endpoint call is made for it

#### Scenario: raising the count renders only the shortfall
- **Key:** `image-generation:idempotence:raising-count-renders-the-shortfall`
- **Layers:** unit
- **WHEN** a count larger than the number of existing renders is requested
- **THEN** only the difference is rendered
- **AND** the existing renders are untouched

### Requirement: The endpoint is reached through the existing transport seam

The system SHALL reach the rendering endpoint through the repository's existing transport interface, so
the whole stage is exercised by the offline suite with no GPU and no network.

The transport is provider-neutral — HTTP to a host and a port — and backed by a test double. A second way to
reach the endpoint would give the network boundary two implementations to keep in step.

#### Scenario: the suite renders through the double
- **Key:** `image-generation:transport:offline-double-drives-the-stage`
- **Layers:** unit
- **WHEN** the stage runs with the transport double in place
- **THEN** outputs and provenance are written
- **AND** no GPU and no network are reached

### Requirement: The render target is derived from the photograph's own header

The system SHALL derive the render target from the photograph's own dimensions before any node reads it,
and SHALL scale the photograph to that target. The target SHALL preserve the photograph's aspect ratio, place its
short side at the base family's working scale, and keep both dimensions a multiple of the latent stride. The
dimensions SHALL be the ones the image loader will present, after any rotation the file records, read however deep
in the file the frame header sits. The system SHALL state every ceiling it enforces, SHALL refuse rather than
clamp, and SHALL refuse one photograph without terminating the process.

```
photograph ─▶ frame header ─▶ recorded rotation ─▶ target ─▶ scale node ─┬─▶ identity node
              (at any depth)   (as the loader)                           └─▶ each ControlNet preprocessor
```

Without a target, "the path runs" is a claim about the photographs tried, not about the path. A short side holds for
every aspect ratio; a fixed pixel count puts a wide photograph below the base's trained scale and reports nothing.
No node can derive a target from the image it is handed, and the scale node scales to the exact target, so a size
read before rotation squashes the photograph unreported. A clamp would distort the aspect ratio
([D11](../../../docs/decisions.md#d11--the-photograph-is-scaled-once)), and a refusal that ended the process would
cost every other photograph its rented session.

#### Scenario: the photograph is scaled before any consumer reads it
- **Key:** `image-generation:working-resolution:scale-precedes-every-consumer`
- **Layers:** unit
- **WHEN** a tracked flow's graph is inspected
- **THEN** a scaling node sits between the image loader and every node that reads the photograph — the
  identity node and each ControlNet preprocessor
- **AND** no consumer reads the loader directly, so every node is handed the same scaled image
- **AND** a preprocessor's own working resolution stays a separate dial on that node

#### Scenario: the target preserves aspect and places the short side at the working scale
- **Key:** `image-generation:working-resolution:short-side-at-the-working-scale`
- **Layers:** unit
- **WHEN** a target is computed for a photograph of a given size
- **THEN** the result preserves the photograph's aspect ratio to within one rounding step, its short
  side is the working scale, and both dimensions are multiples of the latent stride
- **AND** this holds for landscape, portrait and square inputs alike

#### Scenario: the dimensions come from the photograph's own frame header
- **Key:** `image-generation:working-resolution:dimensions-come-from-the-header`
- **Layers:** unit
- **WHEN** a photograph in either supported codec is measured
- **THEN** the dimensions derived are the ones its own frame header states, for a landscape, a portrait
  and a square photograph alike
- **AND** they are read from the photograph rather than declared alongside it

#### Scenario: a photograph below the working scale is scaled up
- **Key:** `image-generation:working-resolution:small-photos-are-scaled-up`
- **Layers:** unit
- **WHEN** the photograph's short side is below the working scale
- **THEN** the computed target is larger than the photograph

#### Scenario: a rotated photograph is measured as it will be loaded
- **Key:** `image-generation:working-resolution:orientation-is-honoured`
- **Layers:** unit
- **WHEN** the photograph records a rotation that transposes it, in either supported codec
- **THEN** the dimensions derived are the transposed ones the loader will present
- **AND** a photograph recording no rotation, or one that only flips it, is measured as its header states
- **AND** the rule holds wherever the codec puts the tag

#### Scenario: a photograph whose frame header sits behind large metadata is still read
- **Key:** `image-generation:working-resolution:a-deep-header-is-still-read`
- **Layers:** unit
- **WHEN** the photograph carries metadata larger than any fixed prefix ahead of its frame header
- **THEN** its dimensions are still read and the render proceeds
- **AND** only a file with no readable frame header is refused as unreadable

#### Scenario: a photograph whose dimensions cannot be read is refused
- **Key:** `image-generation:working-resolution:unreadable-dimensions-are-refused`
- **Layers:** unit
- **WHEN** the photograph is not a format whose dimensions can be read, or its header is truncated
- **THEN** that photograph is refused with a message naming the file
- **AND** no default size is substituted

#### Scenario: a photograph whose aspect ratio drives the target past the long-side bound is refused
- **Key:** `image-generation:working-resolution:an-extreme-aspect-ratio-is-refused`
- **Layers:** unit
- **WHEN** placing the photograph's short side at the working scale would put its long side past the
  stated bound
- **THEN** that photograph is refused with a message naming the file, both computed dimensions and the bound
- **AND** the target is not clamped instead

#### Scenario: a header declaring an impossible dimension is refused
- **Key:** `image-generation:working-resolution:an-out-of-range-header-dimension-is-refused`
- **Layers:** unit
- **WHEN** a header declares a dimension past the stated maximum
- **THEN** that photograph is refused with a message naming the file and the maximum, before any target
  is computed from it
- **AND** the maximum is the same for every format the system reads

#### Scenario: a file whose header walk exceeds the byte budget is refused
- **Key:** `image-generation:working-resolution:an-unbounded-header-walk-is-refused`
- **Layers:** unit
- **WHEN** reading a file's header consumes more than the stated byte budget without reaching a frame
  header
- **THEN** that photograph is refused with a message naming the file and the budget
- **AND** the budget holds any camera's metadata

#### Scenario: one unusable photograph does not end the batch
- **Key:** `image-generation:working-resolution:a-refusal-is-per-photograph`
- **Layers:** unit
- **WHEN** one photograph in a batch is refused for any of the reasons above
- **THEN** the remaining photographs are still rendered and the refusal is reported against its own
  photograph
- **AND** the process is not terminated

### Requirement: A seed is drawn at full width

The system SHALL draw a seed across the full width the sampler accepts rather than a narrower range.

An output is named by the seed that produced it, so the seed space is the reproducibility contract at
its finest grain. Narrowing it raises the rate at which a drawn seed collides with one already on disk,
which is the condition the drawing rule already guards against.

#### Scenario: a drawn seed spans the full width
- **Key:** `image-generation:seeds:seeds-are-drawn-at-full-64-bit-width`
- **Layers:** unit
- **WHEN** a seed is drawn from the injected source
- **THEN** it is drawn across the full 64-bit space
- **AND** the width is stated in one place rather than repeated as a literal at each draw

### Requirement: A render asks a flow which node roles it declares

The system SHALL require exactly four node roles of every flow — a positive conditioning node, a
negative conditioning node, a latent node and a sampler node — and SHALL refuse a flow declaring fewer
when the flow is loaded, before anything is executed. Every other node role SHALL be optional, and a
render SHALL patch only the roles the flow declares. The system SHALL NOT transfer an input a flow does
not declare. Where a role names both a transfer and a patch, the manifest's `inputs` and its `nodes`
SHALL agree about it, and a manifest declaring it under one and not the other SHALL be refused when the
flow is loaded, naming the flow and the key that is missing.

Refusing at load moves a broken flow's failure from a rented GPU to a test run. Every image flow has the required
roles; a sheet-only flow has no photograph, identity adapter or pose preprocessor, and a cheaper flow no hires
pass. The transfer is gated on `inputs` and the patch on `nodes`, so only the load check holds them together: a
photograph under `nodes` alone uploads nothing and renders the graph's own committed filename — somebody else, with
the suite green.

#### Scenario: a flow missing a required role is refused at load
- **Key:** `image-generation:roles:a-missing-required-role-is-refused-offline`
- **Layers:** unit
- **WHEN** a flow manifest declares fewer than the four required node roles
- **THEN** loading it is refused naming the missing role
- **AND** no endpoint is contacted and no input is transferred

#### Scenario: a flow declaring fewer optional roles renders
- **Key:** `image-generation:roles:optional-roles-are-not-assumed`
- **Layers:** unit
- **WHEN** a flow declares the four required roles and none of the optional ones
- **THEN** its graph is built without error
- **AND** only the roles it declares are patched

#### Scenario: a manifest whose inputs and nodes disagree is refused at load
- **Key:** `image-generation:roles:transferred-input-and-node-must-agree`
- **Layers:** unit
- **WHEN** a flow manifest declares the photograph under `nodes` but not under `inputs`, or under
  `inputs` but not under `nodes`
- **THEN** loading it is refused naming the flow and the key the declaration is missing from
- **AND** no endpoint is contacted, no photograph is transferred, and no render is submitted

#### Scenario: an input a flow does not declare is not transferred
- **Key:** `image-generation:roles:undeclared-input-is-not-uploaded`
- **Layers:** unit
- **WHEN** a flow that does not declare a photograph input is rendered
- **THEN** no photograph is transferred to the endpoint
- **AND** the render proceeds from the flow's own declared inputs

### Requirement: A flow is a flat directory of named files whose manifest declares and never computes

The system SHALL define a flow as a directory containing exactly the manifest and its named siblings — a
graph and a schema — all of them directly in that directory, with no sub-directory
and no other file. The manifest SHALL declare its required inputs, the vocabulary and the models its
render is pinned to, the models it offers and the rules a draft of it starts by, whether it needs the tagger,
its node roles, its prompt fragments and its dials. The manifest SHALL NOT name any of its sibling files, SHALL
declare the version of its own format, and SHALL contain no computed or conditional value.

```
flows/<id>/
├── flow.json              the manifest
├── graph.json
└── schema.json
```

A manifest that computes nothing is checkable without running anything, so a broken flow fails the suite, not a
boot. The schema shapes the image, so it sits inside the freeze, and the digest covers regular
files only, so a nested file would escape it ([D14](../../../docs/decisions.md#d14--a-flow-is-one-flat-directory)).
A key that can hold only one value is not a declaration, so the manifest names no filename.

#### Scenario: a flow holds the manifest and its named siblings, and nothing else
- **Key:** `image-generation:manifest:a-flow-is-flat-and-its-files-are-named`
- **Layers:** unit
- **WHEN** a tracked flow directory is read
- **THEN** it holds exactly a manifest, a graph and a schema, each directly in the directory
- **AND** the manifest declares no filename for any of them
- **AND** the directory contains no sub-directory and no further file

#### Scenario: a flow declares its inputs, vocabulary, models and dials
- **Key:** `image-generation:manifest:flow-declares-its-inputs`
- **Layers:** unit
- **WHEN** a flow manifest is loaded
- **THEN** it names its required inputs, its vocabulary, its models, the models it offers, the rules a draft
  starts by, whether it needs the tagger, its node roles and every dial the render uses
- **AND** no value in it is derived at load time

#### Scenario: the manifest declares the version of its own format
- **Key:** `image-generation:manifest:manifest-declares-its-format-version`
- **Layers:** unit
- **WHEN** a manifest declares a format version this build does not read
- **THEN** loading it is refused naming both versions
- **AND** the refusal states that the build is what needs upgrading

#### Scenario: a flow pins every model it uses by digest
- **Key:** `image-generation:manifest:flow-pins-its-models-by-digest`
- **Layers:** unit
- **WHEN** the suite runs
- **THEN** every model a tracked flow declares carries a digest as well as a destination
- **AND** that digest equals the one the models manifest or the Civitai manifest declares for the same destination
- **AND** a flow whose digest disagrees fails the suite naming the flow

#### Scenario: every tracked flow parses and resolves
- **Key:** `image-generation:manifest:tracked-flows-are-gate-checked`
- **Layers:** unit
- **WHEN** the suite runs
- **THEN** every tracked flow manifest parses
- **AND** the schema and the graph each one needs are present in its own directory

#### Scenario: an invalid manifest is refused naming the field
- **Key:** `image-generation:manifest:invalid-manifest-names-the-field`
- **Layers:** unit
- **WHEN** a flow manifest is missing or malformed in a declared field
- **THEN** loading it is refused naming that field
- **AND** the refusal does not require the flow to be executed

### Requirement: A failure is recorded as the kind it was, and one flow's failure is its own

The system SHALL record a failure to reach an endpoint as transient rather than permanent, and SHALL
assemble each selected flow independently, so that one flow whose sheet cannot be assembled does not
prevent another from being assembled or rendered.

A transient record says trying again may succeed
([D21](../../../docs/decisions.md#d21--retries-follow-what-can-fail)). At the render the kind changes nothing: its
budget is one attempt, so a record of either kind refuses the next render until the operator deletes it. A flow is a
unit, as a photograph is: one flow's malformed sheet must not leave another unrenderable.

#### Scenario: an unreachable endpoint is recorded transient
- **Key:** `image-generation:failure:an-unreachable-endpoint-is-transient`
- **Layers:** unit
- **WHEN** a render fails because the endpoint cannot be reached
- **THEN** the failure record names the failure as transient
- **AND** a later invocation of that stage refuses on the record, naming it, until the record is deleted

#### Scenario: one flow's malformed sheet does not cost its siblings their assembly
- **Key:** `image-generation:assembly:a-bad-sheet-is-per-flow`
- **Layers:** unit
- **WHEN** an invocation selects more than one flow and one flow's approved sheet cannot be assembled
- **THEN** the other selected flows are still assembled
- **AND** the failure is reported naming the flow it belongs to

#### Scenario: a graph the endpoint rejects is recorded permanent
- **Key:** `image-generation:failure:a-rejected-graph-is-permanent`
- **Layers:** unit
- **WHEN** the endpoint answers a render's request with a client error
- **THEN** the failure record names the failure as permanent
- **AND** the refusal names the status and the endpoint's own error, and not the tunnel

#### Scenario: an endpoint's server error is recorded transient
- **Key:** `image-generation:failure:a-server-error-is-transient`
- **Layers:** unit
- **WHEN** the endpoint answers a render's request with a server error
- **THEN** the failure record names the failure as transient
- **AND** the refusal names the status and points at the endpoint's own log

#### Scenario: a failed upload is recorded
- **Key:** `image-generation:failure:a-failed-upload-is-recorded`
- **Layers:** unit
- **WHEN** the photograph's upload to the endpoint fails
- **THEN** a failure record is written for that render
- **AND** a later invocation of that stage refuses on the record, naming it, until the record is deleted

### Requirement: Every flow declares whether it needs the tagger

The system SHALL require every flow manifest to declare, in one top-level key, whether the flow needs the
tagger, as a boolean. It SHALL refuse a manifest that declares none, and SHALL refuse one whose value is
not a boolean, naming the key in both cases. It SHALL derive no part of that value at load time.

Flows differ in whether they are tagged, so the manifest declares it: the tag verb refuses a flow that declares no
tagger, and the sheet stage fills its sheet empty
([D31](../../../docs/decisions.md#d31--a-flow-declares-whether-it-is-tagged)). A boolean, not a list: the tag verb
runs both taggers together. A value that is not a boolean is refused, not coerced — a `"false"` read as true would
tag a flow that needs none.

#### Scenario: a flow declares whether it needs the tagger
- **Key:** `image-generation:tagger:flow-declares-whether-it-is-tagged`
- **Layers:** unit
- **WHEN** a flow manifest is loaded
- **THEN** the loaded flow carries the value its manifest declares
- **AND** no part of that value is derived at load time

#### Scenario: a manifest declaring nothing about the tagger is refused
- **Key:** `image-generation:tagger:an-absent-declaration-is-refused`
- **Layers:** unit
- **WHEN** a flow manifest does not declare whether it needs the tagger
- **THEN** loading it is refused naming the key
- **AND** the refusal does not require the flow to be executed

#### Scenario: a declaration that is not a boolean is refused
- **Key:** `image-generation:tagger:a-non-boolean-declaration-is-refused`
- **Layers:** unit
- **WHEN** a flow manifest declares the tagger with a string, a number or a null
- **THEN** loading it is refused naming the key
- **AND** the value is not coerced into a boolean

### Requirement: Seeds are explicit or drawn, and an output is named by its seed under its approval

The system SHALL accept either a count of renders or an explicit list of seeds, SHALL NOT accept both,
SHALL draw seeds from an injectable source when given a count, and SHALL name each output by its seed
under the number of the approval it was rendered from.

One image, one integer: the seed is the reproducibility contract
([D13](../../../docs/decisions.md#d13--the-seed-reproduces-the-graph-not-the-pixels)). A count explores and a seed list
reproduces, so combining them means nothing. An injectable source keeps the suite deterministic without making
output predictable. One sheet approved twice renders into two directories; the sheet's own number is recorded in
the render.

#### Scenario: a count draws that many distinct seeds
- **Key:** `image-generation:seeds:count-draws-distinct-seeds`
- **Layers:** unit
- **WHEN** a count of renders is requested
- **THEN** that many distinct seeds are drawn from the injected source
- **AND** each render is named by the seed that produced it

#### Scenario: explicit seeds render exactly those
- **Key:** `image-generation:seeds:explicit-seeds-render-exactly-those`
- **Layers:** unit
- **WHEN** seeds are named explicitly
- **THEN** exactly those seeds are rendered
- **AND** no additional seed is drawn

#### Scenario: asking for both is refused
- **Key:** `image-generation:seeds:count-and-seeds-are-exclusive`
- **Layers:** unit
- **WHEN** both a count and explicit seeds are given
- **THEN** the invocation is refused
- **AND** the message states that the two are alternatives

#### Scenario: outputs are grouped under the approval they came from
- **Key:** `image-generation:seeds:outputs-carry-the-approval`
- **Layers:** unit
- **WHEN** the same seed is rendered against two different approved versions
- **THEN** both renders exist
- **AND** neither overwrites the other

### Requirement: A prompt and a render record the flow's digest and the sheet they came from

The system SHALL record in every prompt and every render the digest of the flow's directory and the number
of the sheet the approval was made from. The number of the approval itself stays the producer's `from`.

A flow's identifier can mean two configurations across a re-pin, and only the digest tells them apart. The sheet's
number lets a render name the sheet the person corrected, not only its approval.

#### Scenario: a render records its flow's digest and its sheet
- **Key:** `image-generation:provenance:the-flow-digest-and-the-sheet-are-recorded`
- **Layers:** unit
- **WHEN** a prompt and a render are written from an approval of a sheet whose number differs from the
  approval's
- **THEN** each records the flow's digest and the sheet's number
- **AND** the producer's `from` still names the approval

### Requirement: A render records the image and the runtime it ran on

The system SHALL record in every render the image reference the render session booted, and declare the render
pinned, when a session names one; otherwise it SHALL record no image and declare the render
unpinned. It SHALL also record the ComfyUI, Python and PyTorch versions the endpoint reports about itself,
read only when a render will run, once per session unless a reading fails transiently, and with them the name of the
first device the report lists, as reported; a report that names no device SHALL record none, and SHALL not be refused
for it.

The declared image says what should have run; the endpoint's own report says what did. Recording both is
what catches a pod that is not what the pin says, and an endpoint that is not a pod at all declares itself
unpinned rather than borrowing a pin it never had. Reading the report only when a render will run keeps a
completed batch inert. A transient failure may be over by the next render, so it costs one photograph and not
the session. The device is what a render's duration depends on, so a quote can one day be read per card; it records
and decides nothing, so its absence refuses nothing.

#### Scenario: a render on a pinned pod records its image and runtime
- **Key:** `image-generation:runtime:a-pinned-pod-is-recorded`
- **Layers:** unit
- **WHEN** a render is written inside a session that names an image
- **THEN** the render records that image and declares itself pinned
- **AND** it records the ComfyUI, Python and PyTorch versions the endpoint reported

#### Scenario: a render records the device it ran on
- **Key:** `image-generation:runtime:a-render-records-its-device`
- **Layers:** unit
- **WHEN** a render is written and the endpoint's report lists a device
- **THEN** the render's runtime records the first device's name as reported

#### Scenario: a report naming no device records none
- **Key:** `image-generation:runtime:no-device-records-none`
- **Layers:** unit
- **WHEN** the endpoint's report lists no device, or a first device with no name
- **THEN** the runtime records no device
- **AND** the report is read as it is without one

#### Scenario: a render on an endpoint no pod-boot record names is unpinned
- **Key:** `image-generation:runtime:an-unrecorded-endpoint-is-unpinned`
- **Layers:** unit
- **WHEN** a render is written outside a session, against a `--server` the operator named
- **THEN** the render records no image and declares itself unpinned

#### Scenario: a complete batch asks the endpoint nothing
- **Key:** `image-generation:runtime:a-complete-batch-reads-no-report`
- **Layers:** unit
- **WHEN** every requested seed is already rendered
- **THEN** the endpoint's report is not read

#### Scenario: a report refused as permanent is asked once and submits nothing
- **Key:** `image-generation:runtime:a-refused-report-is-asked-once`
- **Layers:** unit
- **WHEN** the endpoint's report is refused as permanent during a session
- **THEN** no graph is submitted in that session
- **AND** no photograph is uploaded in that session
- **AND** the endpoint is asked for its report once

#### Scenario: a report that fails transiently is asked again
- **Key:** `image-generation:runtime:a-transient-report-is-asked-again`
- **Layers:** unit
- **WHEN** the endpoint's report fails transiently for one render in a session
- **THEN** the next render in that session asks for the report again
- **AND** it renders when the endpoint answers

### Requirement: A photograph leaves the machine without its metadata

The system SHALL send a photograph to the rendering endpoint carrying only the blocks that decode its pixels and its
orientation, with every other block and any data after the image's end removed. It SHALL leave the compressed image
data unchanged, SHALL leave the run's own copy of the photograph unchanged, and SHALL refuse a photograph it cannot
walk to its end rather than send it whole.

A camera writes the position, the time and the device into the file, and a phone may append a video or a depth map
after the image. The render needs none of it, and the upload is the one place the photograph leaves the machine. A
colour profile names a device and may carry free text, and the endpoint decodes the pixels without it.

#### Scenario: the endpoint receives no metadata
- **Key:** `image-generation:photo-metadata:no-metadata-leaves-the-machine`
- **Layers:** unit
- **WHEN** a photograph carrying EXIF, XMP, IPTC, a comment and data after its end is rendered
- **THEN** the bytes uploaded carry none of them
- **AND** the upload keeps the photograph's name

#### Scenario: the orientation survives
- **Key:** `image-generation:photo-metadata:the-orientation-survives`
- **Layers:** unit
- **WHEN** a photograph with an orientation other than upright is stripped
- **THEN** the stripped photograph declares the same orientation
- **AND** a photograph that is upright carries no metadata block at all

#### Scenario: the pixels are unchanged
- **Key:** `image-generation:photo-metadata:the-pixels-are-unchanged`
- **Layers:** unit
- **WHEN** a JPEG or a PNG is stripped
- **THEN** it decodes to the same pixels as the original

#### Scenario: the run's copy keeps its bytes
- **Key:** `image-generation:photo-metadata:the-runs-copy-is-untouched`
- **Layers:** unit
- **WHEN** a photograph is rendered
- **THEN** the run's copy of it is byte for byte what it was

#### Scenario: a photograph that cannot be walked is refused, not sent
- **Key:** `image-generation:photo-metadata:an-unwalkable-photograph-is-refused`
- **Layers:** unit
- **WHEN** a photograph's segments or chunks cannot be read to the image's end
- **THEN** the render is refused and recorded, naming the photograph
- **AND** nothing is uploaded

#### Scenario: no colour profile leaves the machine
- **Key:** `image-generation:photo-metadata:no-colour-profile-leaves`
- **Layers:** unit
- **WHEN** a photograph carrying a colour profile and colour hints is sent to the endpoint
- **THEN** the upload carries neither
- **AND** the pixels the upload decodes to are the photograph's

### Requirement: A control flow equals its subject flow but for the dials it zeroes

The system SHALL hold a control flow equal to its subject flow: the graph and the schema byte for byte,
and the manifest equal once the identifier and the face dials are set aside, with those
dials at zero. A difference anywhere else SHALL fail the suite naming the file.

```
flows/summon-anime-wai/                    flows/control-anime-wai/
  flow.json   ip_weight 0.9, cn 0.8   ──▶    flow.json   the identifier; ip_weight 0, cn 0
  graph.json                          ══▶    graph.json           byte-identical
  schema.json                         ══▶    schema.json          byte-identical
```

A control is a floor only while it differs from its subject in exactly the thing under test. Each flow is
pinned by its own digest, so a drift in the subject is caught by its pin and by the control's equality,
and the two move together or not at all
([D49](../../../docs/decisions.md#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once)).

#### Scenario: the control's files equal the subject's
- **Key:** `image-generation:control:files-equal-the-subject`
- **Layers:** unit
- **WHEN** the control flow's graph and schema are compared with the subject's
- **THEN** each is byte-identical

#### Scenario: the manifests differ only in the identifier and the face dials
- **Key:** `image-generation:control:manifest-differs-only-in-the-face-dials`
- **Layers:** unit
- **WHEN** the two manifests are compared with the identifier and the face dials set aside
- **THEN** they are equal
- **AND** the control's face dials are zero

### Requirement: An approval states how many images it renders, its listed seeds first

The system SHALL render, for an approval that states a count and seeds, its listed seeds first and then seeds drawn
at full width up to its count, distinct from each other and from those already rendered under it; an approval that
states neither SHALL render one drawn seed. A listed seed SHALL be rendered as it is, whatever its size.

The approval is what the operator agreed to, so how many images it makes is part of it. A seed typed as `1` renders
seed 1, as ComfyUI does; only a drawn seed needs the full width that keeps draws apart.

#### Scenario: listed seeds render first, the rest are drawn
- **Key:** `image-generation:approved-count:listed-seeds-first`
- **Layers:** unit
- **WHEN** an approval states a count of three and the seed `1`
- **THEN** seed 1 is rendered and two more are drawn
- **AND** the drawn seeds differ from each other and from 1

#### Scenario: an approval with no count renders one
- **Key:** `image-generation:approved-count:no-count-renders-one`
- **Layers:** unit
- **WHEN** an approval states no count and no seed
- **THEN** one seed is drawn and rendered

#### Scenario: a short approval renders only what it lacks
- **Key:** `image-generation:approved-count:only-the-shortfall-renders`
- **Layers:** unit
- **WHEN** an approval of count three already holds one image
- **THEN** two more are rendered

### Requirement: A render records how long it took

The system SHALL record in every render the seconds the endpoint took to produce it, from submission to the image's
arrival.

A session's limit is estimated from what renders actually took; a record without the time can only be guessed from.

#### Scenario: a render carries its duration
- **Key:** `image-generation:duration:a-render-carries-its-duration`
- **Layers:** unit
- **WHEN** a render is written
- **THEN** its record carries the seconds it took

### Requirement: A flat flow is its subject with the face chain ending early and a flat style

The system SHALL hold a flat flow equal to its subject flow but for its style: the schema byte for
byte; the graph equal but for the identity node's `end_at`, below one; and the manifest equal once the identifier,
`ip_weight` and the prompt's trailer and negative are set aside, the trailer gaining `flat color, cel shading, anime
coloring, colorful` and the negative `realistic, photorealistic, 3d, semi-realistic`. A difference anywhere else SHALL
fail the suite naming the file.

```
flows/summon-anime-wai/            flows/summon-flat-anime-wai/
  schema.json              ══▶       byte-identical
  graph.json  end_at 1     ──▶       end_at below 1
  flow.json   ip_weight    ──▶       a lower ip_weight; the flat trailer and negative
```

The face is set in the early steps, and the rendering style in the late ones, so ending the face chain early keeps
the likeness and frees the style. A flat flow is a variant, compared with summon on the same sheet and seed, never a
migration of it ([D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is)).

#### Scenario: the flat flow's files equal the subject's
- **Key:** `image-generation:flat:files-equal-the-subject`
- **Layers:** unit
- **WHEN** a flat flow's schema is compared with its subject's
- **THEN** it is byte-identical

#### Scenario: the graph differs only in the face chain's end
- **Key:** `image-generation:flat:the-graph-differs-in-the-face-chains-end`
- **Layers:** unit
- **WHEN** a flat flow's graph is compared with its subject's
- **THEN** the identity node's `end_at` is below one, and nothing else differs

#### Scenario: the manifest differs only in the style
- **Key:** `image-generation:flat:the-manifest-differs-in-the-style`
- **Layers:** unit
- **WHEN** a flat flow's manifest is compared with its subject's, the identifier, `ip_weight` and the prompt's trailer
  and negative set aside
- **THEN** they are equal
- **AND** the trailer and the negative hold the flat terms

### Requirement: A semireal and a vivid flow are their subject's face chain ending early, in a style of their own

The system SHALL hold `summon-semireal-anime-wai` and `summon-vivid-anime-wai` each equal to `summon-anime-wai` but
for its style, as a flat flow is held: the schema byte for byte; the graph equal but for the identity
node's `end_at`, below one; and the manifest equal once the identifier, `ip_weight` and the prompt's trailer and
negative are set aside. The semireal flow's trailer and negative SHALL be its subject's; the vivid flow's trailer SHALL
be its subject's, and its negative SHALL gain `realistic, photorealistic, 3d, semi-realistic, monochrome, greyscale,
muted color`. A difference anywhere else SHALL fail the suite naming the file.

```
summon-anime-wai ─▶ face chain ending early, lower ip_weight ─┬─▶ summon-semireal-anime-wai  summon's prompt
                                                              ├─▶ summon-flat-anime-wai      the flat terms
                                                              └─▶ summon-vivid-anime-wai     no muted colour
```

Ending the face chain early keeps the likeness and frees the look; the prompt then sets how far the look moves. Each
was chosen by eye on the operator's photographs, as the cohort count cannot read a drawn face
([D46](../../../docs/decisions.md#d46--a-semireal-and-a-vivid-flow-are-flats-face-chain-in-other-looks)).

#### Scenario: their files equal the subject's
- **Key:** `image-generation:styled:files-equal-the-subject`
- **Layers:** unit
- **WHEN** the semireal or the vivid flow's schema is compared with its subject's
- **THEN** it is byte-identical

#### Scenario: their graph differs only in the face chain's end
- **Key:** `image-generation:styled:the-graph-differs-in-the-face-chains-end`
- **Layers:** unit
- **WHEN** the semireal or the vivid flow's graph is compared with its subject's
- **THEN** the identity node's `end_at` is below one, and nothing else differs

#### Scenario: their manifest differs only in its style
- **Key:** `image-generation:styled:the-manifest-differs-in-the-style`
- **Layers:** unit
- **WHEN** the semireal or the vivid flow's manifest is compared with its subject's, the identifier, `ip_weight` and the
  prompt's trailer and negative set aside
- **THEN** they are equal
- **AND** the trailer and the negative hold that flow's terms

### Requirement: An unrecognised or misspelled manifest key is refused, naming what it carries

The system SHALL refuse to load a flow whose manifest carries any top-level key the build does not
recognise, naming the key. The refusal SHALL NOT require the flow to be executed.

Every declared key is required, so a misspelt key is two failures: the key the build reads is absent, and a key it
does not read is present. A manifest carrying `taggr` and no `tagger`, refused for the absence alone, sends the
operator to add a second key rather than fix the one they wrote.

#### Scenario: an unrecognised manifest key is refused naming it
- **Key:** `image-generation:manifest:unknown-key-is-refused`
- **Layers:** unit
- **WHEN** a flow manifest carries a top-level key the build does not recognise
- **THEN** loading it is refused naming that key
- **AND** the refusal does not require the flow to be executed

#### Scenario: a misspelled key is refused naming what it carries
- **Key:** `image-generation:manifest:a-misspelled-key-is-refused`
- **Layers:** unit
- **WHEN** a flow manifest carries a near-miss spelling of a key the build reads
- **THEN** loading it is refused naming the key it carries
- **AND** the refusal names the unrecognised key rather than only the absent one

### Requirement: A flow renders on another flow's seeds when the operator names it, reading no copy's origin

When the operator names a source flow, the system SHALL render one image per seed of that flow's latest
render group for the same run, reading the seeds from filenames alone, and SHALL record the source flow on
each render. It SHALL refuse a run whose source flow has no render before any endpoint is acquired, SHALL
refuse a flow named as its own source, and SHALL accept neither a count nor an explicit seed beside a source.
It SHALL NOT read the flow's approval for where it came from: a copy holds
its own fields and seeds
([D49](../../../docs/decisions.md#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once)).

```
isekai render <runs> S=1 T=S
   free pass: assemble S and T
   pod: render S into its latest approval's group, then T on those seeds
```

A render on the same seed starts from the same noise, so two flows differ only in what the operator changed
between them; a fresh seed would add a difference of its own as large as the one measured.

#### Scenario: one render per source seed
- **Key:** `image-generation:seeds-from:one-render-per-source-seed`
- **Layers:** unit
- **WHEN** a flow is rendered with a source flow named and the source holds renders for the run
- **THEN** the flow renders exactly the source's latest group's seeds
- **AND** each render's record names the source flow

#### Scenario: a run without a source render is refused before the session
- **Key:** `image-generation:seeds-from:no-source-render-is-refused-first`
- **Layers:** unit
- **WHEN** a source flow is named and a run holds no render of it
- **THEN** the run is refused naming the source flow and the command that renders it
- **AND** no endpoint is contacted

#### Scenario: a flow is not its own source
- **Key:** `image-generation:seeds-from:a-flow-is-not-its-own-source`
- **Layers:** unit
- **WHEN** the source flow named is one of the flows being rendered
- **THEN** the invocation is refused naming the flow

#### Scenario: a source excludes a count and explicit seeds
- **Key:** `image-generation:seeds-from:excludes-count-and-seeds`
- **Layers:** unit
- **WHEN** a source flow is named beside a count or an explicit seed
- **THEN** the invocation is refused before any run is opened

### Requirement: A render is discarded whole, and its approval goes with its last render

The system SHALL let the operator discard one render by its image's path: it SHALL delete the image, then its record,
then, when that leaves the outputs group empty or holding failure records alone, those records and the group. It SHALL
refuse a path that names no render, deleting nothing. A discard that removes an approval's group SHALL then delete that
approval, its prompt, its failure records and its source copy; every older approval of the flow with no render — no
group, or one holding failure records alone — SHALL go the same way, its group's failure records and its group with it,
and, where the approval was the flow's newest, so SHALL the draft waiting above it and that draft's source copy. Nothing
SHALL be cancelled back to a draft. A flow left with no approval SHALL lose every file under its sheets, reviews,
prompts and sources and those directories, and its outputs directory when empty, and its own caption, WD14 and tag
lists, each kind where `photo/` holds that kind, keeping its own empty directory, which is its assignment; the
photograph's caption and tag lists in `photo/` SHALL stay. An approval whose group still holds an image SHALL stay,
lacking the discarded image, and the next render SHALL render what it lacks, its listed seeds first. A newer approval
with no group, and every outputs group no approval going names, SHALL stay.

A render is a likeness of a person ([the threat model](../../../THREAT_MODEL.md)), so a failed one is deleted, never
hidden. The image goes first, so a discard cut short leaves a record with no image, which reads as unrendered, as a
render cut short does. An approval with no image left would read as *approved* and render the same seed again, and a
draft or a sheet left behind would offer the deleted work for review again: the operator deleted it to be rid of it
([D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)). A
failure record is no render, so a group holding nothing else would keep an approval the operator deleted the last image
of. A flow written before the shared description (D17) holds its own copy of it; every flow reads `photo/`'s, so the
copy goes once `photo/` holds that kind, and the flow's folder empties. A newer approval with no render yet is waiting
for its render, not left by one.

```
outputs/001/ 42.png 42.render.json 77.png 77.render.json 001.error.1.transient.json   review/ 001.approved.json
   discard 42 ─▶ outputs/001/ 77.png 77.render.json 001.error.1.transient.json   001 stays, short of one
   discard 77 ─▶ outputs/001/ failure records alone ─▶ they and the group go
              ─▶ prompts/001.json, review/001.approved.json gone
              ─▶ no approval left ─▶ sheets/ review/ prompts/ outputs/ gone, and wd14/ tags/ captions/ where
                 photo/ holds that kind ─▶ <flow>/ empty: assigned
```

#### Scenario: the image and its record are deleted, and nothing else
- **Key:** `image-generation:discard:the-image-and-its-record-are-deleted`
- **Layers:** unit
- **WHEN** one render of a group holding two is discarded
- **THEN** its image and its record are gone
- **AND** the other render, the approval and the prompt are as they were

#### Scenario: an emptied group is removed
- **Key:** `image-generation:discard:an-emptied-group-is-removed`
- **Layers:** unit
- **WHEN** the only render of a group is discarded through the render stage alone
- **THEN** the group's directory is gone
- **AND** the approval and its prompt are as they were

#### Scenario: failure records go with the group's last render
- **Key:** `image-generation:discard:failure-records-go-with-the-last-render`
- **Layers:** unit
- **WHEN** the renders of a group also holding a failure record are discarded one by one through the render stage alone
- **THEN** the group and its failure record stay while a render is left
- **AND** the last discard deletes the image, its record, the failure record and the group's directory, and the
  approval and its prompt are as they were

#### Scenario: the approval is left short
- **Key:** `image-generation:discard:the-approval-is-left-short`
- **Layers:** unit
- **WHEN** one render of the newest approval, rendered to its count of two, is discarded
- **THEN** the approval lacks one image

#### Scenario: the approval goes with its last render
- **Key:** `image-generation:discard:the-approval-goes-with-its-last-render`
- **Layers:** unit
- **WHEN** the newest approval's group is gone, a draft waits above it, and an older approval still holds an image
- **THEN** the approval, its prompt, its failure records and its source copy are deleted, and so is the waiting draft
- **AND** no draft is written, and the older approval and its group are as they were

#### Scenario: older approvals with no render go
- **Key:** `image-generation:discard:older-render-less-approvals-go`
- **Layers:** unit
- **WHEN** an approval's group is gone, an older approval has no group and the oldest still holds an image
- **THEN** the approval and the older one with no group are deleted
- **AND** the oldest stays, and an approval whose group holds an image is never deleted

#### Scenario: a group holding failure records alone is no render
- **Key:** `image-generation:discard:a-group-of-failure-records-is-no-render`
- **Layers:** unit
- **WHEN** an approval's group is gone, an older approval's group holds a failure record alone, and the oldest still
  holds an image
- **THEN** the approval, the older one, its failure record and its group are deleted
- **AND** the oldest and its group stay

#### Scenario: a flow with no approval left keeps only its assignment
- **Key:** `image-generation:discard:a-flow-with-no-approval-keeps-its-assignment`
- **Layers:** unit
- **WHEN** the group of a flow's only approval is gone
- **THEN** the flow's directory is empty, and the photograph's caption and tag lists are as they were
- **AND** an outputs group no approval names, holding an image, stays with its outputs directory

#### Scenario: a flow's own description goes where photo/ holds it
- **Key:** `image-generation:discard:a-flows-own-description-goes`
- **Layers:** unit
- **WHEN** the group of a flow's only approval is gone, and the flow holds its own caption, WD14 and tag lists while
  `photo/` holds a caption and a WD14 list but no tag list
- **THEN** the flow's own caption and WD14 lists and their directories are gone
- **AND** its own tag list stays, and `photo/` is as it was

#### Scenario: a path naming no render is refused
- **Key:** `image-generation:discard:a-path-naming-no-render-is-refused`
- **Layers:** unit
- **WHEN** the path given is a sidecar, a prompt, or a file outside an outputs group
- **THEN** the discard is refused, naming the form a render's path takes
- **AND** no file is deleted

### Requirement: A render applies the model its approval names, and records it

The system SHALL, when it assembles a prompt and builds a graph, apply the choice the approval names, or the flow's
first choice where the approval names none: the choice's checkpoint on the `checkpoint` role, its LoRA's name and
strength for model and clip on the `lora` role, its prompt words over the flow's, and its dials over the flow's.
Where the flow has the `lora` role and the choice names no LoRA, the system SHALL leave the loader out of the graph, so
that every input that read the loader reads what the loader read. It SHALL refuse an approval naming an id the flow
does not offer, naming the ids it offers, before any graph is submitted. It SHALL record in each render the id of the
choice applied, as an optional key that moves no format version.

```
loader node removed     every input reading [loader, 0] reads the loader's own `model`
                        every input reading [loader, 1] reads the loader's own `clip`
```

A graph that names no checkpoint or LoRA of the choice's is the flow's own, so a flow with one plain choice builds
the graph it always built, and the record's digests still bind what ran. The id is what a person reads. A loader at
strength zero would still need a file to name, so a choice without a LoRA drops the node instead.

#### Scenario: a choice's LoRA is patched into the graph
- **Key:** `image-generation:render-model:a-choices-lora-is-patched-into-the-graph`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose second choice names a LoRA
- **THEN** the `lora` role's node holds that LoRA's name and strength for model and clip

#### Scenario: a choice without a LoRA leaves the loader out
- **Key:** `image-generation:render-model:a-choice-without-a-lora-leaves-the-loader-out`
- **Layers:** unit
- **WHEN** a graph is built for a flow with the `lora` role and a choice that names no LoRA
- **THEN** the graph holds no loader node
- **AND** every input that read the loader reads what the loader read

#### Scenario: a choice's words replace the flow's
- **Key:** `image-generation:render-model:a-choices-words-replace-the-flows`
- **Layers:** unit
- **WHEN** a prompt is assembled for a choice that sets a trailer and a negative
- **THEN** the prompt holds the choice's trailer where the flow's would be
- **AND** the negative is the choice's

#### Scenario: an approval naming no model renders the first choice
- **Key:** `image-generation:render-model:no-model-renders-the-first-choice`
- **Layers:** unit
- **WHEN** a flow with one plain choice is rendered from an approval that names no model
- **THEN** the graph submitted equals the flow's own graph patched as it always was
- **AND** the render records the first choice's id

#### Scenario: an approval naming a model the flow does not offer is refused
- **Key:** `image-generation:render-model:an-unoffered-model-is-refused`
- **Layers:** unit
- **WHEN** an approval names an id the flow's choices lack
- **THEN** the render is refused naming the id and the ids the flow offers
- **AND** no graph is submitted

#### Scenario: a render records the model it applied
- **Key:** `image-generation:render-model:a-render-records-its-model`
- **Layers:** unit
- **WHEN** a render is written from an approval that names a model
- **THEN** its record holds that id as `model`

### Requirement: A gothic flow is the semireal flow's graph behind a LoRA

The system SHALL hold `summon-gothic-ill` equal to `summon-semireal-anime-wai` but for its LoRA and its choices: the
schema byte for byte; the graph equal once a `LoraLoader` node is set aside, with every input that read the
checkpoint's model or clip reading the loader and the VAE still the checkpoint's; and the manifest equal once the
identifier, `ip_weight`, the nodes, the models, the choices, the draft rules and the prompt's trailer and negative
are set aside. A difference anywhere else SHALL fail the suite naming the file.

```
checkpoint ─▶ LoraLoader ─▶ identity ─▶ sampler ─▶ hires pass
     └─ clip ─▶ LoraLoader ─▶ clip skip ─▶ the prompts
     └─ vae ──────────────────────────────▶ every decode and encode
```

The gothic look is a LoRA over the semireal look, so what else it differs in is a tuning nobody measured
([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

#### Scenario: its schema equals the semireal flow's
- **Key:** `image-generation:gothic:the-schema-equals-the-semireal-flows`
- **Layers:** unit
- **WHEN** the gothic flow's schema is compared with the semireal flow's
- **THEN** it is byte-identical

#### Scenario: its graph differs only in the loader
- **Key:** `image-generation:gothic:the-graph-differs-only-in-the-loader`
- **Layers:** unit
- **WHEN** the gothic flow's graph is compared with the semireal flow's, the loader set aside
- **THEN** every input that read the checkpoint's model or clip reads the loader, and nothing else differs

#### Scenario: its manifest differs only in its style
- **Key:** `image-generation:gothic:the-manifest-differs-only-in-its-style`
- **Layers:** unit
- **WHEN** the gothic flow's manifest is compared with the semireal flow's, the listed keys set aside
- **THEN** they are equal
- **AND** `ip_weight` is 0.9

### Requirement: A grid role snaps the decode to a coarse grid, from the photograph's size

The system SHALL let a flow declare the node roles `grid_down` and `grid_up`, both or neither, and SHALL refuse at load,
naming the flow and the missing role, a flow declaring one without the other. The role `grid_down` SHALL cost the dials
`grid_cell` and `grid_method`, and a manifest missing one SHALL be refused at load naming it. A render SHALL patch
`grid_down` with the canvas divided by `grid_cell` and with `grid_method` as its scaling method, and `grid_up` with the
canvas, the canvas being the size the photograph's own header gives. It SHALL refuse, before any graph is submitted, a
cell that is not a positive whole number dividing both sides of the canvas, and a method the scaler does not offer.

```
decode ─▶ grid_down  canvas ÷ cell, grid_method ─▶ grid_up  canvas, nearest-exact ─▶ save
```

A snap down by a cell and back up by the nearest pixel makes every cell one flat block. The two nodes agree about the
canvas, so a flow with one of them would save a small image or resize nothing, and the suite is green: each is refused
where a test can see it. A cell that does not divide the canvas would round the blocks unevenly, so it is refused
rather than rounded.

#### Scenario: a grid role costs its dials
- **Key:** `image-generation:grid:a-grid-role-costs-its-dials`
- **Layers:** unit
- **WHEN** a manifest declares `grid_down` and its `dials` lack `grid_cell` or `grid_method`
- **THEN** loading it is refused naming the dial

#### Scenario: one grid role without the other is refused
- **Key:** `image-generation:grid:one-grid-role-without-the-other-is-refused`
- **Layers:** unit
- **WHEN** a manifest declares `grid_down` and not `grid_up`, or `grid_up` and not `grid_down`
- **THEN** loading it is refused naming the flow and the missing role

#### Scenario: the grid is patched from the photograph's size
- **Key:** `image-generation:grid:the-grid-is-patched-from-the-photographs-size`
- **Layers:** unit
- **WHEN** a graph is built for a flow declaring both grid roles, from a photograph whose canvas the cell divides
- **THEN** `grid_down` holds the canvas divided by the cell and the method the dials name
- **AND** `grid_up` holds the canvas

#### Scenario: a cell that does not divide the canvas is refused
- **Key:** `image-generation:grid:a-cell-that-does-not-divide-the-canvas-is-refused`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose `grid_cell` does not divide a side of the canvas
- **THEN** the build is refused naming the flow, the cell and the canvas
- **AND** no graph is submitted

#### Scenario: a method the scaler lacks is refused
- **Key:** `image-generation:grid:a-method-the-scaler-lacks-is-refused`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose `grid_method` is not one the scaler offers
- **THEN** the build is refused naming the flow and the method
- **AND** no graph is submitted

#### Scenario: a flow with no grid roles builds as it did
- **Key:** `image-generation:grid:a-flow-with-no-grid-roles-builds-as-it-did`
- **Layers:** unit
- **WHEN** a graph is built for a flow declaring neither grid role
- **THEN** no node is patched by either role and the graph is the one it was

### Requirement: A flow offers the models its manifest lists, the first of them its default

The system SHALL read from every flow manifest a non-empty list of model choices, the first the default, and the
rules a draft starts by. A choice SHALL hold an identifier-safe `id` that is unique in the flow and a `label`, and
MAY hold a checkpoint's file name, a LoRA's name and strength, prompt words that replace the flow's prefix, trailer
or negative, and values for dials the flow declares. The system SHALL refuse at load, naming the flow and the choice,
a list that is empty, an `id` that is unsafe or repeated, a key it does not read, a choice naming a checkpoint in a
flow with no `checkpoint` role, a choice naming a LoRA in a flow with no `lora` role, a dial the flow does not
declare, and a draft rule naming a field the schema lacks.

```
model_choices[0]  the default   its checkpoint and LoRA are the ones graph.json names, where it names them
model_choices[1…] the others    each patched over the graph at render
```

A model is chosen once, by id, and every render names it. A choice that needs a node the graph lacks, or names a
dial nothing reads, would fail on a rented GPU, so each is refused where a test can see it. A choice that names no
LoRA in a flow with a `lora` role renders without the loader, so a flow may offer a model with a LoRA beside one
without ([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

#### Scenario: a flow with no choice is refused
- **Key:** `image-generation:models:a-flow-with-no-choice-is-refused`
- **Layers:** unit
- **WHEN** a manifest's `model_choices` is empty
- **THEN** loading it is refused naming the flow and the key

#### Scenario: an unsafe or repeated id is refused
- **Key:** `image-generation:models:an-unsafe-or-repeated-id-is-refused`
- **Layers:** unit
- **WHEN** two choices of one flow share an `id`, or an `id` is not identifier-safe
- **THEN** loading it is refused naming the id

#### Scenario: a choice needing a role the flow lacks is refused
- **Key:** `image-generation:models:a-choice-needing-a-missing-role-is-refused`
- **Layers:** unit
- **WHEN** a choice names a checkpoint and the flow has no `checkpoint` role, or names a LoRA and the flow has no
  `lora` role
- **THEN** loading it is refused naming the choice and the role

#### Scenario: a choice with a dial the flow lacks is refused
- **Key:** `image-generation:models:a-choice-dial-the-flow-lacks-is-refused`
- **Layers:** unit
- **WHEN** a choice's `dials` names a dial the flow does not declare
- **THEN** loading it is refused naming the choice and the dial

#### Scenario: a draft rule naming no field is refused
- **Key:** `image-generation:models:a-draft-rule-naming-no-field-is-refused`
- **Layers:** unit
- **WHEN** a manifest's `draft` names a field the flow's schema does not declare
- **THEN** loading it is refused naming the field

#### Scenario: a choice without a LoRA is allowed in a flow with a LoRA role
- **Key:** `image-generation:models:a-choice-without-a-lora-is-allowed-in-a-lora-flow`
- **Layers:** unit
- **WHEN** a flow declares the `lora` role and one of its choices names no LoRA
- **THEN** the flow loads

#### Scenario: the graph holds the default choice's files
- **Key:** `image-generation:models:the-graph-holds-the-default-choices-files`
- **Layers:** unit
- **WHEN** a tracked flow's graph is read
- **THEN** its checkpoint and LoRA names are the first choice's, where the first choice names them
- **AND** every file any choice names is among the flow's `models`

### Requirement: A pixel flow is the vivid flow's face chain on the models it offers, snapped to a grid

The system SHALL hold `summon-pixel-ill` equal to `summon-vivid-anime-wai` but for its look: the schema byte for byte;
the graph equal once the hires nodes, the two grid nodes, a `LoraLoader` node and the inputs that read it, the
checkpoint's file name and the save node's source are set aside; and the manifest equal once the identifier,
`ip_weight`, the nodes, the dials, the models, the prompt's prefix, trailer and negative, and the model choices are set
aside. A difference anywhere else SHALL fail the suite naming the file. The flow SHALL declare no hires role and the
dials of none, SHALL offer two choices, `nova` first, naming its checkpoint, and `core`, naming the base checkpoint, a
LoRA, words of its own and a finer grid, and SHALL hold in its `models` both checkpoints and the LoRA and not the
upscaler.

```
summon-vivid-anime-wai ─▶ no hires pass, a grid snap after the decode,
                          a loader the first choice leaves out ─▶ summon-pixel-ill
```

The prototype's hires pass smeared the grid, and a snap after the decode squares the pixels. The face chain, the pose
and the sampler stay the vivid flow's, so what differs is the look and nothing else
([D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is)).

#### Scenario: its schema equals the vivid flow's
- **Key:** `image-generation:pixel:the-schema-equals-the-vivid-flows`
- **Layers:** unit
- **WHEN** the pixel flow's schema is compared with the vivid flow's
- **THEN** it is byte-identical

#### Scenario: its graph differs only in the grid
- **Key:** `image-generation:pixel:the-graph-differs-only-in-the-grid`
- **Layers:** unit
- **WHEN** the pixel flow's graph is compared with the vivid flow's, the listed nodes and inputs set aside
- **THEN** every other node and input is equal
- **AND** the save node reads the second grid node, which reads the first, which reads the first decode

#### Scenario: its manifest differs only in its look
- **Key:** `image-generation:pixel:the-manifest-differs-only-in-its-look`
- **Layers:** unit
- **WHEN** the pixel flow's manifest is compared with the vivid flow's, the listed keys set aside
- **THEN** they are equal
- **AND** `ip_weight` is 0.9, `grid_cell` is 8 and `grid_method` is `area`

#### Scenario: it offers two models and holds their files
- **Key:** `image-generation:pixel:it-offers-two-models-and-holds-their-files`
- **Layers:** unit
- **WHEN** the pixel flow is loaded
- **THEN** its choices are `nova` and `core` in that order, and `nova` names the checkpoint the graph loads
- **AND** its `models` hold both checkpoints and the LoRA, and not the upscaler

#### Scenario: it builds its grid from the photograph's size
- **Key:** `image-generation:pixel:it-builds-its-grid-from-the-photographs-size`
- **Layers:** unit
- **WHEN** a graph is built for the pixel flow from a photograph
- **THEN** its first grid node is the canvas divided by 8 and its second is the canvas

#### Scenario: its first model builds without the loader
- **Key:** `image-generation:pixel:its-first-model-builds-without-the-loader`
- **Layers:** unit
- **WHEN** a graph is built for the pixel flow from an approval that names no model
- **THEN** the graph holds no loader and loads `nova`'s checkpoint

#### Scenario: its second model builds a finer grid
- **Key:** `image-generation:pixel:its-second-model-builds-a-finer-grid`
- **Layers:** unit
- **WHEN** a graph is built for the pixel flow from an approval that names `core`
- **THEN** the first grid node is the canvas divided by 4 with the method `nearest-exact`
- **AND** the loader holds `core`'s LoRA at its strength and the checkpoint is the base's

### Requirement: A cartoon flow is the vivid flow's graph behind a LoRA

The system SHALL hold `summon-cartoon-ill` equal to `summon-vivid-anime-wai` but for its LoRA and its words: the schema
byte for byte; the graph equal once a `LoraLoader` node is set aside, with every input that read the checkpoint's model
or clip reading the loader and the VAE still the checkpoint's; and the manifest equal once the identifier, `ip_weight`,
the nodes, the models, the model choices and the prompt's trailer and negative are set aside. A difference anywhere
else SHALL fail the suite naming the file. The flow SHALL offer one choice, `sakimichan`, naming its LoRA, whose file is
a Civitai file.

```
checkpoint ─▶ LoraLoader ─▶ identity ─▶ sampler ─▶ hires pass
     └─ clip ─▶ LoraLoader ─▶ clip skip ─▶ the prompts
     └─ vae ──────────────────────────────▶ every decode and encode
```

The cartoon look is a LoRA over the vivid look, so what else it differs in is a tuning nobody measured
([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

#### Scenario: its schema equals the vivid flow's
- **Key:** `image-generation:cartoon:the-schema-equals-the-vivid-flows`
- **Layers:** unit
- **WHEN** the cartoon flow's schema is compared with the vivid flow's
- **THEN** it is byte-identical

#### Scenario: its graph differs only in the loader
- **Key:** `image-generation:cartoon:the-graph-differs-only-in-the-loader`
- **Layers:** unit
- **WHEN** the cartoon flow's graph is compared with the vivid flow's, the loader set aside
- **THEN** every input that read the checkpoint's model or clip reads the loader, and nothing else differs

#### Scenario: its manifest differs only in its style
- **Key:** `image-generation:cartoon:the-manifest-differs-only-in-its-style`
- **Layers:** unit
- **WHEN** the cartoon flow's manifest is compared with the vivid flow's, the listed keys set aside
- **THEN** they are equal
- **AND** `ip_weight` is 0.9

#### Scenario: its one model names a Civitai file
- **Key:** `image-generation:cartoon:its-one-model-names-a-civitai-file`
- **Layers:** unit
- **WHEN** the cartoon flow is loaded
- **THEN** its one choice is `sakimichan` and names a LoRA the Civitai manifest declares
- **AND** the graph builds the loader from that choice at its strength
