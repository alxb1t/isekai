# Pixel flow — tasks

The phases: the grid roles and their patch, the checkpoint in the models manifest, the flow, and the documents.

## Progress

- [x] 1 — the roles `grid_down` and `grid_up`, their dials, patched from the photograph's size · hard
- [x] 2 — Nova Pixels in the models manifest and its deriver, the image record re-derived, `boot_s` 600 · moderate
- [x] 3 — the flow `summon-pixel-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub · moderate
- [x] 4 — the documents: the guide, the operator's pages · moderate

## 1 — the roles `grid_down` and `grid_up`, their dials, patched from the photograph's size

- [x] 1.1 **HALT CHECK** The foundation holds the choices `style-models` built.
  Verify: `git grep -c choice_ids -- isekai/foundation/flow.py` exits `0`.
- [x] 1.2 **HALT CHECK** The render patches a choice's checkpoint.
  Verify: `git grep -c ckpt_name -- isekai/pipeline/generate.py` exits `0`.
- [x] 1.3 **HALT CHECK** No flow and no module names a grid role yet.
  Verify: `git grep -c grid_down -- flows isekai` exits `1` and prints nothing.
- [x] 1.4 In `isekai/foundation/flow.py` add `GRID_ROLES` and the `ROLE_DIALS` entries of [D20](design.md#d20), and refuse at load a flow declaring one grid role without the other, naming the flow and the missing role.
  Add to `tests/test_flow.py` `test_a_grid_role_costs_its_dials`, a row per dial, and `test_a_flow_declaring_one_grid_role_without_the_other_is_refused`, binding `image-generation:grid:a-grid-role-costs-its-dials` and `image-generation:grid:one-grid-role-without-the-other-is-refused`.
  Verify: `uv run pytest tests/test_flow.py -k "grid_role"` exits `0`.
- [x] 1.5 In `isekai/pipeline/generate.py` add `GRID_METHODS` and `_grid_target` beside `_hires_target`, and patch `grid_down` and `grid_up` in `build_graph` as [D21](design.md#d21) says, each only where the flow declares the role.
  Add `_grid_flow` of [D26](design.md#d26) to `tests/test_generate.py`.
  Verify: `git grep -c -w GRID_METHODS -- isekai/pipeline/generate.py` exits `0`.
- [x] 1.6 Add to `tests/test_generate.py`, over `_grid_flow`, `test_the_grid_is_patched_from_the_photographs_size`, `test_a_cell_that_does_not_divide_the_canvas_is_refused`, `test_a_grid_method_the_scaler_lacks_is_refused` and `test_a_flow_with_no_grid_nodes_builds_as_it_did`, which leaves the placeholder sizes of its `ImageScale` nodes as the graph holds them, binding `image-generation:grid:the-grid-is-patched-from-the-photographs-size`, `image-generation:grid:a-cell-that-does-not-divide-the-canvas-is-refused`, `image-generation:grid:a-method-the-scaler-lacks-is-refused` and `image-generation:grid:a-flow-with-no-grid-roles-builds-as-it-did`.
  Verify: `uv run pytest tests/test_generate.py -k "grid_is_patched or cell_that_does_not_divide or method_the_scaler_lacks or no_grid_nodes"` exits `0`.
- [x] 1.7 No flow moved: the tracked flows are the bytes they were on `main`.
  Verify: `git log --no-merges --format=%h --diff-filter=MD --grep='(0215-pixel-flow)' -- flows` prints nothing.

## 2 — Nova Pixels in the models manifest and its deriver, the image record re-derived, `boot_s` 600

- [x] 2.1 **HALT CHECK** The manifest holds no pixel checkpoint yet.
  Verify: `git grep -c novaPixelsXL_v30 -- config/models.json` exits `1` and prints nothing.
- [x] 2.2 In `config/models.json` add the entry of `checkpoints/novaPixelsXL_v30.safetensors` of [D8](design.md#d8) and [D24](design.md#d24), and in `SPECS` of `tools/derive_manifest.py` its `Spec`, each after the entries `style-models` added, with the dest, digest, size and sources the row gives.
  Verify: `grep -c 'checkpoints/novaPixelsXL_v30.safetensors' config/models.json` prints `1`.
- [x] 2.3 In `tests/test_manifest.py` rewrite `test_the_manifest_declares_exactly_one_base_checkpoint` as `test_the_manifest_declares_the_base_checkpoint_once` per [D28](design.md#d28): the base's entry, by its dest, is declared once; its `spec_exempt` reason becomes `structural: the one-path rule, not a provisioning scenario: the base is declared once`.
  Make `test_the_base_checkpoint_carries_the_digest_its_publisher_states` pick the base's entry by its dest, not by unpacking the only entry.
  Verify: `uv run pytest tests/test_manifest.py -k "base_checkpoint"` exits `0`.
- [x] 2.4 Add `test_the_pixel_checkpoint_has_two_sources_and_its_digest` to `tests/test_manifest.py`, which reads the entry by its dest and holds its digest, its size and each source's revision and file to the row, binding `model-provisioning:checkpoints:a-checkpoint-a-choice-names-has-two-sources`.
  Verify: `uv run pytest tests/test_manifest.py -k "pixel_checkpoint"` exits `0`.
- [x] 2.5 Re-derive `config/image.json` with `uv run python -m tools.image_record`; no other frozen file moves.
  Verify: `uv run pytest tests/test_infra.py` exits `0`.
- [x] 2.6 In `config/render.json` set `"boot_s": 600`, where it was 480 ([D17](design.md#d17)).
  Verify: `grep -c '"boot_s": 600' config/render.json` prints `1`.

## 3 — the flow `summon-pixel-ill`: graph, manifest, schema, its digest pinned and in the changelog, offered in the hub

- [x] 3.1 **HALT CHECK** The gothic flow is offered in the hub, so the pixel flow follows it.
  Verify: `git grep -c summon-gothic-ill -- config/ui.json` exits `0`.
- [x] 3.2 Write `flows/summon-pixel-ill/schema.json` as the schema of `summon-vivid-anime-wai` byte for byte, and `flows/summon-pixel-ill/graph.json` as that flow's graph with the changes of [D22](design.md#d22).
  Verify: `test -f flows/summon-pixel-ill/graph.json` exits `0`.
- [x] 3.3 Write `flows/summon-pixel-ill/flow.json` of [D23](design.md#d23) and [D16](design.md#d16): the prompt's words, the dials, the nodes, the models, the one choice `nova` and the empty draft rules.
  Verify: `uv run python -c "from isekai.foundation.flow import load_flow; print(load_flow('summon-pixel-ill').choice(None).id)"` prints `nova`.
- [x] 3.4 Print the flow's digest with `uv run python -c "from isekai.foundation.flow import manifest_digest as m; print(m('summon-pixel-ill'))"` and add it to `PINNED` in `tests/test_flow.py`; the phase's entry in the changelog names it ([D25](design.md#d25)).
  Add `test_the_pixel_schema_equals_the_vivid_flows`, `test_the_pixel_graph_differs_only_in_the_grid`, `test_the_pixel_manifest_differs_only_in_its_look` and `test_the_pixel_flow_offers_the_one_model_and_holds_its_checkpoint`, binding the keys under `image-generation:pixel:` for them.
  Verify: `uv run pytest tests/test_flow.py -k "pixel or committed_digest or pinned_at_all"` exits `0`.
- [x] 3.5 Add to `tests/test_manifest.py` `_unnamed_checkpoints`, which returns the dests of the manifest's checkpoint entries beyond the base that are not `checkpoints/` and the `checkpoint` of some tracked flow's choice, and `test_every_checkpoint_beyond_the_base_is_named_by_a_flows_choice`, which holds it empty over the manifest and holds it to return the dest of a stray entry added to a copy ([D28](design.md#d28)), binding `model-provisioning:checkpoints:a-checkpoint-no-flow-names-is-refused`.
  Verify: `uv run pytest tests/test_manifest.py -k "beyond_the_base"` exits `0`.
- [x] 3.6 Add `test_the_nova_flow_builds_its_grid_from_the_photographs_size` to `tests/test_generate.py`, over the tracked flow, binding `image-generation:pixel:it-builds-its-grid-from-the-photographs-size`.
  Verify: `uv run pytest tests/test_generate.py -k "nova_flow_builds"` exits `0`.
- [x] 3.7 In `config/ui.json` add `summon-pixel-ill` after `summon-gothic-ill` ([D25](design.md#d25)), then regenerate the recorded pass under `tests/record/` with `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_record.py` exits `0`.
- [x] 3.8 The goldens name no pixel flow and stay as they were on `main`.
  Verify: `git log --no-merges --format=%h --grep='(0215-pixel-flow)' -- tests/golden` prints nothing.

## 4 — the documents: the guide, the operator's pages

- [x] 4.1 In `AGENTS.md` add `summon-pixel-ill` to the paragraph that lists the flows, as a pixel look snapped to a grid on its own checkpoint.
  Verify: `git grep -c summon-pixel-ill -- AGENTS.md` prints `AGENTS.md:1`.
- [x] 4.2 In `README.md` add `flows/summon-pixel-ill/` to the tree, after the vivid flow's line and the gothic flow's.
  Verify: `git grep -c -F "flows/summon-pixel-ill/" -- README.md` prints `README.md:1`.
- [x] 4.3 In `docs/data-flow.md` add to the table of how identity is carried, beside the `Detail` row, a row for the grid snap: `grid_down` and `grid_up`, and the dials `grid_cell` and `grid_method`.
  Verify: `git grep -c grid_cell -- docs/data-flow.md` prints `docs/data-flow.md:1`.
- [x] 4.4 The frozen files stay as they were.
  Verify: `git log --no-merges --format=%h --grep='(0215-pixel-flow)' -- Dockerfile image isekai/boundary/pod_start.py isekai/boundary/provision.py gpunit.toml` prints nothing.
