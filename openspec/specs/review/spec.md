# Capability: `review`

## Purpose

Stage ③: the operator corrects a filled sheet — an editable copy in a directory of its own, validated against the
vocabulary and approved by an exclusive publish — so the machine's sheet is never altered.

## Requirements

### Requirement: The machine's sheet is never edited; review works on a copy

The system SHALL take the sheet into a separate directory before any edit is possible, and SHALL NOT
provide any path by which the stage that filled the sheet has its output altered.

```
sheet directory ──review──▶ review directory: draft ──approve, a rename──▶ approved
(never edited)               (edited in place)                          (never overwritten)
```

The machine's sheet is the baseline the correction is measured against, and editing it in place destroys that
baseline on every run. Separate directories make the guarantee a property of the layout, not a rule a tool is
trusted to follow.

#### Scenario: review copies rather than edits
- **Key:** `review:copy:review-writes-to-its-own-directory`
- **Layers:** unit
- **WHEN** review is invoked for a run and a flow
- **THEN** an editable copy is written into the review directory
- **AND** no file in the sheet directory is created, changed or removed

#### Scenario: review takes the highest available sheet
- **Key:** `review:copy:highest-sheet-is-copied`
- **Layers:** unit
- **WHEN** more than one sheet version exists for a flow
- **THEN** the highest-numbered one is copied
- **AND** the copy records which sheet version it came from

#### Scenario: reviewing again appends rather than replaces
- **Key:** `review:copy:second-review-appends`
- **Layers:** unit
- **WHEN** review is invoked for a flow that already has an approved copy
- **THEN** a new numbered draft is written from the approved one
- **AND** the existing approved copy is left exactly as it was

### Requirement: Saving is not approving

The system SHALL treat an edited but unapproved copy as a draft, SHALL leave it editable for as long as
the operator wants, and SHALL make approval a separate, explicit act.

A sheet must be parkable half-edited, because the whole reason the two directories exist is that sheets
diverge under human editing over minutes or days. Approval being its own act is also what lets the
directory listing answer whether the stage is finished.

#### Scenario: a draft is not treated as complete
- **Key:** `review:approval:draft-is-not-done`
- **Layers:** unit
- **WHEN** a draft exists and has not been approved
- **THEN** the stage is reported as not complete
- **AND** downstream stages refuse to proceed from it

#### Scenario: approval renames rather than rewrites
- **Key:** `review:approval:approve-validates-then-renames`
- **Layers:** unit
- **WHEN** a draft is approved
- **THEN** the artifact's bytes are unchanged and its name declares it approved
- **AND** approval is decidable from the filename alone

#### Scenario: the approved artifact is never silently replaced
- **Key:** `review:approval:approved-is-not-overwritten`
- **Layers:** unit
- **WHEN** an approved artifact exists for a flow
- **THEN** no command overwrites it
- **AND** producing a corrected version means writing the next number

### Requirement: Approval validates every tag against the vocabulary and refuses on an unknown one

The system SHALL check every tag in every field against the vocabulary at approval, SHALL refuse
approval naming each tag that is not in it, and SHALL state the reason honestly — that the tag is not
in the vocabulary's prediction set, rather than that it is not a real tag.

A tag that merely looks canonical passes every later check on its way into the prompt, so approval is
the last place it can be caught. The honest wording matters: the vocabulary is the set the tag list
predicts, which is a subset of the wider tag corpus, so calling an absent tag unreal overclaims.

#### Scenario: an unknown tag refuses approval
- **Key:** `review:validation:unknown-tag-refuses-approval`
- **Layers:** unit
- **WHEN** a draft contains a tag absent from the vocabulary
- **THEN** approval is refused naming that tag and its field
- **AND** the draft is left untouched for the operator to correct

#### Scenario: the refusal does not overclaim
- **Key:** `review:validation:message-states-the-prediction-set`
- **Layers:** unit
- **WHEN** approval is refused for an unknown tag
- **THEN** the message says the tag is not in the vocabulary's prediction set
- **AND** it does not assert that the tag does not exist

#### Scenario: a missing field refuses approval
- **Key:** `review:validation:missing-field-refuses-approval`
- **Layers:** unit
- **WHEN** a draft does not carry every field the schema declares
- **THEN** approval is refused naming the missing fields
- **AND** an empty field is not treated as missing

### Requirement: Approval warns when the assembled prompt exceeds the encoder's window

The system SHALL estimate the assembled prompt's token count at approval and SHALL warn — not refuse —
when it exceeds the text encoder's window.

A prompt past the window is silently chunked and averaged, so the operator is told. It is a warning, not a
refusal, because the sheet is the truth of what the render was asked to contain; deleting fields to fit would hide
whether a criterion survived.

#### Scenario: an over-long prompt warns and still approves
- **Key:** `review:budget:over-window-warns-not-refuses`
- **Layers:** unit
- **WHEN** the assembled prompt's estimated tokens exceed the encoder's window
- **THEN** a warning states the estimate and the window
- **AND** approval still succeeds

#### Scenario: a sheet inside the window by its tags and past it assembled warns
- **Key:** `review:budget:a-sheet-past-the-window-only-assembled-warns`
- **Layers:** unit
- **WHEN** a sheet's tags alone fit the encoder's window and the flow's prefix and trailer carry the prompt past it
- **THEN** a warning states the assembled count and the window
- **AND** approval still succeeds

### Requirement: The approved artifact records whether a human changed anything

The system SHALL record on the approved artifact whether its content differs from the sheet it was
copied from.

Whether a sheet was corrected decides which route a render measures, and without this record it is an assumption
rather than a fact on disk. It also lets the machine's draft be rendered as a control — approved unedited, and
recorded as such.

#### Scenario: an untouched copy is recorded as unedited
- **Key:** `review:provenance:unedited-copy-is-declared`
- **Layers:** unit
- **WHEN** a draft is approved without having been changed
- **THEN** the artifact records that it was not edited
- **AND** it records the sheet version it came from

#### Scenario: a changed copy is recorded as edited
- **Key:** `review:provenance:edited-copy-is-declared`
- **Layers:** unit
- **WHEN** a draft's content differs from its source sheet
- **THEN** the artifact records that it was edited
- **AND** the record does not depend on the operator having said so

### Requirement: This stage refuses to the operator and writes no error record

The system SHALL report a refusal from review or approval to the operator and exit with a failure
status, and SHALL NOT write an error record or consume a retry budget for it.

Error records keep a batch from halting on one photograph. Review has no batch and no unattended retry: the
operator is present, and a refusal is a message to them, not state for a later resume.

#### Scenario: a refusal is reported and leaves no error record
- **Key:** `review:refusal:no-error-record-is-written`
- **Layers:** unit
- **WHEN** review or approval refuses
- **THEN** the reason is reported and the command exits with a failure status
- **AND** no error record is written into the run directory

### Requirement: A draft is updated in place by one function, and a changed field set is refused

The system SHALL provide one way to replace a draft's field values in place, SHALL leave the draft's
version number and the sheet it records as its source unchanged, and SHALL refuse an update whose set of
field names differs from the set the draft already carries.

A second writer without a single owner is how two envelopes drift apart in one directory. Checking the field set at
the one write point turns a missing field and a field the schema lacks from a property the editing surface is
trusted to have into a property of the pipeline, at the cost of one comparison.

#### Scenario: an update replaces the values and keeps the version
- **Key:** `review:draft-update:values-are-replaced-in-place`
- **Layers:** unit
- **WHEN** a draft's field values are updated
- **THEN** the draft keeps its version number and the sheet version it records
- **AND** no new artifact is created in the review directory

#### Scenario: an update that adds or drops a field is refused
- **Key:** `review:draft-update:a-changed-field-set-is-refused`
- **Layers:** unit
- **WHEN** an update is submitted whose field names differ from the draft's
- **THEN** it is refused
- **AND** the draft on disk is unchanged

#### Scenario: an update against a flow with no draft is refused
- **Key:** `review:draft-update:no-draft-refuses-the-update`
- **Layers:** unit
- **WHEN** an update is submitted for a flow whose review directory holds no draft
- **THEN** it is refused
- **AND** nothing in the review directory is created

### Requirement: The token budget is counted over the prompt the renderer reads

The system SHALL report a sheet's token cost as a count over the assembled positive prompt — the flow's
prefix, the sheet's tags and the flow's trailer, joined as the renderer joins them — and SHALL report
alongside it each field's own share of that count and the fixed overhead that is not any field's.

The count is steered by while a sheet is corrected, when tags are added and the budget is crossed. A count that
omits the prefix and trailer understates what the text encoder reads, so a sheet reported inside the budget can be
past it and silently chunked. The shares and the overhead come from the same call, so they sum to the total and
answer the operator's real question: which tag goes.

#### Scenario: the total is the assembled prompt's, not the tags' alone
- **Key:** `review:budget:count-covers-the-assembled-prompt`
- **Layers:** unit
- **WHEN** a sheet's token budget is reported for a flow
- **THEN** the total accounts for the flow's prompt prefix and trailer as well as the sheet's tags

#### Scenario: the per-field shares and the overhead reconcile with the total
- **Key:** `review:budget:shares-and-overhead-sum-to-the-total`
- **Layers:** unit
- **WHEN** a sheet's token budget is reported
- **THEN** the per-field shares and the stated overhead sum to the total
- **AND** a field with no tags contributes nothing

#### Scenario: a field absent from the sheet does not fail the count
- **Key:** `review:budget:an-absent-field-is-counted-as-empty`
- **Layers:** unit
- **WHEN** a token budget is reported for a sheet that is missing one of the schema's fields
- **THEN** the count succeeds
- **AND** the absent field contributes nothing to the total

### Requirement: A draft carries the sheet's schema document and field map through to its approval

The system SHALL copy into each draft the schema document and the field map the sheet records, and SHALL
copy them from the draft into the approval, where the sheet records them.

The approval is what the render reads, and a person's corrections are checked against the sheet's schema and
vocabulary. The field map routed the sheet before any correction; carrying it forward keeps the approval
able to say, from its own record, which table the fields it started from came through.

#### Scenario: an approval names the schema document and field map of its sheet
- **Key:** `review:copy:the-sheet-records-are-carried`
- **Layers:** unit
- **WHEN** a sheet recording a schema document and a field map is copied to a draft and approved
- **THEN** the draft and the approval each record the same schema document and field map
- **AND** a sheet that records no field map yields a draft and an approval that record none

### Requirement: A draft carries how many images to render and which seeds, and approval checks them

The system SHALL carry in a draft, and into its approval, a count of images and a list of seeds, SHALL read a draft
or approval without them as a count of one and no seeds, and SHALL refuse approval of a count below the number of
seeds listed, a seed outside the range a render accepts, or a seed listed twice, naming the field.

What the operator approves includes how many attempts the sheet gets and at which seeds. An old draft reads as it
always rendered. A seed listed twice would render one image twice.

#### Scenario: an old draft reads as one image
- **Key:** `review:renders:an-old-draft-reads-as-one`
- **Layers:** unit
- **WHEN** a draft without a count or seeds is read
- **THEN** it reads as a count of one and no seeds

#### Scenario: a count below its seeds is refused
- **Key:** `review:renders:a-count-below-its-seeds-is-refused`
- **Layers:** unit
- **WHEN** approval is asked for a draft with a count of one and two seeds
- **THEN** it is refused naming the count

#### Scenario: a seed out of range is refused
- **Key:** `review:renders:a-seed-out-of-range-is-refused`
- **Layers:** unit
- **WHEN** approval is asked for a draft with a negative seed
- **THEN** it is refused naming the seed

#### Scenario: a repeated seed is refused
- **Key:** `review:renders:a-repeated-seed-is-refused`
- **Layers:** unit
- **WHEN** approval is asked for a draft listing seed 144 twice
- **THEN** it is refused naming the seed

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
draft naming no model and an approval naming none hold the same one, the flow's first choice. Where the flow is given,
a draft that names the flow's first choice SHALL hold the same model as one that names none, and a model the flow no
longer offers SHALL differ from any other.

An unchanged revision renders images that already exist, so refusing costs nothing and rendering costs money. A seed
the approval neither lists nor rendered is a change, and so is a count above the listed seeds, which draws new ones; so
is a model, which renders other images from the same seed. An approval that names none is the first choice's, as a
render reads it ([D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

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

#### Scenario: another model alone is a change
- **Key:** `review:revise:another-model-alone-is-a-change`
- **Layers:** unit
- **WHEN** approval is asked for a revision with its approval's fields and seeds and a model that approval did not
  render
- **THEN** it is approved

#### Scenario: a model the flow no longer offers is a change
- **Key:** `review:revise:a-model-the-flow-no-longer-offers-is-a-change`
- **Layers:** unit
- **WHEN** approval is asked for a revision with its approval's fields and seeds and a model the flow offers, whose
  approval names an id the flow no longer offers
- **THEN** it is approved

#### Scenario: the first choice named is the model unnamed
- **Key:** `review:revise:the-first-choice-named-is-the-model-unnamed`
- **Layers:** unit
- **WHEN** approval is asked for a revision with its approval's fields and seeds, naming the flow's first choice,
  and its approval names no model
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

### Requirement: An approval nothing of its own flow derives from can be cancelled back to its draft

The system SHALL cancel a flow's newest approval by writing the draft it was approved from — its fields, renders,
sheet, vocabulary, schema document and field map, and its producer without what approval added — and then deleting the
approval, leaving every older approval in place, and SHALL cancel an approval that is itself a copy by deleting it,
naming what the flow is left on: the draft open above what lies beneath, else the approval beneath, which stays
approved. It SHALL refuse, writing nothing and naming the reason and a way on that succeeds, while anything derives
from the approval — a prompt, a render group or a failure record numbered for it — and while a later draft exists,
naming a waiting draft rather than its discard while anything derives. A cancel interrupted between its writing and
its deleting SHALL be finished by running it again. A cancel asked of a flow with no approval SHALL change nothing:
with a draft open it SHALL say the flow is at its draft, and with none it SHALL refuse naming `review`. Another flow's
copy of the approval, an approval drafted from it and a waiting draft drafted from it SHALL NOT hold the cancel.

An approved artifact is never silently replaced: cancelling is an explicit act, and it is refused once anything has
been made from the approval, so no output loses the sheet that made it. What another flow took holds its own copy, so
it holds nothing here. A copy has no draft of its own, and `approve --from` copies the source's newest approval
again; deleting it takes back only the copy, so what it was written over stands. A draft written before the delete
leaves a crash reading as still approved, which approving already does.

```
NNN.approved.json ─▶ write NNN.draft.json ─▶ delete NNN.approved.json
                         crash here: both on disk, read as approved; cancel again finishes
```

#### Scenario: a cancel restores the draft
- **Key:** `review:cancel:a-cancel-restores-the-draft`
- **Layers:** unit
- **WHEN** an approval nothing derives from is cancelled
- **THEN** its draft holds the approval's fields and renders, and the approval is gone
- **AND** the flow reads as a draft

#### Scenario: an older approval stays
- **Key:** `review:cancel:an-older-approval-stays`
- **Layers:** unit
- **WHEN** a revision approved over a rendered approval is cancelled
- **THEN** the older approval is unchanged and the flow reads as re-opened

#### Scenario: anything made from it refuses the cancel
- **Key:** `review:cancel:anything-made-from-it-refuses`
- **Layers:** unit
- **WHEN** a cancel is asked while a prompt, a render group or a failure record is numbered for the approval
- **THEN** it is refused naming what derives and the way on
- **AND** no file changes
- **AND** with a draft waiting above it, that draft is named rather than its discard

#### Scenario: what another flow took holds no cancel
- **Key:** `review:cancel:what-another-flow-took-holds-no-cancel`
- **Layers:** unit
- **WHEN** another flow holds a copy of the approval, an approval drafted from it, or a waiting draft drafted from it
- **THEN** the cancel restores the approval's draft
- **AND** the other flow's files are as they were

#### Scenario: a copy is deleted, and a re-opened sheet is refused
- **Key:** `review:cancel:a-copy-is-deleted-and-a-reopened-sheet-refused`
- **Layers:** unit
- **WHEN** a cancel is asked for an approval with a later draft, then for a copy over the flow's own approval
- **THEN** the first is refused naming its draft's discard, and the copy alone is deleted
- **AND** the cancel names the approval beneath, and the flow reads as approved
- **AND** copying again writes the same copy

#### Scenario: an interrupted cancel finishes when run again
- **Key:** `review:cancel:an-interrupted-cancel-finishes`
- **Layers:** unit
- **WHEN** a flow holds an approval and the draft a cancel wrote beside it
- **THEN** it reads as approved, and cancelling again leaves only the draft

#### Scenario: a flow with no approval has nothing to cancel
- **Key:** `review:cancel:a-flow-with-no-approval-has-nothing-to-cancel`
- **Layers:** unit
- **WHEN** a cancel is asked for a flow with a draft and no approval, then for a flow with neither
- **THEN** the first changes nothing and says the flow is at its draft
- **AND** the second is refused naming `review`, and no file changes

### Requirement: An unapproved draft can be discarded, with its source copy and nothing else

The system SHALL delete a flow's highest-numbered draft when asked, only while it is unapproved, with the source copy
held under its number, and SHALL refuse, naming the approval, when that number is approved. A discard SHALL leave the
flow's sheets and its assignment as they are, whichever way the draft was written.

A waiting draft blocks a revision; deleting the operator's own unfinished edit is the way out, and the one deletion
review makes. A source copy belongs to the draft of its number, so it goes with it; the flow stays, as a draft
discarded leaves nothing that names another flow
([D50](../../../docs/decisions.md#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)).

#### Scenario: a draft is discarded
- **Key:** `review:discard:a-draft-is-discarded`
- **Layers:** unit
- **WHEN** a flow's highest draft is unapproved and is discarded
- **THEN** that draft is gone and every approval is unchanged

#### Scenario: an approval is never discarded
- **Key:** `review:discard:an-approval-is-never-discarded`
- **Layers:** unit
- **WHEN** discarding is asked for a flow whose highest number is approved
- **THEN** it is refused and no file changes

#### Scenario: a drafted draft goes alone
- **Key:** `review:discard:a-drafted-draft-goes-alone`
- **Layers:** unit
- **WHEN** a draft from another flow's image, in a flow holding nothing but it, its source copy and its sheet, is
  discarded
- **THEN** the draft and its source copy are gone
- **AND** the sheet and the flow's directory stay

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
