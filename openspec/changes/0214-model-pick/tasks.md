# Model pick — tasks

The phases: the server's answers and the draft's save, Review's select, the large view's line, and the documents.

## Progress

- [x] 1 — the review input and the draft's save carry the model; the render's detail carries it; the wire derived · moderate
- [x] 2 — Review's `Model` select, and the label where there is one choice or an approved version · moderate
- [x] 3 — the large view names the model · moderate
- [ ] 4 — the documents: the design spec, the operator's pages · moderate

## 1 — the review input and the draft's save carry the model; the render's detail carries it; the wire derived

- [x] 1.1 **HALT CHECK** The foundation holds the choices `style-models` built.
  Verify: `git grep -c choice_ids -- isekai/foundation/flow.py` exits `0`.
- [x] 1.2 **HALT CHECK** The review budget reads a model.
  Verify: `git grep -c model -- isekai/pipeline/review/budget.py` exits `0`.
- [x] 1.3 In `isekai/interface/ui/shapes.py` add `ModelChoice` and the keys of [D21](design.md#d21) to `InputDetail` and `RenderDetail`.
  Verify: `git grep -c model_label -- isekai/interface/ui/shapes.py` prints `isekai/interface/ui/shapes.py:1`.
- [x] 1.4 In `read_input` of `isekai/interface/ui/routes/reviewing.py` answer `models` and `model`, null where neither draft nor approval is read, and count `budget` over the model as [D23](design.md#d23) says.
  Add to `tests/test_ui_api.py` a helper `_gothic` that returns a client and the review path of a run of `summon-gothic-ill`, its sheet written as `made` writes `FLOW`'s, and `test_an_input_carries_the_flows_models` and `test_an_input_holding_an_unoffered_model_still_opens`, binding `ui:model-pick:an-input-carries-the-flows-models` and `ui:model-pick:an-input-holding-an-unoffered-model-still-opens`.
  Verify: `uv run pytest tests/test_ui_api.py -k "an_input_carries_the_flows_models or still_opens"` exits `0`.
- [x] 1.5 In `put_draft` of the same file read `model` ([D22](design.md#d22)), pass it and `one.flow.choice_ids` to `save_draft`, and count the receipt's `budget` over the draft's model ([D23](design.md#d23)).
  Add `test_an_update_saves_the_model`, `test_an_update_naming_an_unoffered_model_is_refused` and `test_the_budget_counts_the_chosen_models_words` over `_gothic`, binding `ui:model-pick:an-update-saves-the-model`, `ui:model-pick:an-unoffered-model-is-refused` and `ui:model-pick:the-budget-counts-the-chosen-models-words`.
  Verify: `uv run pytest tests/test_ui_api.py -k "update_saves_the_model or update_naming_an_unoffered_model or budget_counts_the_chosen"` exits `0`.
- [x] 1.6 Make the two `write` stand-ins of `save_draft` in `tests/test_ui_api.py` take the keywords `model` and `offered` and pass them on.
  Verify: `uv run pytest tests/test_ui_api.py -k "overlapping or no_lock"` exits `0`.
- [x] 1.7 Add `test_an_update_over_an_unoffered_model_counts_the_first`, binding `ui:model-pick:an-update-over-an-unoffered-model-counts-the-first`, and the row `model-number` to `_WRONG` and `_wrong` in `tests/test_ui_api.py`, a body whose `model` is `3`.
  Verify: `uv run pytest tests/test_ui_api.py -k "update_over_an_unoffered or model-number"` exits `0`.
- [x] 1.8 In `read_render` of `isekai/interface/ui/routes/images.py` answer `model` and `model_label` ([D25](design.md#d25)).
  Add `test_a_detail_names_the_model_and_its_label`, `test_a_detail_of_a_model_the_flow_lacks_has_no_label` and `test_a_render_with_no_model_names_none` to `tests/test_ui_api.py`, binding `ui:model-pick:a-detail-names-the-model-and-its-label`, `ui:model-pick:a-model-the-flow-no-longer-offers-has-no-label` and `ui:model-pick:a-render-with-no-model-names-none`.
  Verify: `uv run pytest tests/test_ui_api.py -k "detail_names_the_model or the_flow_lacks_has_no_label or no_model_names_none"` exits `0`.
- [x] 1.9 In `approve` and `_refuse_unchanged` of `isekai/pipeline/review/approval.py` compare the model of the draft with the approval's ([D24](design.md#d24)), and name the model in the refusal's remedy beside the field, the count and the seeds.
  Add `test_another_model_alone_is_a_change`, `test_a_model_the_flow_no_longer_offers_is_a_change` and `test_the_first_choice_named_is_the_model_unnamed` to `tests/test_review.py`, binding `review:revise:another-model-alone-is-a-change`, `review:revise:a-model-the-flow-no-longer-offers-is-a-change` and `review:revise:the-first-choice-named-is-the-model-unnamed`.
  Verify: `uv run pytest tests/test_review.py -k "another_model_alone or no_longer_offers_is_a_change or first_choice_named"` exits `0`.
- [x] 1.10 Derive `ui/src/wire.ts` with `uv run python -m tools.derive_wire`, export `ModelChoice` from `ui/src/types.ts`, and give the `InputDetail` literals of `ui/src/composables/useSheet.test.ts` and `ui/src/composables/useReviewActions.test.ts` the keys `models: []` and `model: null`.
  Verify: `uv run pytest tests/test_derive_wire.py` exits `0`.
- [x] 1.11 Regenerate the recorded pass under `tests/record/`, `tests/record/routes.json` among it, with `uv run python -m tests.record` ([D29](design.md#d29)).
  Verify: `uv run pytest tests/test_ui_shapes.py tests/test_record.py` exits `0`.

## 2 — Review's `Model` select, and the label where there is one choice or an approved version

- [x] 2.1 In `ui/src/api.ts` give `saveDraft` the argument `model` between `renders` and `saved`, sent as the key `model` only when it is not null.
  In `ui/src/composables/useSheet.ts` hold `model` and `models` and add `function setModel` ([D26](design.md#d26)), with `model` in the queued `Draft` beside `asking`.
  Verify: `git grep -c "function setModel" -- ui/src/composables/useSheet.ts` prints `ui/src/composables/useSheet.ts:1`.
- [x] 2.2 Add a case to `ui/src/composables/useSheet.test.ts` binding `ui:model-pick:a-pick-is-saved-with-the-draft`: a pick is in the body, and a draft never picked sends no key.
  Verify: `grep -c 'ui:model-pick:a-pick-is-saved-with-the-draft' ui/src/composables/useSheet.test.ts` prints `1`, and `uv run python -m tools.test_ui ui/src/composables/useSheet.test.ts` exits `0`.
- [x] 2.3 In `ui/src/components/RendersBlock.vue` take the props `models` and `model` and emit `pick`; draw the select or the text of [D27](design.md#d27) at the block's head, the select marked `data-model`.
  Write `ui/src/components/RendersBlock.test.ts` binding `ui:model-pick:the-select-lists-the-models-by-label` and `ui:model-pick:one-model-an-approval-or-an-unoffered-model-is-text`, each drawing the block to a string.
  Verify: `uv run python -m tools.test_ui ui/src/components/RendersBlock.test.ts` exits `0`.
- [x] 2.4 In `ui/src/views/Review.vue` pass `RendersBlock` the sheet's `models` and `model` and take its `pick` with `sheet.setModel`.
  Verify: `git grep -c setModel -- ui/src/views/Review.vue` prints `ui/src/views/Review.vue:1`.
- [x] 2.5 In `ui/src/css/review-side.css` add the one rule `.renders-block__model` for the model's row, a label beside the select in the block's own spacing.
  Verify: `git grep -c renders-block__model -- ui/src/css/review-side.css` prints `ui/src/css/review-side.css:1`.

## 3 — the large view names the model

- [x] 3.1 Add `ui/src/models.ts` with `modelLine` of [D28](design.md#d28); add a case to `ui/src/views/RenderLarge.test.ts` binding `ui:model-pick:the-side-panels-line-is-the-label-the-id-or-none`.
  Verify: `grep -c 'ui:model-pick:the-side-panels-line-is-the-label-the-id-or-none' ui/src/views/RenderLarge.test.ts` prints `1`, and `uv run python -m tools.test_ui ui/src/views/RenderLarge.test.ts` exits `0`.
- [x] 3.2 In `ui/src/views/RenderLarge.vue` draw `model <line>` under the heading with `modelLine(detail)`, in the head's own classes, marked `data-model`, where the line is not null.
  Verify: `git grep -c data-model -- ui/src/views/RenderLarge.vue` prints `ui/src/views/RenderLarge.vue:1`.

## 4 — the documents: the design spec, the operator's pages

- [ ] 4.1 In `ui/design/spec.md` say in J3's ④ bullet and its picture that ④ opens on a select of the flow's models, saved with the sheet and read-only once approved, and in J5 that the large view's sheet carries a model line and that approval accepts a revision under another model.
  Verify: `git grep -c "select of the flow's models" -- ui/design/spec.md` prints `ui/design/spec.md:1`, and `git grep -c "model line" -- ui/design/spec.md` prints `ui/design/spec.md:1`.
- [ ] 4.2 In `docs/data-flow.md` say, beside the paragraph on an approval's `renders`, that Review's select sets the draft's `model` and that the large view reads the render's `model` back; in `README.md` say Review sets the model as the draft's file does.
  Verify: `git grep -c -F "Review's select" -- docs/data-flow.md` prints `docs/data-flow.md:1`.
- [ ] 4.3 No frozen file, no flow and no manifest moved.
  Verify: `git diff --exit-code 2fe5cd1869c994550e9fa91a1961e929be319f32 -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py flows` exits `0`.
