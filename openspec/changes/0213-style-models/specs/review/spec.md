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
