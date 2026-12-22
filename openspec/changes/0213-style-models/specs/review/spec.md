## ADDED Requirements

### Requirement: A draft and an approval carry the model the operator chose

The system SHALL carry in a draft, and into its approval, the id of one model choice of its flow as an optional key,
SHALL read a draft or approval without it as the flow's first choice, and SHALL write no key into an approval whose
draft has none. A draft's update SHALL take the id and SHALL refuse one the flow does not offer, naming the ids it
offers. A draft written from the flow's own approval, as a re-opened draft or a revision, SHALL carry the approval's
id; a draft or an approval copied from another flow's approval SHALL carry none. Approval SHALL count the window's
warning over the prompt the chosen model reads.

Choosing a model is what the operator approves, as its count and seeds are, and an older approval reads as it always
rendered. Another flow's id means nothing to this one, so a copy across leaves the choice to the flow's default
([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

```
sheet ─▶ draft (model?) ─▶ approval (model?) ─▶ render records the id it applied
                │
                └─ another flow's approval ─▶ no model
```

#### Scenario: an update names the model
- **Key:** `review:model:an-update-names-the-model`
- **Layers:** unit
- **WHEN** a draft is updated with an id its flow offers
- **THEN** the draft holds that id as `model`

#### Scenario: an update naming a model the flow does not offer is refused
- **Key:** `review:model:an-unoffered-model-is-refused`
- **Layers:** unit
- **WHEN** a draft is updated with an id its flow does not offer
- **THEN** the update is refused naming the id and the ids the flow offers
- **AND** the draft is left as it was

#### Scenario: an approval carries the draft's model
- **Key:** `review:model:an-approval-carries-the-drafts-model`
- **Layers:** unit
- **WHEN** a draft holding a `model` is approved
- **THEN** the approval holds the same `model`

#### Scenario: a draft without a model approves byte for byte as before
- **Key:** `review:model:a-draft-without-a-model-approves-as-before`
- **Layers:** unit
- **WHEN** a draft holding no `model` is approved
- **THEN** the approval holds no `model`

#### Scenario: a re-opened draft and a revision carry the model
- **Key:** `review:model:a-reopened-draft-and-a-revision-carry-the-model`
- **Layers:** unit
- **WHEN** a draft is written from the flow's own approval that holds a `model`, by a new version or a revision
- **THEN** the draft holds that `model`

#### Scenario: a copy across flows carries no model
- **Key:** `review:model:a-copy-across-flows-carries-no-model`
- **Layers:** unit
- **WHEN** a draft is written from, or an approval is copied from, another flow's approval that holds a `model`
- **THEN** the draft or the copy holds no `model`

### Requirement: A draft starts by its flow's draft rules

The system SHALL apply the flow's draft rules to the fields of a draft first written from a sheet, or from another
flow's approval, in this order: `replace` sets a field's tags, `add` appends the tags the field lacks, and `drop`
removes tags. It SHALL leave unchanged a draft written from the flow's own approval, and the approval SHALL hold what
the draft held. A tag a rule brings SHALL be held to the vocabulary by approval, as any tag is, and `edited` SHALL
stay the comparison of the fields with the sheet's.

The sheet says what the photograph shows, and a flow may dress the person otherwise; the operator sees the rules'
result on Review and may change it. A draft taken again from its own approval keeps what the operator last agreed
with.

#### Scenario: a draft from a sheet starts by the rules
- **Key:** `review:draft-rules:a-draft-from-a-sheet-starts-by-the-rules`
- **Layers:** unit
- **WHEN** a draft is first written from a sheet for a flow with `replace`, `add` and `drop` rules
- **THEN** a replaced field holds the rule's tags
- **AND** an added field holds its tags then the rule's tags it lacked, and a dropped tag is gone

#### Scenario: a draft from another flow's approval starts by the rules
- **Key:** `review:draft-rules:a-draft-from-another-flow-starts-by-the-rules`
- **Layers:** unit
- **WHEN** a draft is written from another flow's approval for a flow with rules
- **THEN** the rules are applied to the fields it holds

#### Scenario: a draft from the flow's own approval is not changed
- **Key:** `review:draft-rules:a-draft-from-its-own-approval-is-not-changed`
- **Layers:** unit
- **WHEN** a draft is written from the flow's own approval, whose fields a rule would change
- **THEN** its fields are the approval's

#### Scenario: a rule's tag outside the vocabulary is refused at approval
- **Key:** `review:draft-rules:a-rule-tag-outside-the-vocabulary-is-refused`
- **Layers:** unit
- **WHEN** a draft whose rule brought a tag the vocabulary lacks is approved
- **THEN** approval is refused naming the tag

## MODIFIED Requirements

### Requirement: A revision is a draft from the approval that made the image, its seed prefilled

The system SHALL write, for a rendered image, the next numbered draft of its flow copied from the approval the image was
rendered under — whether or not that is the newest — naming that approval in its producer, with a count of one and the
image's seed listed, and recording the image itself — its flow, version and seed — which the approval keeps. It SHALL
refuse, naming why, while the flow holds a waiting draft with edits of its own, a draft naming a `model` among them, and
SHALL replace one equal to its sheet, naming no `model`, at its own number.

A revision starts from what the operator looked at, not from what came after it. Keeping the seed puts the edited sheet
on the same composition; the seed stays editable, so a re-roll is the same act. The image is recorded apart from the
seeds, so an edited seed never loses it. A model the operator chose is work no sheet holds, so replacing it would
lose it.

#### Scenario: a revision copies the image's approval and keeps its seed
- **Key:** `review:revise:a-revision-copies-the-images-approval`
- **Layers:** unit
- **WHEN** an image rendered under approval one is revised after approval two exists
- **THEN** the new draft's fields are approval one's and its producer names approval one
- **AND** its count is one and its seeds are the image's seed

#### Scenario: a revision records its image, and its approval keeps it
- **Key:** `review:revise:a-revision-records-its-image`
- **Layers:** unit
- **WHEN** an image is revised, its seed changed, and the draft approved
- **THEN** the draft and the approval record the image's flow, version and seed

#### Scenario: a waiting draft refuses a revision
- **Key:** `review:revise:a-waiting-draft-refuses`
- **Layers:** unit
- **WHEN** an image is revised while its flow holds a waiting draft with edits of its own
- **THEN** the revision is refused naming that draft
- **AND** no file is written

#### Scenario: a waiting draft naming a model refuses a revision
- **Key:** `review:revise:a-waiting-draft-naming-a-model-refuses`
- **Layers:** unit
- **WHEN** an image is revised while its flow holds a waiting draft equal to its sheet that names a `model`
- **THEN** the revision is refused naming that draft
- **AND** no file is written

#### Scenario: an unedited waiting draft is replaced
- **Key:** `review:revise:an-unedited-waiting-draft-is-replaced`
- **Layers:** unit
- **WHEN** an image is revised while its flow's waiting draft equals its sheet
- **THEN** the revision is written at that draft's number

#### Scenario: a seed with a record and no image is refused
- **Key:** `review:revise:a-record-without-its-image-is-refused`
- **Layers:** unit
- **WHEN** a seed is revised whose record is in its approval's group and whose image is not
- **THEN** the revision is refused naming that seed
- **AND** no file is written

#### Scenario: a seed with an image and no record is revised
- **Key:** `review:revise:an-image-without-its-record-is-revised`
- **Layers:** unit
- **WHEN** a seed is revised whose image is in its approval's group and whose record is not
- **THEN** the revision is written with a count of one and that seed listed

### Requirement: Approval refuses a revision that would reproduce its images

The system SHALL refuse approval of a draft copied from an approval when its fields and its model are that approval's
and every image it would render is of a seed that approval lists or rendered, naming the images it would reproduce. A
draft naming no model and an approval naming none hold the same one, the flow's first choice.

An unchanged revision renders images that already exist, so refusing costs nothing and rendering costs money. A seed
the approval neither lists nor rendered is a change, and so is a count above the listed seeds, which draws new ones; so
is a model, which renders other images from the same seed.

#### Scenario: an unchanged revision is refused
- **Key:** `review:revise:an-unchanged-revision-is-refused`
- **Layers:** unit
- **WHEN** approval is asked for a revision with its approval's fields and model and only seeds that approval lists or
  rendered
- **THEN** it is refused naming the images it would reproduce

#### Scenario: a model alone is a change
- **Key:** `review:revise:a-model-alone-is-a-change`
- **Layers:** unit
- **WHEN** approval is asked for a revision whose only difference is a `model` its approval does not hold
- **THEN** it is approved
- **AND** the approval holds that `model`

#### Scenario: new seeds alone are a change
- **Key:** `review:revise:new-seeds-alone-are-a-change`
- **Layers:** unit
- **WHEN** approval is asked for a revision whose only difference is a seed its approval neither lists nor rendered
- **THEN** it is approved

#### Scenario: a seed with a record and no image is a change
- **Key:** `review:revise:a-seed-with-a-record-and-no-image-is-a-change`
- **Layers:** unit
- **WHEN** approval is asked for a revision whose only difference is a seed its approval does not list and holds a
  record of, with no image
- **THEN** it is approved

#### Scenario: a seed with an image and no record is reproduced
- **Key:** `review:revise:a-seed-with-an-image-and-no-record-is-reproduced`
- **Layers:** unit
- **WHEN** approval is asked for a revision whose only difference is a seed its approval does not list and holds an
  image of, with no record
- **THEN** it is refused naming the images it would reproduce

### Requirement: An approval is copied once from another flow's approval, its seeds with it

When the operator names a source flow, the system SHALL write an approval under the target flow whose fields are the
source flow's latest approval's taken through the target flow's draft rules, validated against the target flow's schema
and the vocabulary as any approval is, and whose renders list the source approval's seeds — its listed seeds, then each
seed its outputs group holds an image of — its count raised to their number where it is lower. The copy SHALL name the
target's newest sheet, SHALL record whether its fields differ from that sheet's, and SHALL record that it is a copy and
SHALL NOT record the source flow or approval. The approve verb SHALL first fill a target holding no sheet from the
photograph's tag list, as the sheet verb fills one; asked of a target holding no sheet without that fill, the copy SHALL
be refused, naming the sheet verb and writing nothing. It SHALL refuse a run whose source flow has no approval, naming
the way out. It SHALL write nothing where the target's newest approval is a copy holding the same fields and the same
seeds, listed or rendered, and SHALL otherwise copy under the target's next number. It SHALL refuse a source that is the
target itself or no tracked flow, before any run is opened.

```
runs/<id>/summon-anime-wai/review/001.approved.json      renders {count 2, seeds []} · outputs/001/ 11.png 12.png
        │  approve --flow control-anime-wai --from summon-anime-wai <run>
        │  control-anime-wai/sheets/ empty? fill 001.json from photo/wd14/ first
        ▼
runs/<id>/control-anime-wai/review/001.approved.json     same fields; renders {count 2, seeds [11, 12]}; a copy;
                                                         sheet 1, control's own
```

Two flows are compared only on one prompt and one noise. A copy by hand carries the source's identifier; a second
approval by hand lets the prompts drift. The target's own validation keeps the copy honest. The copy lists the source's
seeds, so control and subject render the same seeds until a render names the source (`T=S`): that render reads the
source's latest seeds when it runs, and the copy's fields follow the source's only when the approve verb copies again. A
target that has rendered the seeds the source lists is in step, so a copy made before the source rendered is not
copied again once both have. The source's approval can always be cancelled or deleted with its renders. The copy's
sheet is the target's own, so a revision of the copy compares against a sheet the target holds
([D49](../../../docs/decisions.md#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once)). A
target whose flow dresses the person otherwise takes the source's fields through its rules, as a draft from them
would, so the copy and the draft agree on what the target renders.

#### Scenario: the fields are copied and validated against the target
- **Key:** `review:copy-from:fields-are-copied-and-validated`
- **Layers:** unit
- **WHEN** a target flow is approved from a source flow's approval
- **THEN** the target's approval carries the source's fields
- **AND** a field the target's schema does not declare refuses the copy naming it

#### Scenario: a copy takes the target's draft rules
- **Key:** `review:copy-from:a-copy-takes-the-targets-draft-rules`
- **Layers:** unit
- **WHEN** a target flow with draft rules is approved from a source flow's approval
- **THEN** the target's approval carries the source's fields with the rules applied
- **AND** a target with no rules carries the source's fields as they are

#### Scenario: the copy carries the source's seeds and names no source
- **Key:** `review:copy-from:the-copy-carries-the-seeds`
- **Layers:** unit
- **WHEN** a target flow is approved from a source approval whose group holds images
- **THEN** the approval's identifier is the target flow's, and its renders list the source's listed seeds, then each
  seed rendered
- **AND** its record says it is a copy and names neither the source flow nor its approval

#### Scenario: the copy names the target's own sheet
- **Key:** `review:copy-from:the-copy-names-the-targets-own-sheet`
- **Layers:** unit
- **WHEN** a target holding a sheet is approved from a source approval
- **THEN** the copy names the target's newest sheet, and whether its fields differ from it
- **AND** a revision of one of the copy's images approves against that sheet
- **AND** a target holding no sheet refuses the copy, naming the sheet verb, and no file is written

#### Scenario: a target with no sheet is filled first
- **Key:** `review:copy-from:a-target-with-no-sheet-is-filled-first`
- **Layers:** unit
- **WHEN** the approve verb copies a source approval into a target holding no sheet
- **THEN** the target's first sheet is filled from the photograph's tag list, and the copy names it

#### Scenario: no source approval refuses the copy
- **Key:** `review:copy-from:no-source-approval-is-refused`
- **Layers:** unit
- **WHEN** the source flow holds no approval for the run
- **THEN** the copy is refused naming the source flow and the command that approves it

#### Scenario: an equal copy writes nothing
- **Key:** `review:copy-from:an-approved-target-writes-nothing`
- **Layers:** unit
- **WHEN** the target's newest approval is a copy holding the fields and renders the copy would hold
- **THEN** nothing is written
- **AND** the existing approval is unchanged

#### Scenario: a copy made before the source rendered is in step once both have
- **Key:** `review:copy-from:a-copy-is-in-step-once-both-have-rendered`
- **Layers:** unit
- **WHEN** a target copied before its source rendered is copied again after both rendered the same seeds
- **THEN** nothing is written
- **AND** a target that has not rendered them is copied again, its renders listing the seeds

#### Scenario: a changed source approval is copied again
- **Key:** `review:copy-from:a-newer-source-approval-is-copied-again`
- **Layers:** unit
- **WHEN** the source's latest approval differs from what the target's newest approval holds, or that is no copy
- **THEN** the source's latest is copied under the target's next number
- **AND** the target's earlier approval is unchanged

#### Scenario: the source is a tracked flow other than the target
- **Key:** `review:copy-from:the-source-is-another-tracked-flow`
- **Layers:** unit
- **WHEN** the source named is the target itself or no tracked flow
- **THEN** the invocation is refused naming it
- **AND** no run is opened

### Requirement: A draft is written once from another flow's approval, holding its own fields, seeds and image

When the operator names a source flow and one of its approvals, the system SHALL write the target flow's draft whose
every field both flows' schemas declare is the source approval's, and whose every other field the target declares is the
target's newest sheet's, recording the target's sheet and neither the source approval nor any image of the source.
Where the operator names one of that approval's images, the system SHALL copy that image into the target's sources,
under the draft's own number, before the draft is written — the **source copy** — and the draft SHALL have a count of
one and that seed listed; naming no image, it SHALL copy none, and its renders SHALL be the approval's seeds, as a
copy's are. A source copy SHALL never count as one of the target's renders. It SHALL approve that draft as an ordinary
approval of the target, never as a copy. It SHALL refuse, naming the way out: a target holding no sheet; a source
holding no such approval; a named image that approval never rendered, or whose image file is gone; a source that is the
target or no tracked flow; and a waiting draft of the target whose fields differ from its sheet's, that names a
`model`, or that renders anything but one drawn seed. A waiting draft equal to its sheet, naming no `model` and
rendering one drawn seed, SHALL be replaced at its own number. A target approval or waiting draft drafted from a source
approval SHALL NOT hold that approval's cancel.

```
source approval vN ──▶ every field both declare ─┐
target newest sheet ──▶ every field it alone has ┴─▶ target draft NNN · its own fields and seeds
source image <seed>.png ──── copied ──────────────▶ target sources/NNN.png
```

The operator corrects a sheet once, in the flow that reads the photograph, and finishes only the fields another flow
adds. A draft the operator never touched holds no work, so replacing it loses nothing; an edited one does, and a
count, a seed, a revision's seed or a model is an edit. A draft from another flow is taken once: it holds its own
fields, seeds and image, so the source approval and its renders can go and leave it whole
([D49](../../../docs/decisions.md#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once),
[D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).

#### Scenario: the shared fields come from the source and the rest from the sheet
- **Key:** `review:draft-from:the-shared-fields-come-from-the-source`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval
- **THEN** each field both flows declare holds the source approval's tags
- **AND** each field only the target declares holds its sheet's tags

#### Scenario: the draft records its sheet and no source approval
- **Key:** `review:draft-from:the-draft-records-no-source-approval`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval
- **THEN** its record names the target's sheet
- **AND** it names neither the source flow nor the source approval's version

#### Scenario: a draft from no image carries the approval's seeds
- **Key:** `review:draft-from:a-draft-from-no-image-carries-the-seeds`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval naming no image, and that approval's group holds images
- **THEN** its renders list the approval's listed seeds, then each seed rendered

#### Scenario: its approval is an ordinary approval
- **Key:** `review:draft-from:its-approval-is-an-ordinary-approval`
- **Layers:** unit
- **WHEN** a draft written from a source approval that differs from the target's sheet is approved
- **THEN** the approval is written, recorded as edited
- **AND** its record names no copy
- **AND** cancelling it restores the draft as it was written

#### Scenario: a target with no sheet is refused
- **Key:** `review:draft-from:a-target-with-no-sheet-is-refused`
- **Layers:** unit
- **WHEN** the target holds no sheet
- **THEN** it is refused naming the command that assigns the target, then Prepare
- **AND** no file is written

#### Scenario: a missing source approval is refused
- **Key:** `review:draft-from:a-missing-source-approval-is-refused`
- **Layers:** unit
- **WHEN** the source holds no approval of the version named
- **THEN** it is refused naming the source flow and that version

#### Scenario: an unedited waiting draft is replaced
- **Key:** `review:draft-from:an-unedited-waiting-draft-is-replaced`
- **Layers:** unit
- **WHEN** the target's waiting draft holds its sheet's fields
- **THEN** a draft from the source approval is written at that draft's number

#### Scenario: an edited waiting draft is refused
- **Key:** `review:draft-from:an-edited-waiting-draft-is-refused`
- **Layers:** unit
- **WHEN** the target's waiting draft differs from its sheet, lists seeds, or asks for more than one image
- **THEN** it is refused naming that draft and the command that discards it
- **AND** the draft is unchanged

#### Scenario: a waiting draft naming a model is refused
- **Key:** `review:draft-from:a-waiting-draft-naming-a-model-is-refused`
- **Layers:** unit
- **WHEN** the target's waiting draft holds its sheet's fields and names a `model`
- **THEN** it is refused naming that draft and the command that discards it
- **AND** the draft is unchanged

#### Scenario: what is drafted from it holds no source cancel
- **Key:** `review:draft-from:what-is-drafted-from-it-holds-no-source-cancel`
- **Layers:** unit
- **WHEN** a cancel is asked for a source approval a target approval and a target waiting draft were drafted from
- **THEN** the source's draft is restored
- **AND** the target's files are as they were

#### Scenario: a draft from an image copies it
- **Key:** `review:draft-from:a-draft-from-an-image-copies-it`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval naming one of its images
- **THEN** the target's sources hold that image's bytes under the draft's number
- **AND** the draft records no image, and a draft naming no image copies none

#### Scenario: an image the approval never rendered is refused
- **Key:** `review:draft-from:an-image-the-approval-never-rendered-is-refused`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval naming a seed it rendered no image for, or whose image file is
  gone
- **THEN** it is refused naming that seed and the command that lists the rendered seeds
- **AND** no file is written

#### Scenario: a draft from an image prefills its seed
- **Key:** `review:draft-from:a-draft-from-an-image-prefills-its-seed`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval naming one of its images
- **THEN** its count is one and its seeds are the image's seed

#### Scenario: an image with no record is drafted from
- **Key:** `review:draft-from:an-image-without-its-record-is-drafted-from`
- **Layers:** unit
- **WHEN** a target is drafted from a source approval naming a seed whose image is in the approval's group and whose
  record is not
- **THEN** the target's sources hold that image's bytes under the draft's number
- **AND** its count is one and its seeds are the image's seed
