## MODIFIED Requirements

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
