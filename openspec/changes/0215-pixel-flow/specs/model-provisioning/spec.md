## ADDED Requirements

### Requirement: A checkpoint a choice names has two pinned sources and its digest

The system SHALL declare in the models manifest the checkpoint of each flow's model choice that names one beyond the
base's, each with two sources at pinned revisions, its digest and its size. A source that is not at a pinned revision, or
an entry with fewer than two sources, SHALL fail the suite, and a checkpoint beyond the base that no flow's choice names
SHALL fail it too.

A choice's checkpoint is fetched by the pod at boot from this manifest and from no other place, so an entry with one
source is a render that fails when that mirror goes. The digest is the one the checkpoint's publisher lists, read from
each mirror, so either source yields the same bytes. The deriver's own entry is written to match, and the weekly drift
run is what holds the two equal
([D8](../../../docs/decisions.md#d8--the-base)).

#### Scenario: the pixel checkpoint has two sources and its digest
- **Key:** `model-provisioning:checkpoints:a-checkpoint-a-choice-names-has-two-sources`
- **Layers:** unit
- **WHEN** the manifest's entry for the pixel flow's checkpoint is read
- **THEN** it holds two sources, each at a revision of forty hex digits
- **AND** it holds the digest and the size the checkpoint's publisher lists

#### Scenario: a checkpoint no flow names is refused
- **Key:** `model-provisioning:checkpoints:a-checkpoint-no-flow-names-is-refused`
- **Layers:** unit
- **WHEN** the manifest declares a checkpoint beyond the base that no tracked flow's model choice names
- **THEN** the suite fails naming the checkpoint
