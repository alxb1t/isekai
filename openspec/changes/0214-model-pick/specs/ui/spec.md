## ADDED Requirements

### Requirement: Review offers the flow's models and saves the pick with the draft

The system SHALL answer a review input with the models its flow offers, each as an id and a label in the manifest's
order, and with the model its draft or approval holds, or null where it holds none. A draft update SHALL take the
model as an optional key, SHALL leave the draft's model as it was where the update names none, and SHALL refuse an
id the flow does not offer, naming the ids it offers and leaving the draft as it was. The token budget the input and
the update answer SHALL count the prompt of the model the draft holds, or of the flow's first where the flow does
not offer it. Review SHALL show the models in ④ as a select of labels, the draft's model chosen or, where it holds
none, the flow's first; SHALL save a pick with the draft in the one update, outside the undo history; and SHALL show
a flow that offers one model, an approved sheet and a model the flow no longer offers as text, never as a select.

```
GET review input ─▶ models [{id, label}…], model | null
PUT draft        ─▶ fields, renders, model?     refused: an id the flow lacks
④ renders block  ─▶ model   [ MoriiMee Gothic Niji ▾ ]   images [−] 1 [+] …
```

A pick is what the operator approves, as the count and the seeds are, so it travels with them. A sheet that holds no
model renders the flow's first choice, and the select says so by showing it. A model the flow no longer offers is shown
by its id, since a label would be a guess.

#### Scenario: an input carries the flow's models
- **Key:** `ui:model-pick:an-input-carries-the-flows-models`
- **Layers:** unit
- **WHEN** the review input of a flow that offers two models is read
- **THEN** its `models` hold each id and label in the manifest's order
- **AND** its `model` is null while the draft holds none, and the draft's id once it does

#### Scenario: an update saves the model
- **Key:** `ui:model-pick:an-update-saves-the-model`
- **Layers:** unit
- **WHEN** a draft update names a model the flow offers
- **THEN** the draft holds that id
- **AND** an update naming none leaves it as it was

#### Scenario: an update naming a model the flow does not offer is refused
- **Key:** `ui:model-pick:an-unoffered-model-is-refused`
- **Layers:** unit
- **WHEN** a draft update names an id the flow does not offer
- **THEN** it is refused naming that id and the ids the flow offers
- **AND** the draft on disk is unchanged

#### Scenario: the budget counts the chosen model's words
- **Key:** `ui:model-pick:the-budget-counts-the-chosen-models-words`
- **Layers:** unit
- **WHEN** a draft update names a model whose trailer is longer than the flow's first
- **THEN** the budget the update answers is the first model's budget and the trailer's added tokens
- **AND** an update naming none counts over the model the draft already holds

#### Scenario: an input holding an unoffered model still opens
- **Key:** `ui:model-pick:an-input-holding-an-unoffered-model-still-opens`
- **Layers:** unit
- **WHEN** the review input of a draft whose file holds an id the flow does not offer is read
- **THEN** it is answered, its `model` that id
- **AND** its budget counts the flow's first model

#### Scenario: an update over an unoffered model counts the flow's first
- **Key:** `ui:model-pick:an-update-over-an-unoffered-model-counts-the-first`
- **Layers:** unit
- **WHEN** a draft update names no model and its draft's file holds an id the flow does not offer
- **THEN** it is accepted, and its budget counts the flow's first model

#### Scenario: the select lists the models by label
- **Key:** `ui:model-pick:the-select-lists-the-models-by-label`
- **Layers:** unit
- **WHEN** ④ is drawn for a draft of a flow that offers two models
- **THEN** it holds a select whose options are the labels in the manifest's order
- **AND** the model the draft holds is selected, the first where it holds none

#### Scenario: one model, an approval or an unoffered model is text
- **Key:** `ui:model-pick:one-model-an-approval-or-an-unoffered-model-is-text`
- **Layers:** unit
- **WHEN** ④ is drawn for a flow that offers one model, for an approved sheet, or for a draft holding an id the flow
  lacks
- **THEN** it holds no select
- **AND** it shows the model's label, or the id where the flow lacks it

#### Scenario: a pick is saved with the draft
- **Key:** `ui:model-pick:a-pick-is-saved-with-the-draft`
- **Layers:** unit
- **WHEN** the operator picks a model on Review
- **THEN** the draft update the page sends names it beside the fields and the renders
- **AND** a draft whose model was never picked sends none

### Requirement: A render's large view names the model it was made with

The system SHALL answer a render's detail with the id of the model its record names and with the label the flow now
gives that id, each null where there is none, and the large view's side panel SHALL carry a line naming the model:
the label, the id where the flow no longer offers it, and no line where the record names none. A record it cannot
read SHALL leave the line out and fail nothing else.

A render made before models were recorded names none, and a guess would be a claim. The id is what ran; the label is
the flow's present words for it.

```
render record: model "sinozick"   flow offers it ─▶ "Sinozick"
                                  flow lacks it  ─▶ "sinozick"
                                  record has none ─▶ no line
```

#### Scenario: the detail names the model and its label
- **Key:** `ui:model-pick:a-detail-names-the-model-and-its-label`
- **Layers:** unit
- **WHEN** the detail of a render whose record names a model the flow offers is read
- **THEN** its `model` is the id and its `model_label` is the flow's label for it

#### Scenario: a model the flow no longer offers has no label
- **Key:** `ui:model-pick:a-model-the-flow-no-longer-offers-has-no-label`
- **Layers:** unit
- **WHEN** the detail of a render whose record names an id the flow lacks is read
- **THEN** its `model` is the id and its `model_label` is null

#### Scenario: a render with no model record names none
- **Key:** `ui:model-pick:a-render-with-no-model-names-none`
- **Layers:** unit
- **WHEN** the detail of a render whose record holds no `model`, or cannot be read, is read
- **THEN** its `model` and its `model_label` are null
- **AND** the rest of the detail is answered as it was

#### Scenario: the side panel's line is the label, the id or none
- **Key:** `ui:model-pick:the-side-panels-line-is-the-label-the-id-or-none`
- **Layers:** unit
- **WHEN** the line is made for a detail with a label, for one with an id and no label, and for one with neither
- **THEN** the line reads the label, the id, and nothing
