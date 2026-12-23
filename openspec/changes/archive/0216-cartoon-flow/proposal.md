---
bump: minor
version: v0.99
after: [0215-pixel-flow]
---

# Cartoon flow

The cartoon flow on Sakimichan cartoonish, and New Pixel Core as the pixel flow's second model, both fetched from Civitai at session time with the key kept on this machine.

Reading map: [design](design.md) holds the Civitai manifest, the ask, the landing, the session's order, the estimate, the bypass and the flows. [tasks](tasks.md) holds the phases in that order. The grilling's answers are in the brief beside this proposal.

## Why

[style-models](../0213-style-models/proposal.md) built the choice of model, and [pixel-flow](../0215-pixel-flow/proposal.md)
made the second style flow. The files the next flows need live on Civitai, which gives a file only to a bearer of a key,
and the manifest's rule of pinned sources does not fit them.

So the key stays on this machine: the session asks Civitai
for a link that grants one file, and the pod fetches by that link, checks the digest and lands the file beside its place.
A choice with no LoRA may then sit beside one with a LoRA, so the pixel flow keeps its first look and gains `core`.

## What Changes

- `config/civitai_models.json` declares each file by destination, digest, size and Civitai version; a flow's
  files are held to either manifest, and no file is in both.
- `CIVITAI_API_KEY` is read from this machine's environment and `.env`, goes only to the ask, and is stripped from the
  environment handed to the session's tools. A queue naming a Civitai file without it is refused before anything is rented.
- The session asks for one link per file the queue needs, then lands the files after the endpoint answers and before the
  first render, trying again after a failure. A file the pod holds with the right digest is skipped.
- The quote and the limit carry a landing of `style_models_s` seconds, folded into the page's `boot_s`; Render is
  disabled for a queue naming a Civitai file when the surface holds no key.
- A choice of a flow with the role `lora` may name no LoRA: the render leaves the loader out and the graph reads the
  checkpoint. The refusal of `0213-style-models` is withdrawn.
- A choice's grid dials win over the flow's.
- The pixel flow gains the loader node, its base checkpoint and LoRA in `models`, and the choice `core` after `nova`; its
  digest is re-pinned and named in the changelog.
- The flow `summon-cartoon-ill` is added: the vivid flow's graph with a loader, one choice `sakimichan`; its digest
  pinned and named in the changelog; offered in the hub after the pixel flow.
- `THREAT_MODEL.md`, `.env.example`, `docs/decisions.md` (D80 and amendments), `docs/pins.md`, `docs/modules.md`,
  `docs/data-flow.md`, `README.md` and `AGENTS.md` say it.

Per requirement:

- MODIFIED `The manifest declares every model a flow's choices name, and the fetcher classifies the loader` (`model-provisioning`).
- ADDED `A Civitai file is declared with its digest and size, and held to the flows that name it` (`model-provisioning`).
- ADDED `A Civitai file lands on the pod at session time by a link that grants one file` (`model-provisioning`).
- MODIFIED `A render session's limit is estimated from its work, at most the configured ceiling` (`cli`).
- ADDED `A render whose choice names a Civitai file is refused before anything is rented when its key or its link is lacking` (`cli`).
- ADDED `Render is disabled for a queue naming a Civitai file when the surface holds no Civitai key` (`ui`).
- MODIFIED `A flow is a flat directory of named files whose manifest declares and never computes` (`image-generation`).
- REMOVED `A flow offers the models its manifest lists, and the first is its default` (`image-generation`), and ADDED
  as `A flow offers the models its manifest lists, the first of them its default`: a MODIFIED block cannot drop the
  scenario of a `lora` role with a choice naming no LoRA.
- MODIFIED `A render applies the model its approval names, and records it` (`image-generation`).
- REMOVED `A pixel flow is the vivid flow's face chain on its own checkpoint, snapped to a grid` (`image-generation`),
  and ADDED as `A pixel flow is the vivid flow's face chain on the models it offers, snapped to a grid`: a MODIFIED
  block cannot drop the scenario of the one model.
- ADDED `A cartoon flow is the vivid flow's graph behind a LoRA` (`image-generation`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `model-provisioning`: the Civitai manifest and the landing.
- `cli`: the key, the links and the estimate of a render session.
- `ui`: Render disabled without the key.
- `image-generation`: the choice without a LoRA, the pixel flow's second model and the cartoon flow.

## Impact

- `isekai/foundation/civitai.py` and `isekai/boundary/civitai.py` are new; `isekai/foundation/flow.py`,
  `isekai/boundary/gpu.py`, `isekai/pipeline/generate.py`, `isekai/interface/plan.py`, `isekai/interface/render.py` and
  `isekai/interface/ui/routes/rendering.py` change.
- `config/civitai_models.json` is new; `config/render.json` and `config/ui.json` change; `flows/summon-pixel-ill/` changes and
  `flows/summon-cartoon-ill/` is new.
- `isekai/foundation/README.md` and `isekai/boundary/README.md` take the new modules.
- `tests/test_civitai.py` is new; `tests/test_flow.py`, `tests/test_generate.py`, `tests/test_render.py`,
  `tests/test_ui_api.py` and the recorded pass under `tests/record/` change.
- `THREAT_MODEL.md`, `.env.example`, `docs/`, `README.md` and `AGENTS.md`.
- The pod image, `config/models.json`, `config/image.json` and the fetcher are not touched: this version needs no rebuild.

## Not in this change

- The image's rebuild, its re-pin and its proof on a pod: the person's, for the files `0213-style-models` and `0215-pixel-flow` put in the image's manifest. This version needs no rebuild.
- Moving the Hugging Face style models to session time; a palette cut for the pixel flow.
- A render on a pod: the person's, after the release, with the key in `.env`.
