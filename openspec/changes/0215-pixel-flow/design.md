# Pixel flow — design

The grid roles, a checkpoint in the models manifest, and the flow `summon-pixel-ill` that uses them. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

This version builds on [model-pick](../0214-model-pick/design.md), which builds on
[style-models](../0213-style-models/design.md). Those made the choice of model a fact of the manifest, the draft, the
approval and the render: a flow's `model_choices` may name a checkpoint, and the node role `checkpoint` takes it. This
version writes no code for the choice; it adds a flow that names a checkpoint, and the roles that flow's graph needs.

The vivid flow's graph ends in a hires pass: a 4x upscale by a model, a resize to 1.5x, an encode, a second sampler and a
decode. The pixel flow drops all of it. A snap takes its place, on the first decode.

```
vivid   11 decode ─▶ 31 upscale 4x ─▶ 32 resize ─▶ 33 encode ─▶ 34 sampler ─▶ 35 decode ─▶ 12 save
pixel   11 decode ─▶ 36 grid_down (canvas ÷ cell, method) ─▶ 37 grid_up (canvas, nearest-exact) ─▶ 12 save
```

The ship line's workers reach package hosts only. The build cannot run the deriver that reads a mirror, dispatch the
image's build or rent a pod, so the checkpoint's entry is written by hand from [D8](#d8), `config/image.json` is
re-derived from the tree, and the image's rebuild is the person's after the release.

The chain's earlier versions stand on `main` when this one builds, so the names below are theirs. The first tasks of
phase 1 halt where one is missing.

## Goals / Non-Goals

- A flow may declare a grid snap, and a render patches it from the photograph's size or refuses before a pod is paid for.
- The pixel flow is offered in the hub, on its own checkpoint, held equal to the vivid flow but for its look.
- Not here: a second model for the pixel flow, a palette cut, any change to Review or the large view, a decision in
  force, the image's rebuild and a pod proof.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Three versions, in a chain: `style-models` (the choice of model, and the gothic flow that needs it), `model-pick` (the app's side), `pixel-flow`. The cartoon flow and the pixel flow's second model wait in a brief of their own | Mine, recommended: the person's word was "decide how many versions"; one diff holding all of it is past review size. A chain and not side by side, because each regenerates the recorded fixtures under `tests/record/`, and a conflict there would stop an unattended run | — |
| [D2](#d2) | The style flows go before a paydown, though the pool holds 13 cards, past the line of ten; `style-models` pays 0000·U1, which it triggers by opening the guide | The person's: they ordered these versions now | — |
| [D3](#d3) | The manifest moves to version 6 with two new required keys. `model_choices` is a list, never empty, its first the default; a choice is `id` (identifier-safe, unique in the flow), `label`, and optionally `checkpoint` (a file name), `lora` (`name`, `strength`), `prompt` (any of prefix, trailer, negative, each replacing the flow's) and `dials` (overrides of dials the flow declares). `draft` holds `replace`, `add` and `drop`, each a map from a schema field to tags, empty for a flow with none. A choice naming a checkpoint needs the node role `checkpoint`; one naming a LoRA needs the role `lora`; each refusal is at load | Mine, recommended: the person wants one column a style and the model chosen per approval, with more models added to compare. A key every flow carries keeps the rule that no key is optional, and lets every render name its model | — |
| [D4](#d4) | The six shipped flows each declare one choice, `wai-v17` labelled `WAI-illustrious v17`, and an empty `draft`; each is re-pinned and named in the changelog, and each one's built graph stays byte-identical, held by the recorded graphs | Mine, recommended: one format for every flow; the re-pin is the manifest's alone | — |
| [D5](#d5) | The draft and the approval carry the choice as an optional key `model`, a choice's id; absent means the flow's first choice, so an older approval stays byte-identical. The draft's save takes it and refuses an id the flow does not offer; a draft copied from an approval carries it. No CLI flag: the draft's file or the app sets it, as with the count and seeds | Mine, recommended: it follows `renders`, the one per-approval choice there is, and D4 and D42 as they stand | — |
| [D6](#d6) | A draft first written from a sheet, or copied from another flow's approval, starts by the flow's `draft` rules: `replace` sets a field's tags, `add` appends tags not yet there, `drop` removes tags. A draft copied from the flow's own approval is not changed again. A rule's tags are held to the vocabulary by the approval's own check, as any field's tags are | Mine, recommended: the person said the wardrobe may be goth too. Rules applied to the draft are seen and can be changed on Review, and the approval records what was rendered; the prompt's assembly stays as it is | — |
| [D7](#d7) | The render applies the approval's choice: the checkpoint's name on the `checkpoint` role, the LoRA's name and its strength for model and clip on the `lora` role, the choice's words over the flow's, the choice's dials over the flow's. The render's record gains an optional key `model`, the choice's id; its version does not move | Mine, recommended: the record's digests already bind the graph; the id is what a person reads. D32 covers a record-only key | — |
| [D8](#d8) | The style models go in `config/models.json`, as the pod fetches it at boot, each with two pinned Hugging Face sources. The build writes each entry from this row, since it cannot run the deriver: its `Spec` goes in the deriver too, and the weekly drift run is the check that both agree. `loras/MoriiMee_Gothic_Realistic.safetensors`, sha256 `cd08b65d418757166dda7d840efd55cfe124929ca7f63b9760e9c8c82eefbe3d`, 228460220 bytes, from `LyliaEngine/MoriiMee_Gothic_Realistic` at `4bd02435332c3f959008a1e47505618ef6a8b74d` file `MoriiMee_Gothic_Realistic.safetensors`, then `mustafac5/moriimee-gothic-niji-or-lora-style` at `cada9cc4cb8ad9878174a04f289b595f04e7782f` file `moriimee-gothic-niji-or-lora-style.safetensors`. `loras/Sinozick_Style.safetensors`, sha256 `cb24921af84f2cd5724fd8abd9b813a742c1807a4cb0e1a52c750570bdbacaad`, 114442964 bytes, from `LyliaEngine/Sinozick_Style` at `1fb5f66b6223200b2edd1761861e4c75914e06e9` file `Sinozick_Style.safetensors`, then `Sytcs/sinozick` at `61eb90253b92323956de4c826762fb6589143837` file `Sinozick_style-.safetensors`. `checkpoints/novaPixelsXL_v30.safetensors`, sha256 `7ad23f0e280df8acd756c4252858e4ff8eee5e64e0112cb7119c0666355fa144`, 6938481596 bytes, from `publikey/nova-pixels-xl` at `5fd8ac235cb97b49cf1a9267d53070d5d54d6dfd` file `novaPixelsXL_v30.safetensors`, then `aaron-chm/OtherModelArchive` at `525ee82f917b8197f68f081fef7a33daed24fd9c` file `Crody/novaPixelsXL_v30.safetensors`. The two LoRAs enter with `style-models`, the checkpoint with `pixel-flow` | Mine, recommended: it changes no line of the threat model and adds no code to a session. Each digest equals the one Civitai publishes for the file (versions 2498503, 1495543, 2481540), read on 2026-12-22 from each mirror's `x-linked-etag`. Landing the models at session time, as the video's are, would spare a rebuild per model, but it changes the threat model's render pod boundary, which is the person's to decide | — |
| [D9](#d9) | `"LoraLoader": ()` joins the fetcher's classification, and `config/image.json`'s `files` is re-derived in the same phase. No other frozen file moves beside `config/models.json`. The image is not rebuilt inside a version | Mine, recommended: the gate asks its question of every node class in that one mapping, and `LoraLoader` names its file in its own inputs. The pinned image's ComfyUI already has the node. The rebuild, the re-pin and the pod proof are the person's after the release, as 0205's were | — |
| [D10](#d10) | The gothic flow is `summon-gothic-ill`. Its graph is `summon-semireal-anime-wai`'s with a `LoraLoader` after the checkpoint: every input that read the checkpoint's model or clip reads the loader, the VAE stays the checkpoint's, the hires pass stays. Its schema is that flow's. Its dials are that flow's with `ip_weight` 0.9. Its prefix is that flow's. `draft`: `replace` clothes with `goth fashion, black dress, long sleeves, lace trim, black choker`; `add` to marks `makeup, lipstick`; `drop` from background `white background, sunset, backlighting, day, sunlight` | Mine, recommended: these are the settings of the prototype renders the person kept; every tag is in the vocabulary | — |
| [D11](#d11) | The gothic flow's choices, the first the default. `moriimee`, labelled `MoriiMee Gothic Niji`: the LoRA `MoriiMee_Gothic_Realistic.safetensors` at 0.6, trailer `eyeliner, gothic, dark, dim lighting, dark background, detailed eyes`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, blunt bangs, red eyes, latex, shiny clothes, hood`. `sinozick`, labelled `Sinozick`: the LoRA `Sinozick_Style.safetensors` at 0.6, trailer `Sinozick_illu, gradient, spot color, gothic, dark, dim lighting, detailed eyes`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, blunt bangs, red eyes, bags under eyes, evil smile, half-closed eyes`. The flow's own trailer and negative are the first choice's | Mine, recommended: the person kept both and named MoriiMee first; the words are the prototype's, each LoRA's trigger leading its trailer | — |
| [D12](#d12) | A style flow is named `<verb>-<style>-ill`: the base in its name is the Illustrious family, since a choice may name its own checkpoint. Decisions touched: D8 (the checkpoint and its digest belong to the choice; a flow may offer another Illustrious checkpoint), D14 and the pins page (a model added to a flow is a re-pin of that flow, named in the changelog; another look is still a new flow), D15 (the family as the base), D12 (a choice may replace the flow's fixed words), D29 (the gothic flow dresses the person, by its draft's rules). New: D79, a flow offers models and the approval picks one | Mine, recommended: each amendment is the smallest that lets the person's choice stand beside the rule it meets | — |
| [D13](#d13) | `config/ui.json` offers `summon-gothic-ill` after `summon-vivid-anime-wai`, then `summon-pixel-ill` after it, each in its own version. A column's heading stays the flow's id | Mine, recommended: every column is headed by its id today; a label map is a change of its own | — |
| [D14](#d14) | `model-pick`: Review's renders block gains a `Model` select listing the flow's choices by label, saved with the draft; a flow with one choice shows the label as text, and an approved version shows its model read-only. The review input's answer carries the flow's choices, id and label, and the draft's model; the draft's save takes `model`. The large view's side panel gains a line naming the model: the label, the id when the flow no longer offers it, no line when the record has none. The render's detail answer carries it. The browser's types are derived again, the recorded answers refreshed, the design spec's Review and large view say so | Mine, recommended: the person asked to choose the model on Review and to see it on the image's view. A render made before this has no record of a model, and a guess would be a claim | — |
| [D15](#d15) | The pixel flow is `summon-pixel-ill`. Its graph is `summon-vivid-anime-wai`'s without the hires pass: after the first decode come two `ImageScale` nodes, the first down to the canvas divided by the cell with the method the dials name, the second back up to the canvas with `nearest-exact`, crop disabled on both, and the save reads the second. New roles `grid_down` and `grid_up` cost the dials `grid_cell` and `grid_method`, and are patched from the photograph's size as the scale role is. Its schema is that flow's, its dials that flow's without the hires dials, with `ip_weight` 0.9, `grid_cell` 8 and `grid_method` `area`. Its `draft` is empty. The roles and dials move no manifest version | Mine, recommended: the prototype's hires pass smeared the grid, and a snap after the decode made the pixels square. `ImageScale` is already classified, so no dependency and no new node class | — |
| [D16](#d16) | The pixel flow's one choice is `nova`, labelled `Nova Pixels XL v3`, its checkpoint `novaPixelsXL_v30.safetensors`. The flow's prefix is `masterpiece, best quality, amazing quality, 4k, very aesthetic, ultra-detailed, (pixel art, dithering, pixelated, sprite art, 8-bit:1.2)`, its trailer is empty, its negative is `anime, illustration, cartoon, painting, sketch, (worst quality, bad quality:1.2), lowres, bad anatomy, bad hands, jpeg artifacts, signature, watermark, realistic, photorealistic, 3d, monochrome, greyscale`. Its `models` hold the checkpoint and not WAI or the upscaler | Mine, recommended: it kept the person best of the two pixel arms. New Pixel Core has one public mirror and the manifest's rule wants two, so it waits with the cartoon flow | — |
| [D17](#d17) | `pixel-flow` raises `boot_s` in `config/render.json` from 480 to 600 | Mine, recommended: a window's first boot fetches 6.9 GB more, and the quote is a bound. The person's pod proof measures it | — |
| [D18](#d18) | No version holds a GPU phase or a person's phase | Mine, recommended: the workers reach no pod. The person renders the flows after the image is re-pinned | — |
| [D19](#d19) | Each version builds on claude-opus-5-5 high, its moderate phases and its close on claude-sonnet-5-5 high; converge runs on claude-sonnet-5-5 high with conformance on claude-sonnet-5-5 high, adversarial on claude-opus-5-5 high and the fixer on claude-sonnet-5-5 medium; release and cut on claude-sonnet-5-5 high. `decide: recommended` stands on each | Mine, recommended: new logic in each version, and a wrong graph is silent wrong output on a paid pod; these are the models the last versions shipped on | — |
| [D20](#d20) | `ROLE_DIALS` gains `grid_down` costing `grid_cell` and `grid_method`, and `grid_up` costing none; `load_flow` refuses a flow declaring one grid role without the other, naming the flow and the role it lacks | Mine: [D15](#d15) says the roles cost the dials. The node that scales down reads both, and the node that scales up reads the canvas alone, so each dial has a reader and `dials_read` still holds both directions. A lone role is a small image saved or a resize of nothing, with the suite green | costing both dials on both roles, which names a dial `grid_up` never reads; allowing one role alone |
| [D21](#d21) | `build_graph` patches `grid_down` with `_grid_target`'s width and height and the method as `upscale_method`, and `grid_up` with the canvas. `_grid_target` refuses a cell that is not a positive whole number dividing both sides of the canvas, and a method outside `GRID_METHODS`, each naming the flow | Mine: it follows `_hires_target`, whose refusal comes out of `build_graph` before any graph is submitted. The method is checked at the render and not at load because the manifest's dials are values, and no other dial's kind is checked at load | rounding the target, which makes uneven cells; a check of the method at load |
| [D22](#d22) | The pixel flow's graph is the vivid flow's with the nodes `30` to `35` removed, node `1`'s `ckpt_name` the checkpoint of [D16](#d16), a node `36` and a node `37` added, and node `12` reading `37`. Node `36` is an `ImageScale` reading node `11`, its method `area`, its crop disabled; node `37` is an `ImageScale` reading node `36`, its method `nearest-exact`, its crop disabled. Their sizes are placeholders the render patches | Mine: [D15](#d15)'s chain in the vivid graph's own numbering, with ids the vivid graph never used, so a diff against it names exactly what moved | reusing the ids `30` and `31`, which hides the removal in a diff |
| [D23](#d23) | The pixel flow's manifest is format 6: the vivid flow's inputs, vocabulary and `tagger`; the prompt of [D16](#d16) with the vivid separator; the vivid dials without `hires_scale`, `hires_steps` and `hires_denoise`, with `ip_weight` 0.9, `grid_cell` 8 and `grid_method` `area`; the vivid nodes without `hires_resize` and `hires_sampler`, with `checkpoint` `1`, `grid_down` `36` and `grid_up` `37`; the vivid models with the base checkpoint's entry replaced by the Nova checkpoint's and the upscaler's removed; the one choice `nova` of [D16](#d16) naming no prompt words of its own; empty draft rules | Mine: [D15](#d15) and [D16](#d16) as written. The flow's own words are the first choice's, as in the gothic flow, so a render from an approval naming no model reads the same words | a prompt override on the choice, which says the same words twice |
| [D24](#d24) | The checkpoint's entry in `config/models.json` and its `Spec` in `SPECS` of `tools/derive_manifest.py` are written by hand from [D8](#d8)'s row, after the entries `style-models` added, in the order the deriver emits; `config/image.json`'s `files` is re-derived in the same phase; the image is not rebuilt | Mine: the build reaches no mirror, so it cannot run the deriver, and the weekly drift run is the check that the entry and the spec agree. The file is copied into the pod image, so the record follows it | running the deriver, which the ship line cannot |
| [D25](#d25) | The pixel flow's digest enters `PINNED` in `tests/test_flow.py` and is named in the changelog by the phase's own CHANGELOG entry; `config/ui.json` offers `summon-pixel-ill` after `summon-gothic-ill`; the recorded pass under `tests/record/` is regenerated with `uv run python -m tests.record` in that phase | Mine: [D13](#d13) and the pin rule of the flows page. The recorded pass drives every flow in `flows/`, so the flow is reached with no step added, and the record gains the flow's graph, its run files and the hub's column | a hand edit of the record |
| [D26](#d26) | A test binds each scenario by its key. The tests of the grid read a scratch flow written by `_grid_flow` in `tests/test_generate.py`, never a directory in `flows/`; the tests of the pixel flow read the tracked flow | Mine: a role is tested in isolation from the flow that first uses it, so phase 1 ends green with no tracked flow declaring a grid role, and the flow's tests are written when it exists | testing the roles through the flow alone, which leaves phase 1 untested |
| [D27](#d27) | No decision in force is added or overturned: docs D79 of `style-models` says a flow offers models, and the grid roles are a flow's own declarations ([docs D14](../../../docs/decisions.md#d14--a-flow-is-one-flat-directory)). No task edits `docs/decisions.md` | Mine: the brief settles no decision of the page for this flow, and an invented one is scope the source did not settle | a decision for the grid, which the brief leaves out |
| [D28](#d28) | The rule that the manifest declares one checkpoint moves from a count to a membership. `test_the_manifest_declares_exactly_one_base_checkpoint` of `tests/test_manifest.py` becomes a test that the base is declared once, and a test of phase 3 holds every other entry of the checkpoints tree to a tracked flow's choice. The test that reads the base's digest picks the base's entry by its dest | Mine: the count fails when the Nova checkpoint enters, and docs D8, as `style-models` amends it, lets a flow offer another Illustrious checkpoint. "A second path in everything but name" stays refused: a checkpoint beyond the base needs a flow's choice that names it | deleting the count test, which drops the guard; a tuple of the test's own in phase 2, which phase 3 would make a second list of what the flows say |

### D1

Read here: this version is the third of the chain and builds on `model-pick`. It regenerates `tests/record/` once, in
phase 3.

### D2

Read here: the pool's debt is not paid here; `style-models` paid 0000·U1. This version opens no file the card lists.

### D3

Read here, built in `style-models`: the pixel flow's manifest is format 6 and holds `model_choices` and `draft`.

### D4

Read here: the shipped flows each offer `wai-v17`; the pixel flow's `nova` is the first of its own.

### D5

Read here: the approval's `model` is optional and names a choice's id. The pixel flow offers one choice, so none is
needed for it.

### D6

Read here, not built: the pixel flow's draft rules are empty, so a draft of it starts as any flow's does.

### D7

Read here: the render patches the choice's checkpoint on the `checkpoint` role. The pixel flow declares the role and
needs no code of its own for it.

### D8

Built here for the checkpoint: its entry is the row's. The LoRAs entered with `style-models`.

```
checkpoints/novaPixelsXL_v30.safetensors   the digest and the size of the row
  1  publikey/nova-pixels-xl           at 5fd8ac23…  novaPixelsXL_v30.safetensors
  2  aaron-chm/OtherModelArchive       at 525ee82f…  Crody/novaPixelsXL_v30.safetensors
```

### D9

Not built here: `LoraLoader` is classified in `style-models`. The pixel flow's graph holds `CheckpointLoaderSimple` and
`ImageScale`, both already classified.

### D10

Not built here: the gothic flow stands from `style-models`.

### D11

Not built here.

### D12

Read here: the name `summon-pixel-ill` follows the rule `style-models` amended into the docs: `<verb>-<style>-ill`.

### D13

Built here for the pixel flow: `config/ui.json` offers `summon-pixel-ill` after `summon-gothic-ill`. A column's heading
stays the flow's id.

### D14

Not built here: the app's side is `model-pick`'s.

### D15

This version. The roles and their dials are phase 1, the graph is phase 3.

### D16

This version. The checkpoint is phase 2 and phase 3, the words and the one choice are phase 3.

### D17

This version, phase 2: `boot_s` of `config/render.json` is 600.

### D18

No phase here rents a pod or holds a person's step.

### D19

The models of the brief's row are the run's; nothing in the change names a model.

### D20

```
isekai/foundation/flow.py    GRID_ROLES = ("grid_down", "grid_up")
                             ROLE_DIALS  + "grid_down": ("grid_cell", "grid_method")
                                         + "grid_up":   ()
load_flow                    one of GRID_ROLES in `nodes` and not the other ─▶ Refusal naming the flow and the role
```

An empty tuple for `grid_up` keeps it in the mapping, so `dials_read` and the refusal of a missing dial both see it.

### D21

```
_grid_target(flow, width, height) -> dict   {"width": width // cell, "height": height // cell}
GRID_METHODS = ("nearest-exact", "bilinear", "area", "bicubic", "lanczos")      the scaler's own names

patch("grid_down", width=…, height=…, upscale_method=dials["grid_method"])
patch("grid_up",   width=width, height=height)
```

The canvas is `photo_resolution(photo)`, the size the latent takes, so the second node returns to it. Each role is read
only where the flow declares it, as the hires roles are, so no other flow builds a different graph.

### D22

```
11 VAEDecode ─▶ 36 ImageScale  area, crop disabled ─▶ 37 ImageScale  nearest-exact, crop disabled ─▶ 12 SaveImage
```

Nodes `30` to `35` are the upscaler's loader, the upscale, the resize, the encode, the second sampler and its decode.
Node `1` is the checkpoint loader. Nothing else of the vivid graph moves, the identity chain's `end_at` included.

### D23

```
nodes   photo 2   positive 3   negative 4   identity 8   latent 9   sampler 10   openpose 18   scale 22
        clip_skip 23   checkpoint 1   grid_down 36   grid_up 37
dials   cfg 5  steps 28  sampler_name euler_ancestral  scheduler normal  denoise 1.0  clip_skip -2
        ip_weight 0.9  identity_cn_strength 0.8  openpose_strength 0.6  grid_cell 8  grid_method area
```

The prefix, the empty trailer and the negative are [D16](#d16)'s. An empty trailer is left out of the assembled prompt, as
`assemble` drops an empty part. The choice is `{"id": "nova", "label": "Nova Pixels XL v3", "checkpoint":
"novaPixelsXL_v30.safetensors"}`.

### D24

The entry follows the `style-models` entries in both files. `PINNED` in the deriver does not move, since no revision it
holds moves. The tasks check the entry's destination and the test of its sources reads the rest.

### D25

The phase's CHANGELOG entry names the flow's digest, as the test that holds every pinned digest in the changelog needs.
The phase's gate runs after that entry, so a task's check of the digest leaves that test out. `tests/golden/` names no
pixel flow and stays as it is.

### D26

```
_grid_flow(tmp_path)   a scratch flow: positive, negative, latent, sampler, grid_down, grid_up
                       over a graph of those nodes and their ImageScale nodes; model_choices and draft as `_fewer_roles_flow` writes them
```

### D27

A change that adds or overturns a decision in force names the decisions page in a task. This one does neither, so no
task names it.

### D28

```
before   len(checkpoints/ entries) == 1                                                the base alone
after    the base is declared once                                                     phase 2
         every other checkpoints/ entry == checkpoints/ + a tracked flow's choice.checkpoint     phase 3
```

Phase 2 ends with the Nova checkpoint in the manifest and no flow naming it yet, so the membership test is written in
phase 3 with the flow. The count's old comment says a second declared checkpoint is a second path in everything but
name; a flow's choice is what names it. The helper returns the dests it finds, so a stray entry added to a copy of the
manifest is a case the test feeds it, and the failure names the dest.

## Tests

The change adds unit tests and no end-to-end test. The recorded pass drives every flow in `flows/` through the verbs, so
the pixel flow is reached by it with no step added (`T2`), and each refusal and patch is a call a unit test sees (`T1`).
It moves the record under `tests/record/`, written by `tests.record`, and no golden.

| layer | adds | removes | reason |
|---|---|---|---|
| unit | the tests the tasks name, in `tests/test_flow.py`, `tests/test_generate.py` and `tests/test_manifest.py` | none | `T1`: each is a refusal, a patch, a comparison of files or a read of an entry |
| end-to-end | none | none | `T2`: the recorded pass reaches the same state, and `make e2e` is out of the gate |

One test is replaced, by [D28](#d28):

| test removed | carried by |
|---|---|
| `test_the_manifest_declares_exactly_one_base_checkpoint` in `tests/test_manifest.py` | `test_the_manifest_declares_the_base_checkpoint_once` and `test_every_checkpoint_beyond_the_base_is_named_by_a_flows_choice`, which keep its guard against a second path; its count is retired by D8 as `style-models` amends it |

Tests the change edits, none for a lost assertion: `PINNED` in `tests/test_flow.py` gains the flow's digest, which
`test_every_tracked_flow_is_pinned_at_all` holds equal to the tracked set; `test_the_base_checkpoint_carries_the_digest_its_publisher_states`
reads the base's entry by its dest; and the recorded files move with the flow.

## Dependencies

None.

## Risks / Trade-offs

- **The names are the chain's.** This design reads `Flow.choice_ids`, the `checkpoint` role's patch (`ckpt_name`) and the
  format-6 keys as `style-models` built them. The first tasks of phase 1 halt where a name is missing.
- **The flow does not render until the image is re-pinned.** The pod's image holds the models manifest it was built with,
  so a render of the pixel flow fails there until the person rebuilds, re-pins and proves it. The flow is offered in the
  hub meanwhile, as the gothic flow is.
- **The checkpoint's entry is written by hand.** The deriver is not run, so the weekly drift run finds a typo. The digest
  and size are the row's, and each source agrees on both.
- **The window's first boot is longer.** The checkpoint is large, so `boot_s` rises as a bound, and the person's pod proof
  measures what it needs. The models volume must hold the manifest's files together, which the window's size in
  `gpunit.toml` was set for.
- **A cell is a flow's, not a render's.** A cell that divides one photograph's canvas may not divide another's; the canvas
  is a multiple of the sampler's grid, so the shipped cell divides it, and a changed cell is a new flow.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Each phase ends on a green `make check`, and the last on a green
`make gate`. The only frozen file that moves is `config/models.json`, and `config/image.json` follows it.
