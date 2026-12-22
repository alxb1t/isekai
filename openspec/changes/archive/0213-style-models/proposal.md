---
bump: minor
version: v0.96
debt: [0000·U1]
---

# Style models

A flow offers a choice of model, made on Review and named on the render; two style flows use it, gothic and pixel, each a hub column.

Reading map: [design](design.md) holds the manifest's new keys, the types and where each refusal lives, [tasks](tasks.md) holds the phases that build the choice, the gothic flow, the card and the documents.

## Why

A look that is a LoRA or another checkpoint is a new flow today, and every flow draws on the one WAI checkpoint. The
person wants one hub column per style and the model chosen per approval. This version builds the flow's side of that:
the manifest lists the models, the draft and the approval carry the pick, and the render applies and names it, first
for the gothic flow, whose LoRAs are the first models to compare.

## What Changes

- The flow manifest moves to format 6 with the required keys `model_choices` and `draft`; each shipped flow declares
  a plain choice and no draft rules, and is re-pinned.
- A draft and an approval carry an optional `model`; a draft first written from a sheet, or from another flow's approval,
  starts by the flow's draft rules.
- The prompt and the graph a render builds apply the approval's choice, and the render's record names it.
- The fetcher classifies `LoraLoader`, and the models manifest and its deriver gain the two gothic LoRAs; the image record is
  re-derived.
- The flow `summon-gothic-ill` is added and offered in the hub.
- The card 0000·U1 is paid: the run folder is named `.factory/local/` where a tracked file still said `.minions/`.
- `docs/decisions.md` gains [D79](../../../docs/decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one) and amends [D8](../../../docs/decisions.md#d8--the-base), [D12](../../../docs/decisions.md#d12--the-flow-owns-the-prompts-fixed-words), [D14](../../../docs/decisions.md#d14--a-flow-is-one-flat-directory), [D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is) and [D29](../../../docs/decisions.md#d29--what-summon-preserves); the guide, the pins page and the operator's pages say so.

Per requirement:

- ADDED `A flow offers the models its manifest lists, and the first is its default` (`image-generation`).
- ADDED `A render applies the model its approval names, and records it` (`image-generation`).
- ADDED `A gothic flow is the semireal flow's graph behind a LoRA` (`image-generation`).
- MODIFIED `A flow is a flat directory of named files whose manifest declares and never computes` (`image-generation`):
  the manifest also declares the models it offers and the rules a draft starts by.
- ADDED `A draft and an approval carry the model the operator chose` (`review`).
- ADDED `A draft starts by its flow's draft rules` (`review`).
- ADDED `The manifest declares every model a flow's choices name, and the fetcher classifies the loader`
  (`model-provisioning`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `image-generation`: the manifest's format, the choice of model, its application and record, and the gothic flow.
- `review`: the draft's and the approval's `model`, and the draft's rules.
- `model-provisioning`: the models a choice names are declared, and the loader is classified.

## Impact

- `isekai/foundation/flow.py`, `isekai/foundation/artifacts.py`, `isekai/pipeline/generate.py`,
  `isekai/pipeline/review/records.py`, `isekai/pipeline/review/drafts.py`, `isekai/pipeline/review/approval.py`,
  `isekai/pipeline/review/budget.py`, `isekai/interface/verbs/runner.py`, `isekai/interface/ui/routes/reviewing.py`,
  `isekai/interface/drafting.py`, `isekai/boundary/provision.py`, `tools/derive_manifest.py`, `config/models.json`,
  `config/image.json`, `config/ui.json`, the shipped flows' manifests under `flows/` and the new
  `flows/summon-gothic-ill/`.
- `tests/test_flow.py`, `tests/test_review.py`, `tests/test_generate.py`, `tests/test_provision.py`,
  `tests/test_manifest.py`, `tests/test_infra.py`, `tests/test_pipeline_cli.py`,
  `tests/test_artifact_bytes.py`, `tests/test_record.py`, `tests/test_metric_scripts.py`, the goldens under
  `tests/golden/` and the record under `tests/record/`.
- `AGENTS.md`, `docs/decisions.md`, `docs/pins.md`, `docs/data-flow.md`, `README.md`, `.gitignore`,
  `scripts/metrics/backlog.py`, `scripts/metrics/conformance.py` and the records under `metrics/changes/` that name
  `.minions`.
- The pod image: its record is re-derived and its rebuild is the person's, so a render of the gothic flow fails on the pod
  until then.

## Not in this change

- The cartoon flow and New Pixel Core: each lacks a second source the manifest's rule accepts, or any; their brief waits on the person.
- The image's rebuild from `main`, its re-pin and its proof on a pod: the person's, after the third release. Until the re-pin, a render of a style flow fails on the pod, which does not hold the files.
- Landing style models at session time; a label map for the hub's columns; a CLI flag for the model.
- A flow mixing choices with a LoRA and choices without one; a palette cut for the pixel flow.
- A paydown beyond the one card.
