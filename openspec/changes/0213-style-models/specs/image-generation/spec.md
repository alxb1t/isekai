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
- **AND** that digest equals the one the provisioning manifest declares for the same destination
- **AND** a flow whose digest disagrees with the provisioning manifest fails the suite naming the flow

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

## ADDED Requirements

### Requirement: A flow offers the models its manifest lists, and the first is its default

The system SHALL read from every flow manifest a non-empty list of model choices, the first the default, and the
rules a draft starts by. A choice SHALL hold an identifier-safe `id` that is unique in the flow and a `label`, and
MAY hold a checkpoint's file name, a LoRA's name and strength, prompt words that replace the flow's prefix, trailer
or negative, and values for dials the flow declares. The system SHALL refuse at load, naming the flow and the choice,
a list that is empty, an `id` that is unsafe or repeated, a key it does not read, a choice naming a checkpoint in a
flow with no `checkpoint` role, a choice naming a LoRA in a flow with no `lora` role, a flow with a `lora` role whose
choice names no LoRA, a dial the flow does not declare, and a draft rule naming a field the schema lacks.

```
model_choices[0]  the default   its checkpoint and LoRA are the ones graph.json names
model_choices[1…] the others    each patched over the graph at render
```

A model is chosen once, by id, and every render names it. A choice that needs a node the graph lacks, or names a
dial nothing reads, would fail on a rented GPU, so each is refused where a test can see it. A flow with a `lora`
role and a choice without one would render another choice's LoRA under its name
([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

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

#### Scenario: a flow with a LoRA role and a choice without one is refused
- **Key:** `image-generation:models:a-lora-flow-needs-a-lora-in-each-choice`
- **Layers:** unit
- **WHEN** a flow declares the `lora` role and one of its choices names no LoRA
- **THEN** loading it is refused naming the choice

#### Scenario: the graph holds the default choice's files
- **Key:** `image-generation:models:the-graph-holds-the-default-choices-files`
- **Layers:** unit
- **WHEN** a tracked flow's graph is read
- **THEN** its checkpoint and LoRA names are the first choice's, where the first choice names them
- **AND** every file any choice names is among the flow's `models`

### Requirement: A render applies the model its approval names, and records it

The system SHALL, when it assembles a prompt and builds a graph, apply the choice the approval names, or the flow's
first choice where the approval names none: the choice's checkpoint on the `checkpoint` role, its LoRA's name and
strength for model and clip on the `lora` role, its prompt words over the flow's, and its dials over the flow's.
It SHALL refuse an approval naming an id the flow does not offer, naming the ids it offers, before any graph is
submitted. It SHALL record in each render the id of the choice applied, as an optional key that moves no format
version.

A graph that names no checkpoint or LoRA of the choice's is the flow's own, so a flow with one plain choice builds
the graph it always built, and the record's digests still bind what ran. The id is what a person reads.

#### Scenario: a choice's LoRA is patched into the graph
- **Key:** `image-generation:render-model:a-choices-lora-is-patched-into-the-graph`
- **Layers:** unit
- **WHEN** a graph is built for a flow whose second choice names a LoRA
- **THEN** the `lora` role's node holds that LoRA's name and strength for model and clip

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
