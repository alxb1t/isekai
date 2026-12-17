## MODIFIED Requirements

### Requirement: A schema is a declared field list inside its flow

The system SHALL read the field list from a schema document inside the flow's own directory that
declares, in order, each field's name, whether it is scored, and the vocabulary suffix convention that
applies to it. The schema SHALL NOT declare a version and SHALL NOT declare a vocabulary. A render prompt SHALL take
the fields in the schema's order alone; a video's sentence about the still SHALL take them in the order the `video`
capability states.

The schema is data, so it is checked without running anything, and a second schema is a file rather than a branch.
It carries no version: the flow's digest proves the field list byte for byte, and a changed field list is a new
flow, compared with the old one over one cohort. It declares no vocabulary because the flow does — the flow is the
unit that is frozen, selected, rendered and compared
([D14](../../../docs/decisions.md#d14--a-flow-is-one-flat-directory)).

The one ordering is the render prompt's. A video's sentence is prose about the still, read by a video model, and puts
framing and count before hair, and silhouette before colour, so it reads as a sentence; it orders no render prompt.

#### Scenario: field order in the schema is the order in the prompt
- **Key:** `sheet:schema:field-order-is-declared-once`
- **Layers:** unit
- **WHEN** a render prompt is assembled from a sheet
- **THEN** the fields appear in the order the schema declares
- **AND** no second ordering is defined anywhere else but the video sentence's, in `isekai/pipeline/video.py`

#### Scenario: field names are usable as structured-output keys
- **Key:** `sheet:schema:field-names-are-identifier-safe`
- **Layers:** unit
- **WHEN** a schema is loaded
- **THEN** every field name is accepted as a JSON schema property key without transformation
- **AND** the name the instructions use is the same name the structure enforces

#### Scenario: the schema is read from the flow's own directory
- **Key:** `sheet:schema:schema-is-read-from-the-flow`
- **Layers:** unit
- **WHEN** a flow's schema is loaded
- **THEN** it is read from that flow's directory
- **AND** no schema is read from outside a flow directory

#### Scenario: the vocabulary is declared once, by the flow
- **Key:** `sheet:schema:vocabulary-is-declared-by-the-flow`
- **Layers:** unit
- **WHEN** a schema document is loaded
- **THEN** it declares no vocabulary
- **AND** the vocabulary the fill is held against is the one the flow declares
