---
bump: minor
version: v0.97
after: [0213-style-models]
---

# Model pick

A flow offers a choice of model, made on Review and named on the render; two style flows use it, gothic and pixel, each a hub column.

Reading map: [design](design.md) holds the answers' new keys and where each is read, [tasks](tasks.md) holds the phases that carry the model through the server, Review, the large view and the documents.

## Why

[style-models](../0213-style-models/proposal.md) built the choice in the manifest, the draft, the approval and the render,
and no page sets it: the draft's file is the only way to pick. The person wants to choose the model on Review and to see
which one made an image. This version is the app's side of that: the review input and the draft's save carry the model,
Review shows a `Model` select, and the large view names the model a render was made with.

## What Changes

- The review input's answer carries the flow's models, each an id and a label, and the model the draft holds; the draft's
  update takes `model` and refuses an id the flow does not offer; the budget counts the chosen model's words.
- The render's detail answer carries the model its record names and the flow's label for it; the browser's types are
  derived again and the recorded answers refreshed.
- Review's renders block gains a `Model` select, a label where the flow offers one model or the sheet is approved.
- The large view's side panel gains a line naming the model.
- Approval treats another model as a change, so a revision of an image under a second model is not refused as a repeat.
- The design spec's Review and large view, and the operator's pages, say so.

Per requirement:

- ADDED `Review offers the flow's models and saves the pick with the draft` (`ui`).
- ADDED `A render's large view names the model it was made with` (`ui`).
- MODIFIED `Approval refuses a revision that would reproduce its images` (`review`): the model is part of what makes a
  revision the same.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ui`: Review's model select and the answers behind it, and the large view's line.
- `review`: another model is a change to a revision.

## Impact

- `isekai/interface/ui/shapes.py`, `isekai/interface/ui/routes/reviewing.py`, `isekai/interface/ui/routes/images.py`,
  `isekai/pipeline/review/approval.py`, `ui/src/wire.ts`, `ui/src/types.ts`, `ui/src/api.ts`,
  `ui/src/composables/useSheet.ts`, `ui/src/components/RendersBlock.vue`, `ui/src/views/Review.vue`,
  `ui/src/views/RenderLarge.vue`, the new `ui/src/models.ts` and the review's stylesheet under `ui/src/css/`.
- `tests/test_ui_api.py`, `tests/test_review.py`, `tests/test_ui_shapes.py`, `tests/test_derive_wire.py`,
  `ui/src/composables/useSheet.test.ts`, `ui/src/composables/useReviewActions.test.ts`, the new
  `ui/src/components/RendersBlock.test.ts`, `ui/src/views/RenderLarge.test.ts`, and the record under `tests/record/`.
- `ui/design/spec.md`, `docs/data-flow.md` and `README.md`.
- No frozen file, no flow and no manifest moves, and the image is not touched.

## Not in this change

- The cartoon flow and New Pixel Core: each lacks a second source the manifest's rule accepts, or any; their brief waits on the person.
- The image's rebuild from `main`, its re-pin and its proof on a pod: the person's, after the third release. Until the re-pin, a render of a style flow fails on the pod, which does not hold the files.
- Landing style models at session time; a label map for the hub's columns; a CLI flag for the model.
- A flow mixing choices with a LoRA and choices without one; a palette cut for the pixel flow.
- A paydown beyond the one card.
- A `was` line on Review for a changed model, and the model in a comparison's side: each waits for the operator to ask.
