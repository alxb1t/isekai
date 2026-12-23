## MODIFIED Requirements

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

## ADDED Requirements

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

## REMOVED Requirements

### Requirement: A flow offers the models its manifest lists, and the first is its default

**Reason:** Its scenario `image-generation:models:a-lora-flow-needs-a-lora-in-each-choice` refused a flow with the
`lora` role whose choice names no LoRA, and this change lets such a choice load and leaves the loader out of its graph.
The scenario cannot be dropped in place — `openspec` treats a MODIFIED requirement as a whole-block replacement and
refuses to drop a scenario from one — so the requirement is removed and re-added.

**Migration:** *A flow offers the models its manifest lists, the first of them its default*, in this change's ADDED
block. Every other scenario is carried with its key. The refusal's place is taken by
`image-generation:models:a-choice-without-a-lora-is-allowed-in-a-lora-flow`, and the loader's bypass is
`image-generation:render-model:a-choice-without-a-lora-leaves-the-loader-out`.

### Requirement: A pixel flow is the vivid flow's face chain on its own checkpoint, snapped to a grid

**Reason:** Its scenario `image-generation:pixel:it-offers-the-one-model-and-holds-its-checkpoint` held the pixel flow
to one choice and its `models` to no base checkpoint, and this change gives it a second choice, `core`, on the base
checkpoint and a LoRA. The scenario cannot be dropped from a MODIFIED block, so the requirement is removed and re-added.

**Migration:** *A pixel flow is the vivid flow's face chain on the models it offers, snapped to a grid*, in this
change's ADDED block. Every other scenario is carried with its key. The one-model scenario's place is taken by
`image-generation:pixel:it-offers-two-models-and-holds-their-files`, beside
`image-generation:pixel:its-first-model-builds-without-the-loader` and
`image-generation:pixel:its-second-model-builds-a-finer-grid`.
