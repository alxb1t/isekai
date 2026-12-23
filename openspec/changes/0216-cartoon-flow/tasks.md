# Cartoon flow — tasks

The phases: the Civitai manifest and its gate, the links, the landing and the estimate, the pixel flow's second choice, the cartoon flow, and the documents.

## Progress

- [x] 1 — the Civitai manifest and its gate: `config/civitai_models.json`, a flow's files held to either manifest · moderate
- [x] 2 — the links: the key read from the environment, the redirect taken and not followed, the refusals before anything is rented · hard
- [x] 3 — the landing: the script over the session's SSH, the digest check, the retries, the lines printed; `style_models_s` in the estimate · hard
- [x] 4 — the pixel flow's second choice: the roles, the bypass, the flow re-pinned · hard
- [x] 5 — the flow `summon-cartoon-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub · moderate
- [ ] 6 — the documents: the threat model, `.env.example`, D80, the amended decisions, the guide, the operator's pages · moderate

## 1 — the Civitai manifest and its gate: `config/civitai_models.json`, a flow's files held to either manifest

- [x] 1.1 **HALT CHECK** The choices of `style-models` stand in the foundation.
  Verify: `git grep -c choice_ids -- isekai/foundation/flow.py` exits `0`.
- [x] 1.2 **HALT CHECK** The pixel flow stands with its Nova choice.
  Verify: `test -f flows/summon-pixel-ill/flow.json` exits `0`.
- [x] 1.3 **HALT CHECK** No Civitai manifest exists yet.
  Verify: `test -f config/civitai_models.json` exits `1`.
- [x] 1.4 Write `config/civitai_models.json` of [D8](design.md#d8) and [D15](design.md#d15): its format's version and one entry for each file, in dest order.
  Verify: `uv run python -c "import json; print(len(json.load(open('config/civitai_models.json'))['entries']))"` prints `2`.
- [x] 1.5 Write `isekai/foundation/civitai.py` of [D14](design.md#d14) and [D15](design.md#d15): `CivitaiFile`, `load_civitai_models`, `civitai_dest` and `civitai_files_of`, the loader reading through `read_keyed`.
  Add its `CIVITAI_PATH` to `ANCHORS` in `tests/test_package_paths.py`, as `("config", "civitai_models.json")`.
  Verify: `test -f isekai/foundation/civitai.py` exits `0`, and `uv run pytest tests/test_package_paths.py` exits `0`.
- [x] 1.6 Add `tests/test_civitai.py` with `test_the_civitai_manifest_is_read` and `test_an_entry_that_cannot_be_read_is_refused`, a row per case, binding `model-provisioning:civitai:the-manifest-is-read` and `model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused`.
  Verify: `uv run pytest tests/test_civitai.py` exits `0`.
- [x] 1.7 Add to `tests/test_civitai.py` `test_the_files_a_choice_names_are_found_by_the_tail_of_a_destination`, carrying `spec_exempt("structural: a choice's file names, matched as the models manifest's are")`.
  Verify: `uv run pytest tests/test_civitai.py -k tail_of_a_destination` exits `0`.
- [x] 1.8 In `tests/test_flow.py` add the helper `_declared` of [D27](design.md#d27), which reads both manifests.
  Verify: `git grep -c -w _declared -- tests/test_flow.py` exits `0`.
- [x] 1.9 In `tests/test_flow.py` make `test_every_model_a_flow_declares_has_a_manifest_entry`, `test_every_model_a_flow_declares_carries_the_manifests_digest_for_it`, `test_every_model_a_flows_graph_needs_is_declared_by_that_flow` and `test_every_file_a_choice_names_is_declared_by_the_flow_and_the_manifest` read it; the last binds `model-provisioning:civitai:a-file-a-choice-names-is-held-to-a-manifest-and-its-flow` too.
  The delta drops two keys that `tests/test_flow.py` still binds, so retire their markers here: take `image-generation:models:a-lora-flow-needs-a-lora-in-each-choice` off `test_a_choice_that_cannot_resolve_is_refused_at_load` and `test_a_choice_naming_only_what_its_flow_declares_loads`, their cases kept for 4.3; and give `test_the_pixel_flow_offers_the_one_model_and_holds_its_checkpoint`, in place of `image-generation:pixel:it-offers-the-one-model-and-holds-its-checkpoint`, the marker `spec_exempt("structural: the pixel flow's one model and its checkpoint")`, its body unchanged, until 4.9 replaces it.
  Verify: `uv run pytest tests/test_flow.py -k "has_a_manifest_entry or carries_the_manifests_digest or graph_needs or file_a_choice_names or cannot_resolve_is_refused_at_load or naming_only_what_its_flow_declares or pixel_flow_offers"` exits `0`, and `uv run pytest tests/test_spec_bindings.py` exits `0`.
- [x] 1.10 Add to `tests/test_flow.py` `test_no_file_is_declared_in_both_manifests` and `test_a_flow_whose_civitai_digest_disagrees_fails_naming_the_flow`, the second over a scratch flow pinning a Civitai file under a wrong digest, binding `model-provisioning:civitai:no-file-is-declared-in-both-manifests` and `image-generation:manifest:flow-pins-its-models-by-digest`.
  Verify: `uv run pytest tests/test_flow.py -k "both_manifests or civitai_digest"` exits `0`.
- [x] 1.11 In `isekai/foundation/README.md` add `civitai.py` to the module table and a row of it to the *Imported by* table, then run `uv run python -m tools.derive_imported_by`.
  Verify: `uv run pytest tests/test_docs.py` exits `0`.

## 2 — the links: the key read from the environment, the redirect taken and not followed, the refusals before anything is rented

- [x] 2.1 **HALT CHECK** No module reads the key yet.
  Verify: `git grep -c CIVITAI_API_KEY -- isekai` exits `1` and prints nothing.
- [x] 2.2 Write `isekai/boundary/civitai.py` of [D14](design.md#d14) and [D16](design.md#d16): the key's name, the opener that follows no redirect, `ask_link` and `unkeyed`.
  Verify: `test -f isekai/boundary/civitai.py` exits `0`.
- [x] 2.3 Add to `tests/test_civitai.py`, over a stand-in opener, `test_a_link_is_asked_with_the_key_and_not_followed`, binding `model-provisioning:landing:a-link-is-asked-with-the-key-and-not-followed`, and `test_the_opener_follows_no_redirect`, carrying `spec_exempt("structural: the opener's redirect handler")`.
  Verify: `uv run pytest tests/test_civitai.py -k "asked_with_the_key or follows_no_redirect"` exits `0`.
- [x] 2.4 Add to `tests/test_civitai.py` `test_a_link_that_is_no_grant_is_refused`, a row per case of [D16](design.md#d16), and `test_a_refused_key_and_a_withdrawn_file_are_refused_naming_the_file`, a row per status, each holding the refusal free of the key, binding `model-provisioning:landing:a-link-that-is-no-grant-is-refused` and `model-provisioning:landing:a-refused-key-or-a-withdrawn-file-is-refused-naming-the-file`.
  Verify: `uv run pytest tests/test_civitai.py -k "no_grant or withdrawn_file"` exits `0`.
- [x] 2.5 In `isekai/boundary/gpu.py` add `civitai_key`, `without_civitai_key` and the field `Seams.ask_link`, defaulting to `ask_link` ([D19](design.md#d19), [D20](design.md#d20)).
  Verify: `git grep -c -w civitai_key -- isekai/boundary/gpu.py` exits `0`.
- [x] 2.6 In `in_pod` of `isekai/interface/render.py` hand `open_session` the environment `without_civitai_key` gives, and in `run_gpunit` of `isekai/boundary/gpu.py` hand the child the same.
  Add to `tests/test_render.py` `test_civitai_the_key_reaches_no_session_and_no_log`, over a `FakeOpen` that records the environment it is handed, binding `cli:render-civitai:the-key-reaches-no-session-and-no-log`.
  Verify: `uv run pytest tests/test_render.py -k key_reaches_no_session` exits `0`.
- [x] 2.7 In `isekai/pipeline/generate.py` add `queued_choice`, and in `isekai/interface/plan.py` add `civitai_of`, per [D21](design.md#d21).
  Add to `tests/test_render.py` `test_civitai_a_queue_names_the_files_its_choices_need`, over a scratch flows directory whose flow offers a choice naming `Sakimi_Cartoon_Ill.safetensors`, carrying `spec_exempt("structural: the files a queue's choices name")`.
  Verify: `uv run pytest tests/test_render.py -k queue_names_the_files` exits `0`.
- [x] 2.8 In `_session` of `isekai/interface/render.py`, between the free pass and `seams.busy`, call `civitai_links` of [D20](design.md#d20): it asks nothing for a queue naming no Civitai file, refuses naming the file and the key's name when the key is absent, and else asks `seams.ask_link` for each file in order.
  Verify: `git grep -c -w civitai_links -- isekai/interface/render.py` exits `0`.
- [x] 2.9 Add to `tests/test_render.py` `test_civitai_a_queue_naming_a_file_needs_the_key`, `test_civitai_a_refused_link_ends_the_session_before_renting` and `test_civitai_a_queue_naming_no_file_asks_nothing`, each over the scratch flows of 2.7, binding the keys `cli:render-civitai:a-queue-naming-a-civitai-file-needs-the-key`, `cli:render-civitai:a-refused-link-ends-the-session-before-renting` and `cli:render-civitai:a-queue-naming-no-civitai-file-asks-nothing`.
  Verify: `uv run pytest tests/test_render.py -k "needs_the_key or refused_link_ends or asks_nothing"` exits `0`.
- [x] 2.10 In `isekai/boundary/README.md` add `civitai.py` to the module table and a row of it to the *Imported by* table, name `civitai_key` and `without_civitai_key` in the `gpu.py` row, then run `uv run python -m tools.derive_imported_by`.
  Verify: `uv run pytest tests/test_docs.py tests/test_layers.py` exits `0`.

## 3 — the landing: the script over the session's SSH, the digest check, the retries, the lines printed; `style_models_s` in the estimate

- [x] 3.1 **HALT CHECK** The session lands no Civitai file yet.
  Verify: `git grep -c land_civitai -- isekai` exits `1` and prints nothing.
- [x] 3.2 In `isekai/boundary/civitai.py` add the script text, the pod's models root `/opt/ComfyUI/models` as a constant and `landing_input(root, rows)` of [D17](design.md#d17), which writes the root a test may set to a scratch directory.
  Verify: `git grep -c -w landing_input -- isekai/boundary/civitai.py` exits `0`.
- [x] 3.3 Add to `tests/test_civitai.py`, running the script from `landing_input` as `python -I -` in a child over a scratch root and `file://` links, `test_a_file_the_pod_holds_is_skipped`, `test_a_file_is_landed_beside_its_place_and_moved_in` and `test_a_digest_that_does_not_match_lands_nothing`, binding `model-provisioning:landing:a-file-the-pod-holds-is-skipped`, `model-provisioning:landing:a-file-is-landed-beside-its-place-and-moved-in` and `model-provisioning:landing:a-digest-that-does-not-match-lands-nothing`.
  Verify: `uv run pytest tests/test_civitai.py -k "pod_holds or landed_beside or does_not_match_lands"` exits `0`.
- [x] 3.4 In `isekai/boundary/gpu.py` move the send and the retry of `land_models` into one function and add `land_civitai` over it, per [D18](design.md#d18), holding the pod's command `/opt/ComfyUI/.venv/bin/python -u -`; `LAND_SCRIPT` and the video's lines stay, and the video's tests of its models stay green.
  Verify: `git grep -c -w land_civitai -- isekai/boundary/gpu.py` exits `0`.
- [x] 3.5 Add to `tests/test_civitai.py`, over a stand-in `run`, `test_a_failed_try_is_tried_again_and_three_end_the_session`, `test_the_pod_is_sent_links_and_never_the_key` and `test_the_pods_lines_are_printable_and_hide_the_link`, binding `model-provisioning:landing:a-failed-try-is-tried-again-and-three-end-the-session`, `model-provisioning:landing:the-pod-is-sent-links-and-never-the-key` and `model-provisioning:landing:the-pods-lines-are-printable-and-hide-the-link`.
  Verify: `uv run pytest tests/test_civitai.py -k "tried_again or sent_links or printable"` exits `0`.
- [x] 3.6 In `_session` and `_rendered` of `isekai/interface/render.py` keep `civitai_links`'s `Landing` and land it first in the body, before the first line renders, per [D20](design.md#d20); `_rendered` builds the payload with `landing_input` over the pod's models root.
  Give `FakeSession` of `tests/test_render.py` the field `ssh`.
  Verify: `git grep -c land_civitai -- isekai/interface/render.py` exits `0`.
- [x] 3.7 Add to `tests/test_render.py` `test_civitai_the_files_land_before_the_first_render` and `test_civitai_a_landing_that_fails_ends_the_session_with_nothing_rendered`, over a stand-in `ssh_run`, binding `cli:render-civitai:the-files-land-before-the-first-render`; add `test_civitai_the_landing_argv_and_input_hold_no_key`, which reads the argv and the input the stand-in saw.
  Verify: `uv run pytest tests/test_render.py -k "land_before_the_first or landing_that_fails or landing_argv"` exits `0`.
- [x] 3.8 In `config/render.json` add `"style_models_s": 120`; in `isekai/interface/plan.py` add the field `Timing.style_models_s`, the argument `landing_s` of `estimate` and `landing` of `estimated`, and the call sites of `quote` and `_session` in `isekai/interface/render.py` of [D22](design.md#d22).
  Verify: `grep -c '"style_models_s": 120' config/render.json` prints `1`.
- [x] 3.9 In `tests/test_render.py` give `TIMING` the field `style_models_s`, and add `test_civitai_the_landing_is_in_the_estimate_when_a_choice_names_a_file`, which also holds the quote and the session to one estimate, binding `cli:render-limit:the-landing-is-in-the-estimate-when-a-choice-names-a-civitai-file`.
  Verify: `uv run pytest tests/test_render.py -k landing_is_in_the_estimate` exits `0`.
- [x] 3.10 Give `Quote` in `isekai/interface/plan.py` the fields `landing_s` and `unkeyed`, make `blocked` return `unkeyed`'s text of [D22](design.md#d22), and make `_quote` of `isekai/interface/ui/routes/rendering.py` send `boot_s` as the boot plus `landing_s`.
  Verify: `git grep -c landing_s -- isekai/interface/ui/routes/rendering.py` exits `0`.
- [x] 3.11 Add to `tests/test_ui_api.py` `test_civitai_render_is_disabled_without_the_key` and `test_civitai_the_quotes_boot_holds_the_landing`, binding `ui:render-civitai:without-a-key-render-is-disabled` and `ui:render-civitai:the-quote-boot-holds-the-landing`.
  Verify: `uv run pytest tests/test_ui_api.py -k "disabled_without_the_key or quotes_boot_holds"` exits `0`.
- [x] 3.12 Run `uv run python -m tools.derive_imported_by` so the *Imported by* tables carry the new imports.
  Verify: `uv run pytest tests/test_docs.py tests/test_layers.py` exits `0`.

## 4 — the pixel flow's second choice: the roles, the bypass, the flow re-pinned

- [x] 4.1 **HALT CHECK** The pixel flow declares no `lora` role yet.
  Verify: `git grep -c '"lora"' -- flows/summon-pixel-ill/flow.json` exits `1` and prints nothing.
- [x] 4.2 **HALT CHECK** The living spec, or the open delta of `style-models` that adds it, still holds the rule that a flow with the `lora` role needs a LoRA in each choice.
  Verify: `git grep -c a-lora-flow-needs-a-lora-in-each-choice -- openspec/specs openspec/changes/0213-style-models` exits `0`.
- [x] 4.3 In `isekai/foundation/flow.py` take out the refusal at load of a flow with the role `lora` whose choice names no LoRA ([D23](design.md#d23)).
  Take that case, and the marker `image-generation:models:a-lora-flow-needs-a-lora-in-each-choice` if the test carries it, out of `test_a_choice_that_cannot_resolve_is_refused_at_load` in `tests/test_flow.py` and add `test_a_choice_without_a_lora_is_allowed_in_a_lora_flow`, binding `image-generation:models:a-choice-without-a-lora-is-allowed-in-a-lora-flow`.
  Verify: `uv run pytest tests/test_flow.py -k without_a_lora_is_allowed` exits `0`.
- [x] 4.4 In `build_graph` of `isekai/pipeline/generate.py` leave the loader out for a choice naming no LoRA in a flow with the role `lora`, as [D23](design.md#d23) says, in a helper `_without_loader`.
  Verify: `git grep -c -w _without_loader -- isekai/pipeline/generate.py` exits `0`.
- [x] 4.5 Add to `tests/test_generate.py`, over the scratch flow with the role `lora` that `test_a_choice_lora_is_patched_into_the_graph` writes, `test_a_choice_without_a_lora_leaves_the_loader_out`, binding `image-generation:render-model:a-choice-without-a-lora-leaves-the-loader-out`, and `test_a_loader_read_at_another_output_is_refused`, carrying `spec_exempt("structural: the loader has two outputs")`.
  Verify: `uv run pytest tests/test_generate.py -k "leaves_the_loader_out or read_at_another_output"` exits `0`.
- [x] 4.6 Make `_grid_target` and the patch of `grid_down` in `isekai/pipeline/generate.py` read the dials the choice sets over the flow's ([D24](design.md#d24)).
  Add to `tests/test_generate.py`, over `_grid_flow`, `test_a_choice_sets_the_grid`, carrying `spec_exempt("structural: a choice's dials reach the grid's reader")`.
  Verify: `uv run pytest tests/test_generate.py -k choice_sets_the_grid` exits `0`.
- [x] 4.7 In `flows/summon-pixel-ill/graph.json` add the node `38` of [D25](design.md#d25) and make node `8`'s `model` and node `23`'s `clip` read it.
  Verify: `uv run python -c "import json; print(json.load(open('flows/summon-pixel-ill/graph.json'))['38']['class_type'])"` prints `LoraLoader`.
- [x] 4.8 In `flows/summon-pixel-ill/flow.json` add the node role `lora` `38`, the base checkpoint and the LoRA to `models` in dest order, and the choice `core` of [D3](design.md#d3) and [D25](design.md#d25) after `nova`.
  Verify: `uv run python -c "from isekai.foundation.flow import load_flow; print(load_flow('summon-pixel-ill').choice('core').label)"` prints `New Pixel Core`.
- [x] 4.9 In `tests/test_flow.py` replace `test_the_pixel_flow_offers_the_one_model_and_holds_its_checkpoint`, its exemption of 1.9 with it, by `test_the_pixel_flow_offers_two_models_and_holds_their_files`, binding `image-generation:pixel:it-offers-two-models-and-holds-their-files`, and make `test_the_pixel_graph_differs_only_in_the_grid` set the loader and the inputs that read it aside.
  Verify: `uv run pytest tests/test_flow.py -k "pixel_flow_offers or pixel_graph_differs or pixel_manifest_differs or pixel_schema"` exits `0`.
- [x] 4.10 Add to `tests/test_generate.py`, over the tracked flow, `test_the_pixel_flows_first_model_builds_without_the_loader` and `test_the_pixel_flows_second_model_builds_a_finer_grid`, binding `image-generation:pixel:its-first-model-builds-without-the-loader` and `image-generation:pixel:its-second-model-builds-a-finer-grid`.
  Verify: `uv run pytest tests/test_generate.py -k "first_model_builds or second_model_builds"` exits `0`.
- [x] 4.11 Print the flow's digest with `uv run python -c "from isekai.foundation.flow import manifest_digest as m; print(m('summon-pixel-ill'))"`, set it as the pixel flow's in `PINNED` of `tests/test_flow.py`, and name it in the phase's changelog entry ([D28](design.md#d28)).
  Verify: `uv run pytest tests/test_flow.py -k "pixel or committed_digest or pinned_at_all or default_choices_files or file_a_choice_names or manifest_entry or carries_the_manifests_digest"` exits `0`.
- [x] 4.12 Regenerate the recorded pass under `tests/record/` with `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_record.py` exits `0`.
- [x] 4.13 The goldens name no pixel flow and stay as they were on `main`.
  Verify: `git log --no-merges --format=%h --grep='(0216-cartoon-flow)' -- tests/golden` prints nothing.

## 5 — the flow `summon-cartoon-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub

- [x] 5.1 **HALT CHECK** The pixel flow is offered in the hub, so the cartoon flow follows it.
  Verify: `git grep -c summon-pixel-ill -- config/ui.json` exits `0`.
- [x] 5.2 **HALT CHECK** No cartoon flow exists yet.
  Verify: `test -d flows/summon-cartoon-ill` exits `1`.
- [x] 5.3 Write `flows/summon-cartoon-ill/schema.json` as the schema of `summon-vivid-anime-wai` byte for byte, and `flows/summon-cartoon-ill/graph.json` as that flow's graph with the loader of [D26](design.md#d26).
  Verify: `test -f flows/summon-cartoon-ill/graph.json` exits `0`.
- [x] 5.4 Write `flows/summon-cartoon-ill/flow.json` of [D2](design.md#d2) and [D26](design.md#d26): the vivid manifest with the new identifier, `ip_weight` 0.9, the flow's own prompt `trailer` and `negative` set to the words of [D2](design.md#d2) (the choice carries no prompt, as [D26](design.md#d26) says), the node role `lora`, the LoRA in `models`, the one choice and an empty draft.
  Verify: `uv run python -c "from isekai.foundation.flow import load_flow; print(load_flow('summon-cartoon-ill').choice(None).id)"` prints `sakimichan`.
- [x] 5.5 Print the flow's digest with `uv run python -c "from isekai.foundation.flow import manifest_digest as m; print(m('summon-cartoon-ill'))"` and add it to `PINNED` in `tests/test_flow.py`; the phase's changelog entry names it ([D28](design.md#d28)).
  Verify: `uv run pytest tests/test_flow.py -k "pinned_at_all or default_choices_files or file_a_choice_names or manifest_entry or carries_the_manifests_digest or graph_needs"` exits `0`.
- [x] 5.6 Add to `tests/test_flow.py` `test_the_cartoon_schema_equals_the_vivid_flows`, `test_the_cartoon_graph_differs_only_in_the_loader`, `test_the_cartoon_manifest_differs_only_in_its_style` and `test_the_cartoon_flows_one_model_names_a_civitai_file`, binding their keys under `image-generation:cartoon:`.
  Verify: `uv run pytest tests/test_flow.py -k "cartoon_schema or cartoon_graph or cartoon_manifest or cartoon_flows_one_model"` exits `0`.
- [x] 5.7 Add to `tests/test_generate.py`, over the tracked flow, `test_the_cartoon_flow_builds_its_loader_from_its_choice`, binding `image-generation:cartoon:its-one-model-names-a-civitai-file`.
  Verify: `uv run pytest tests/test_generate.py -k cartoon_flow_builds` exits `0`.
- [x] 5.8 In `config/ui.json` add `summon-cartoon-ill` after `summon-pixel-ill`, then regenerate the recorded pass under `tests/record/` with `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_record.py` exits `0`.
- [x] 5.9 The goldens name no cartoon flow and stay as they were on `main`.
  Verify: `git log --no-merges --format=%h --grep='(0216-cartoon-flow)' -- tests/golden` prints nothing.

## 6 — the documents: the threat model, `.env.example`, D80, the amended decisions, the guide, the operator's pages

- [ ] 6.1 In `THREAT_MODEL.md` say what [D11](design.md#d11) says: the Civitai key and what it reads in the table of what is protected, Civitai among what is fetched, a bullet for this machine asking for links and the pod fetching from Civitai's storage by a grant for one file, and the free pass naming the ask.
  Verify: `git grep -c -F "Civitai key" -- THREAT_MODEL.md` exits `0`.
- [ ] 6.2 In `.env.example` declare `CIVITAI_API_KEY` empty under a comment saying where the key comes from and that it is read on this machine alone, the comment not repeating the variable's name.
  Verify: `git grep -c CIVITAI_API_KEY -- .env.example` prints `.env.example:1`.
- [ ] 6.3 In `docs/decisions.md` add D80, `A Civitai file lands at session time, by a link that grants one file`, under `## Infrastructure` after D36, with its why, what it accepts and the change as its author.
  Verify: `grep -c '^### D80 · A Civitai file lands at session time, by a link that grants one file' docs/decisions.md` prints `1`.
- [ ] 6.4 In `docs/decisions.md` amend [D27](../../../docs/decisions.md#d27--the-models-live-on-a-network-volume) and [D28](../../../docs/decisions.md#d28--the-image-carries-code-the-volume-carries-weights) with the sentence that a Civitai file lands at session time and the key never reaches the pod, and [D26](../../../docs/decisions.md#d26--renders-run-on-a-rented-gpu) with the landing in the estimate; each cites D80 by the link `(#d80` and adds this change to its `Made by`.
  Verify: `git grep -c -F "(#d80" -- docs/decisions.md` exits `0`.
- [ ] 6.5 In `docs/decisions.md` amend [D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render) with the session's order of [D20](design.md#d20), and D79 with the word `loaderless` for a choice that names no LoRA and so leaves the loader out, each adding this change to its `Made by`.
  Verify: `git grep -c -F loaderless -- docs/decisions.md` exits `0`.
- [ ] 6.6 In `docs/pins.md` add a row for `config/civitai_models.json` to the inventory and a line to the re-pinning recipes saying they are declared by hand from Civitai's record; in `docs/modules.md` say where the ask, the landing and the queue's files sit.
  Verify: `git grep -c -F "config/civitai_models.json" -- docs/pins.md` exits `0`.
- [ ] 6.7 In `AGENTS.md` add `summon-cartoon-ill` to the paragraph that lists the flows, as a cartoon look behind a LoRA from Civitai, and name the Civitai key beside the RunPod key in the guardrail on secrets.
  Verify: `git grep -c summon-cartoon-ill -- AGENTS.md` prints `AGENTS.md:1`.
- [ ] 6.8 In `README.md` add `config/civitai_models.json` and `flows/summon-cartoon-ill/` to the tree; in `docs/data-flow.md` say where the session asks for the links and lands the files, beside the paragraph on the session's steps.
  Verify: `git grep -c -F "flows/summon-cartoon-ill/" -- README.md` prints `README.md:1`.
- [ ] 6.9 The frozen files stay as they were.
  Verify: `git log --no-merges --format=%h --grep='(0216-cartoon-flow)' -- Dockerfile image config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py gpunit.toml` prints nothing.
