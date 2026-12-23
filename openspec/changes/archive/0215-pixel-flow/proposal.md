---
bump: minor
version: v0.98
after: [0214-model-pick]
---

# Pixel flow

A pixel-art flow, `summon-pixel-ill`: the vivid flow's face chain on its own checkpoint, its decode snapped to a coarse grid, offered as a hub column.

Reading map: [design](design.md) holds the grid roles, the flow's graph and manifest, and the checkpoint's entry; [tasks](tasks.md) holds the phases: the roles, the models manifest, the flow and the documents.

## Why

[style-models](../0213-style-models/proposal.md) built the choice of model, and [model-pick](../0214-model-pick/proposal.md)
put it on Review and on the large view; the pixel flow is the second style flow to use it. The prototype's hires pass
smeared the grid, so this flow has none: a snap after the decode, down to the canvas over a cell and back up by the
nearest pixel, makes the pixels square. Its checkpoint is not in the manifest yet, and the quote of a window's first boot
must grow with it.

## What Changes

- The node roles `grid_down` and `grid_up` join the roles a flow may declare. `grid_down` costs the dials `grid_cell` and
  `grid_method`; a flow declaring one role without the other is refused at load. A render patches `grid_down` with the
  canvas divided by the cell and the method, and `grid_up` with the canvas, both from the photograph's size.
- A cell that does not divide the canvas, and a method the scaler lacks, are refused before any graph is submitted.
- `config/models.json` and its deriver gain the checkpoint `checkpoints/novaPixelsXL_v30.safetensors`, with two pinned
  sources and its digest; `config/image.json`'s `files` is re-derived; `boot_s` in `config/render.json` rises to 600.
- The flow `summon-pixel-ill` is added: the vivid flow's schema and graph without the hires pass, with the grid nodes
  after the first decode; one choice, `nova`; its digest pinned and named in the changelog; offered in the hub after the
  gothic flow.
- The guide and the operator's pages name the flow and the grid roles.

Per requirement:

- ADDED `A grid role snaps the decode to a coarse grid, from the photograph's size` (`image-generation`).
- ADDED `A pixel flow is the vivid flow's face chain on its own checkpoint, snapped to a grid` (`image-generation`).
- ADDED `A checkpoint a choice names has two pinned sources and its digest` (`model-provisioning`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `image-generation`: the grid roles and the pixel flow.
- `model-provisioning`: the pixel checkpoint's entry.

## Impact

- `isekai/foundation/flow.py`, `isekai/pipeline/generate.py`, `tools/derive_manifest.py`, `config/models.json`,
  `config/image.json`, `config/render.json`, `config/ui.json`, and the new `flows/summon-pixel-ill/`.
- `tests/test_flow.py`, `tests/test_generate.py`, `tests/test_manifest.py`, and the recorded pass under `tests/record/`.
- `AGENTS.md`, `README.md` and `docs/data-flow.md`.
- `config/models.json` is copied into the pod image, so the image needs a rebuild, a re-pin and a proof on a pod; none of
  them is in this change.

## Not in this change

- The cartoon flow and New Pixel Core: each lacks a second source the manifest's rule accepts, or any; their brief waits on the person.
- The image's rebuild from `main`, its re-pin and its proof on a pod: the person's, after the third release. Until the re-pin, a render of a style flow fails on the pod, which does not hold the files.
- Landing style models at session time; a label map for the hub's columns; a CLI flag for the model.
- A flow mixing choices with a LoRA and choices without one; a palette cut for the pixel flow.
- A paydown beyond the one card.
- A second model for the pixel flow, and any change to the app's Review or large view: the choice machinery is `style-models`' and `model-pick`'s, read here.
