# Style models — tasks

The phases: the manifest's choices, the draft and approval, the render, the models manifest, the gothic flow, the card and the documents.

## Progress

- [x] 1 — manifest 6: `model_choices` and `draft`, their refusals, the six flows re-pinned with one choice each · hard
- [x] 2 — the draft and the approval carry `model`; a draft starts by the flow's `draft` rules · hard
- [x] 3 — the render applies the choice, and its record names it · hard
- [ ] 4 — the two gothic LoRAs in the models manifest and its deriver, `LoraLoader` classified, the image record re-derived · moderate
- [ ] 5 — the flow `summon-gothic-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub · moderate
- [ ] 6 — the card 0000·U1 · moderate
- [ ] 7 — the documents: D79, the amended decisions, the guide, the pins page, the operator's pages · moderate

## 1 — manifest 6: `model_choices` and `draft`, their refusals, the six flows re-pinned with one choice each

- [x] 1.1 **HALT CHECK** The flow and record tests stand green before any edit.
  Verify: `uv run pytest tests/test_flow.py tests/test_record.py` exits `0`.
- [x] 1.2 In `isekai/foundation/flow.py` raise `MANIFEST_VERSION` to 6, add `model_choices` and `draft` to `REQUIRED` after `models`, and add the types and `Flow` members of [D20](design.md#d20), read by `load_flow`.
  Set each shipped flow's `flow.json` under `flows/` to version 6 with the one choice and the empty rules of [D3](design.md#d3) and [D4](design.md#d4).
  Verify: `uv run pytest tests/test_flow.py -k parses` exits `0`.
- [x] 1.3 In `load_flow` refuse at load each case of [D3](design.md#d3), [D21](design.md#d21) and [D22](design.md#d22), naming the flow and the choice; add `test_a_choice_that_cannot_resolve_is_refused_at_load`, a row per case, and `test_a_draft_rule_naming_no_field_is_refused` to `tests/test_flow.py`.
  Verify: `uv run pytest tests/test_flow.py -k "refused_at_load or rule_naming_no_field"` exits `0`.
- [x] 1.4 Add to `tests/test_flow.py`, over the tracked flows, `test_a_flow_offers_its_choices_and_the_first_is_the_default`, `test_an_unoffered_choice_is_refused_naming_the_ids`, `test_the_graph_holds_the_default_choices_files` and `test_every_file_a_choice_names_is_declared_by_the_flow_and_the_manifest`.
  Verify: `uv run pytest tests/test_flow.py -k "offers_its_choices or unoffered_choice or default_choices_files or file_a_choice_names"` exits `0`.
- [x] 1.5 Make `test_every_key_this_build_reads_is_required` in `tests/test_flow.py` read version 6 and both keys, and the manifest `_fewer_roles_flow` writes in `tests/test_generate.py` declare `model_choices` and `draft`.
  Verify: `uv run pytest tests/test_generate.py` exits `0`.
- [x] 1.6 Re-pin each shipped flow: print its digest with `uv run python -c "from isekai.foundation.flow import manifest_digest as m; print(m('summon-anime-wai'))"`, the name changed per flow, set it in `PINNED` of `tests/test_flow.py`, and set `summon-anime-wai`'s in `tests/golden/prompt.json`, `tests/golden/render.json`, `tests/golden/sheet.json` and `tests/golden/sheet-empty.json`.
  Verify: `uv run pytest tests/test_flow.py tests/test_artifact_bytes.py -k "committed_digest or pinned_at_all or written_byte_for_byte"` exits `0`.
- [x] 1.7 Regenerate the recorded pass with `uv run python -m tests.record`, per [D26](design.md#d26).
  Verify: `uv run pytest tests/test_record.py` exits `0`.
- [x] 1.8 The recorded graphs are the ones the shipped flows built before.
  Verify: `git diff --exit-code -- tests/record/graphs.json` exits `0`.

## 2 — the draft and the approval carry `model`; a draft starts by the flow's `draft` rules

- [x] 2.1 In `isekai/foundation/artifacts.py` give `ReviewDraft` and `ReviewApproved` the optional key `model: NotRequired[str]`; no version moves ([D5](design.md#d5)).
  Verify: `grep -c 'model: NotRequired' isekai/foundation/artifacts.py` prints `3` — these two and 3.3's `Render`.
- [x] 2.2 In `isekai/foundation/flow.py` give `assemble` its `model` argument and add `apply_rules` and `NO_RULES` ([D20](design.md#d20), [D22](design.md#d22)); add `test_a_choices_words_replace_the_flows` and `test_draft_rules_run_replace_then_add_then_drop` to `tests/test_flow.py`.
  Verify: `uv run pytest tests/test_flow.py -k "choices_words or draft_rules"` exits `0`.
- [x] 2.3 In `isekai/pipeline/review/records.py` give `_write_draft` a `model` and `save_draft` a `model` and the `offered` ids ([D23](design.md#d23)); add `test_an_update_names_the_model` and `test_an_update_naming_an_unoffered_model_is_refused` to `tests/test_review.py`.
  Verify: `uv run pytest tests/test_review.py -k "update_names_the_model or unoffered_model"` exits `0`.
- [x] 2.4 In `isekai/pipeline/review/drafts.py` make `review()` carry the approval's `model` and take `rules` for a sheet-first draft, `revise()` carry `model`, and `draft_from()` take `rules` and carry none; pass `flow.draft` from `_review_step` in `isekai/interface/verbs/runner.py`, `read_input` in `isekai/interface/ui/routes/reviewing.py` and `draft_across` in `isekai/interface/drafting.py`; add `test_a_draft_from_a_sheet_starts_by_the_rules`, `test_a_draft_from_another_flow_starts_by_the_rules`, `test_a_draft_from_its_own_approval_is_not_changed`, `test_a_reopened_draft_and_a_revision_carry_the_model` and `test_a_draft_from_another_flows_approval_carries_no_model` to `tests/test_review.py`.
  Verify: `uv run pytest tests/test_review.py tests/test_pipeline_cli.py -k "starts_by_the_rules or own_approval_is_not_changed or carry_the_model or another_flows_approval"` exits `0`.
- [x] 2.5 In `isekai/pipeline/review/approval.py` and `isekai/pipeline/review/budget.py` make `approve` copy `model`, refuse an id its `definition` lacks and count the window over the chosen words, and `_copy_approval` leave `model` out; add `test_an_approval_carries_the_drafts_model` and `test_a_draft_without_a_model_approves_as_before` to `tests/test_review.py`.
  Verify: `uv run pytest tests/test_review.py -k "carries_the_drafts_model or approves_as_before"` exits `0`.
- [x] 2.6 Add to `tests/test_review.py` `test_an_approval_copied_across_flows_carries_no_model` and `test_a_rule_tag_outside_the_vocabulary_is_refused_at_approval`.
  Verify: `uv run pytest tests/test_review.py -k "copied_across_flows or rule_tag_outside"` exits `0`.

## 3 — the render applies the choice, and its record names it

- [x] 3.1 In `isekai/pipeline/generate.py` make `prompt_artifact` read the approval's `model` and assemble over `Flow.choice(model)`; add `test_a_choice_sets_the_prompts_words` to `tests/test_generate.py`.
  Verify: `uv run pytest tests/test_generate.py -k choice_sets_the_prompts_words` exits `0`.
- [x] 3.2 Give `build_graph` a `model` argument per [D7](design.md#d7): the choice's checkpoint as `ckpt_name`, its LoRA as `lora_name`, `strength_model` and `strength_clip`, its dials over the flow's, `_hires_target` reading the same; add `test_a_choice_lora_is_patched_into_the_graph`, `test_a_choice_checkpoint_is_patched_into_the_graph` and `test_a_choice_dials_override_the_flows` to `tests/test_generate.py`.
  Verify: `uv run pytest tests/test_generate.py -k "choice_lora or choice_checkpoint or choice_dials"` exits `0`.
- [x] 3.3 In `render()` resolve the approval's `model` before `runtime()` is called, pass it to `build_graph` and write `model` in the sidecar, and give `Render` in `isekai/foundation/artifacts.py` the key `model: NotRequired[str]` ([D24](design.md#d24)); add `test_an_approval_naming_no_choice_renders_the_first`, `test_an_approval_naming_a_missing_choice_is_refused_before_any_submit` and `test_a_render_records_the_choice_it_applied`.
  Verify: `uv run pytest tests/test_generate.py -k choice` exits `0`.
- [x] 3.4 Give `tests/golden/render.json` the key `model` with `wai-v17`, and regenerate the recorded pass with `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_artifact_bytes.py tests/test_record.py` exits `0`.
- [x] 3.5 The recorded graphs are still the ones the shipped flows built before.
  Verify: `git diff --exit-code -- tests/record/graphs.json` exits `0`.

## 4 — the two gothic LoRAs in the models manifest and its deriver, `LoraLoader` classified, the image record re-derived

- [ ] 4.1 **HALT CHECK** The fetcher classifies no `LoraLoader` yet.
  Verify: `git grep -c LoraLoader -- isekai/boundary/provision.py` exits `1` and prints nothing.
- [ ] 4.2 In `isekai/boundary/provision.py` add `"LoraLoader": ()` to `SELF_FETCHING_MODELS`, after `LoadImageMask` ([D9](design.md#d9)).
  Verify: `git grep -c '"LoraLoader": ()' -- isekai/boundary/provision.py` prints `isekai/boundary/provision.py:1`.
- [ ] 4.3 In `config/models.json` and in `SPECS` of `tools/derive_manifest.py` add the entry and the `Spec` of each LoRA of [D8](design.md#d8), after the upscaler's, with the dest, digest, size and sources the row gives.
  Verify: `grep -c 'loras/' config/models.json` prints `2`.
- [ ] 4.4 Add `test_the_loader_is_classified` to `tests/test_provision.py` and `test_a_lora_a_flow_names_has_its_sources` to `tests/test_manifest.py`, which reads the entries of the `loras/` dests of [D8](design.md#d8) by name.
  Verify: `uv run pytest tests/test_provision.py tests/test_manifest.py -k "loader_is_classified or lora_a_flow_names"` exits `0`.
- [ ] 4.5 Re-derive `config/image.json` with `uv run python -m tools.image_record`; no other frozen file moves.
  Verify: `uv run pytest tests/test_infra.py` exits `0`.

## 5 — the flow `summon-gothic-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub

- [ ] 5.1 Write `flows/summon-gothic-ill/schema.json` as the schema of `summon-semireal-anime-wai` byte for byte, and `flows/summon-gothic-ill/graph.json` as that flow's graph with the loader of [D10](design.md#d10).
  Verify: `test -f flows/summon-gothic-ill/graph.json` exits `0`.
- [ ] 5.2 Write `flows/summon-gothic-ill/flow.json` of [D10](design.md#d10) and [D11](design.md#d11): the semireal manifest with the new identifier, `ip_weight` 0.9, the first choice's trailer and negative, the node role `lora`, both LoRAs in `models`, both choices and the draft rules.
  Verify: `uv run python -c "from isekai.foundation.flow import load_flow; print(load_flow('summon-gothic-ill').choice(None).id)"` prints `moriimee`.
- [ ] 5.3 Add the flow's digest to `PINNED` in `tests/test_flow.py`; add `test_the_gothic_schema_equals_the_semireal_flows`, `test_the_gothic_graph_differs_only_in_the_loader` and `test_the_gothic_manifest_differs_only_in_its_style`.
  Verify: `uv run pytest tests/test_flow.py -k "gothic or committed_digest or pinned_at_all or default_choices_files or file_a_choice_names"` exits `0`.
- [ ] 5.4 In `config/ui.json` add `summon-gothic-ill` after `summon-vivid-anime-wai` ([D13](design.md#d13)), then regenerate the recorded pass with `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_record.py` exits `0`.

## 6 — the card 0000·U1

- [ ] 6.1 In `AGENTS.md` make the bullet that names `.minions/` name `.factory/local/` ([D25](design.md#d25)).
  Verify: `git grep -c -F .minions -- AGENTS.md` exits `1` and prints nothing.
- [ ] 6.2 In `scripts/metrics/backlog.py` make `backlog_path` the card folder of [D25](design.md#d25) in the primary checkout and `main` sum `cards` over every card file in it; follow it in `test_the_backlog_is_in_the_primary_checkouts_minions` and `test_a_missing_backlog_is_refused` of `tests/test_metric_scripts.py`, and add `test_the_backlog_counts_every_card_file`.
  Verify: `uv run pytest tests/test_metric_scripts.py -k backlog` exits `0`.
- [ ] 6.3 In `scripts/metrics/conformance.py` make `minions_files_tracked` count the tracked files under `.factory/local`, and follow it in `test_a_tracked_minions_file_is_counted` of `tests/test_metric_scripts.py`.
  Verify: `uv run pytest tests/test_metric_scripts.py -k tracked` exits `0`.
- [ ] 6.4 In each record of `metrics/changes/` that says why a value was unreadable by a folder's name, `0107-the-slowest-card.json`, `0108-removing-a-photo.json`, `0109-the-paydown.json`, `0206-video-request.json`, `0207-video-session.json`, `0208-video-queue.json`, `0209-video-view.json`, `0210-video-session-screens.json`, `0211-video-oneway.json` and `0212-video-length.json`, make the `why` name no folder ([D25](design.md#d25)).
  Verify: `git grep -c -F .minions -- metrics` exits `1` and prints nothing.
- [ ] 6.5 In `.gitignore` take out the `.minions/` line and the comment above it.
  Verify: `git grep -c -F .minions -- .gitignore` exits `1` and prints nothing.

## 7 — the documents: D79, the amended decisions, the guide, the pins page, the operator's pages

- [ ] 7.1 In `docs/decisions.md` add D79, `A flow offers models and the approval picks one`, under `## Flows` after D46, and amend [D8](../../../docs/decisions.md#d8--the-base), [D12](../../../docs/decisions.md#d12--the-flow-owns-the-prompts-fixed-words), [D14](../../../docs/decisions.md#d14--a-flow-is-one-flat-directory), [D15](../../../docs/decisions.md#d15--a-flow-is-named-for-what-it-is) and [D29](../../../docs/decisions.md#d29--what-summon-preserves) as [D12](design.md#d12) says, each where it lives.
  Verify: `grep -c '^### D79 · A flow offers models and the approval picks one' docs/decisions.md` prints `1`.
- [ ] 7.2 In `docs/pins.md` make the bullet `A flow.` say `a model added to a flow` is a re-pin of that flow, named in the changelog, and another look is a new flow.
  Verify: `git grep -c "model added" -- docs/pins.md` prints `docs/pins.md:1`.
- [ ] 7.3 In `AGENTS.md` add `summon-gothic-ill` to the paragraph that lists the flows, as a gothic look behind a LoRA.
  Verify: `git grep -c summon-gothic-ill -- AGENTS.md` prints `AGENTS.md:1`.
- [ ] 7.4 In `docs/data-flow.md` say where a draft's rules, its `model` and the render's `model` are read, beside the paragraph on `renders`; in `README.md` add `flows/summon-gothic-ill/` to the tree and say the draft's file sets the model.
  Verify: `git grep -c -F summon-gothic-ill -- README.md` prints `README.md:1`.
- [ ] 7.5 The frozen files stay as they were.
  Verify: `git diff --exit-code main -- Dockerfile image isekai/boundary/pod_start.py gpunit.toml` exits `0`.
