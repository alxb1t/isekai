## ADDED Requirements

### Requirement: The manifest declares every model a flow's choices name, and the fetcher classifies the loader

The system SHALL declare in the models manifest each checkpoint and LoRA that a flow's model choices name, each with
two pinned sources and its digest, and SHALL classify the `LoraLoader` node, as a node that names its file in its own
inputs, among the node classes the fetcher knows. A graph holding a node class that is not classified SHALL fail the
suite.

A choice's file is named by the manifest of the flow and not by its graph, so a gate that read the graph alone would
pass a flow whose second choice has nothing to load. A LoRA names its file in its own inputs, as a checkpoint does, so
the classification holds it without an extra file.

#### Scenario: the loader is classified
- **Key:** `model-provisioning:loras:the-loader-is-classified`
- **Layers:** unit
- **WHEN** a graph holding a `LoraLoader` node is checked against the fetcher's classification
- **THEN** no node class is unclassified
- **AND** the file the node names is checked against the manifest

#### Scenario: a LoRA a choice names has two sources
- **Key:** `model-provisioning:loras:a-lora-a-choice-names-has-two-sources`
- **Layers:** unit
- **WHEN** the manifest's entries for the LoRAs the flows' choices name are read
- **THEN** each holds two sources at pinned revisions and a digest

#### Scenario: every file a choice names is in the manifest
- **Key:** `model-provisioning:loras:every-file-a-choice-names-is-in-the-manifest`
- **Layers:** unit
- **WHEN** a tracked flow's choices are read
- **THEN** each checkpoint and LoRA a choice names has a manifest entry
- **AND** its digest equals the flow's own for that file
