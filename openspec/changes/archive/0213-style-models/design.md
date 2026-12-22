# Style models — design

A flow lists the models it offers, an approval picks one, and a render applies and names it; the gothic flow is the first to use it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

This is the first of a chain of versions. It builds the choice of model in the manifest, the draft, the approval and
the render, and the gothic flow that needs it. The app's side (`model-pick`) and the pixel flow (`pixel-flow`) come after it,
so [D14](#d14) to [D17](#d17) are read here and built there.

Today every flow draws on one checkpoint and a flow with another look is a new flow, so the graph a render submits is
the flow's own, patched with the photograph's size, the prompt, the seed and the dials. Nothing chosen at approval reaches
it. The manifest is format 5, every key required, an unknown key refused.

```
flow.json (format 6)                approval                       render
model_choices[0..n] ─────────────▶  model: <id> (optional) ─────▶  graph patched by the choice
draft: replace / add / drop         renders: count, seeds           record: model: <id>
        │
        └─▶ a draft first written from a sheet, or from another flow's approval, starts by these rules
```

The ship line's workers reach package hosts only. The build cannot run the deriver that reads a mirror, dispatch the
image's build or rent a pod, so the models manifest is written by hand from [D8](#d8), `config/image.json` is re-derived
from the tree, and the image's rebuild is the person's after the third release.

Each phase's CHANGELOG bullet names the digests the phase pins, as `tests/test_flow.py` holds. The test that holds it
runs at the phase's gate, after the bullet, so a task's check of a digest leaves that test out.

## Goals / Non-Goals

- A flow manifest declares the models it offers and the rules a draft starts by, and refuses at load what cannot render.
- The draft and the approval carry the choice; the render applies it and records it; the shipped flows render as before.
- The gothic flow is offered in the hub, with two LoRAs behind it in the models manifest.
- Not here: the app's `Model` select and the large view's line (`model-pick`), the pixel flow, a CLI flag for the model,
  the image's rebuild and a pod proof, and any flow mixing choices with a LoRA and choices without one.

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
| [D20](#d20) | `foundation/flow.py` holds the types and the pure functions: `LoraChoice`, `Choice` and `DraftRules`, `Flow.model_choices`, `Flow.draft`, `Flow.choice(model)` and `Flow.choice_ids`, `assemble(…, model)` and `apply_rules(fields, rules)` | Mine: the loader, the assembly and the rules are read by review and by generate, and a stage may not call another, so the foundation holds what both read | a module of its own for choices: the manifest's one reader is `flow.py` |
| [D21](#d21) | A flow declaring the role `lora` refuses a choice that names no LoRA, at load | Mine: it keeps the brief's exclusion of a flow mixing choices with a LoRA and without one from rendering the first choice's LoRA under another choice's name, which is silent wrong output on a paid pod | allowing it and leaving the loader at the graph's own file |
| [D22](#d22) | The rules apply in the order `replace`, `add`, `drop`, and a rule's field must be one of the schema's, or the manifest is refused at load. `edited` stays the comparison of the fields with the sheet's, so a gothic approval reads edited, and a waiting gothic draft counts as work a new draft never replaces | Mine: `edited` is computed from the sheet, never declared, and the rules are a change of the fields; threading the flow into every reader of it would touch the cancel, the discard and the refusal paths for one flow | comparing with the sheet the rules were applied to, which needs the flow in each reader of `_edited` |
| [D23](#d23) | The id is checked where it is written or read: `save_draft` against the ids it is given, `approve` against its `definition` when it has one, and the prompt stage and the render against the flow, the render before any graph is submitted. A draft or an approval copied from another flow's approval carries none | Mine: each writer refuses what it can, and the render is the last place a hand-edited file is caught before a pod is paid for | checking at the render alone |
| [D24](#d24) | A render writes `model` always: the applied choice's id, the first choice's when the approval names none. A render made before this holds none | Mine: a record that names its model for every new render lets the large view read it without a guess; an old one stays a record of what it was | writing it only when the approval names one |
| [D25](#d25) | The card 0000·U1 is paid by naming the folder a checkout writes. `AGENTS.md` names `.factory/local/`; `backlog.py` counts the cards of `.factory/debt/`; `conformance.py` counts the tracked files under `.factory/local`; each metrics record that says why a value was unavailable keeps the reason and drops the folder's name; the `.minions/` line leaves `.gitignore`, `.factory/.gitignore` holding the folder | Mine: the card's own fix, over the records its check finds today, which are more than the card lists | rewriting each record's path to the new folder, which would say a file was read there that was not |
| [D26](#d26) | The recorded files under `tests/record/` are regenerated by `uv run python -m tests.record` in the phase that moves them; the goldens under `tests/golden/` are edited by hand to the digests and keys the writers now give | Mine: the record is derived and a test holds it equal; a golden is a hand-held byte shape | — |

### D1

The versions chain because each regenerates `tests/record/`. This one is first, so it builds on the default branch
alone.

### D2

The pool stands past the line of ten cards and the person ordered these versions first. The card 0000·U1 is
paid here, in the phase after the gothic flow, because the phase that opens [AGENTS.md](../../../AGENTS.md) triggers it.

### D3

The manifest is format 6. `model_choices` and `draft` are required of every flow, so no key is optional and the
allowlist still does all the work of closing a misspelling.

```
"model_choices": [
  {"id": "moriimee", "label": "MoriiMee Gothic Niji",
   "lora": {"name": "MoriiMee_Gothic_Realistic.safetensors", "strength": 0.6},
   "prompt": {"trailer": "…", "negative": "…"}}
],
"draft": {"replace": {}, "add": {}, "drop": {}}
```

A choice's keys are `id`, `label`, `checkpoint`, `lora`, `prompt` and `dials`, and no other. Its `prompt` holds any of
`prefix`, `trailer` and `negative`. Its `dials` name dials the flow declares, and a `dials` value never adds a dial.

### D4

The shipped flows change in their manifests only. Their graphs, schemas and prompts stay byte for byte, so
`tests/record/graphs.json` gains the gothic flow's graph and no other line, and each shipped flow's digest moves.

### D5

The key is `model` on a draft and an approval, under the version each kind already has, as `renders` was added
([D32](../../../docs/decisions.md#d32--a-run-files-version-moves-only-when-an-old-file-could-be-misread)).
The draft's file or the app sets it. Neither the CLI nor `approve` has a flag for it.

### D6

`foundation/flow.py`'s `apply_rules` is one pure function, and `review()` and `draft_from()` call it where they
build the fields. `revise()` and a re-opened draft copy the approval's fields as they are.

### D7

The render's graph is the flow's own where the choice names nothing. The prompt's words reach the graph through the prompt
artifact, which `assemble` builds from the choice, so the graph patches the prompt as it always did.

### D8

The build writes by hand the entry and the deriver's `Spec` of `loras/MoriiMee_Gothic_Realistic.safetensors` and
`loras/Sinozick_Style.safetensors`, every other value the row's, and runs no deriver. The checkpoint enters in `pixel-flow`. The entries follow the upscaler's in both files, in the
order the deriver emits them. `PINNED` in the deriver does not move, since no revision it holds moves.

### D9

`LoraLoader` is added to `SELF_FETCHING_MODELS` with an empty tuple, beside the other nodes that name their file in their
own inputs. `uv run python -m tools.image_record` then re-derives `config/image.json`'s `files`, and nothing else of the
image moves.

### D10

The graph is the semireal flow's with one node added, `36`, a `LoraLoader` reading the checkpoint's model and clip.
Node `8`'s `model` and node `23`'s `clip` read it; the VAE reads of nodes `11`, `33` and `35` stay the checkpoint's.

### D11

The first choice's words equal the flow's own, so a render from an approval that names no model reads the first choice's.
The second choice's trigger word leads its trailer.

### D12

The decisions the change amends are named in the last phase: docs D8, D12, D14, D15 and D29, and the pins page. Docs
D79 is new.

### D13

The hub's list is `config/ui.json`. `tests/record/routes.json` holds the hub's answer, so it is regenerated with the
list.

### D14

Built in `model-pick`. Read here for what this version must leave it: `Flow.choice_ids`, the draft's `model` and
`save_draft`'s refusal.

### D15

Built in `pixel-flow`. Read here for what this version must leave it: roles are patched where a flow declares them, and
the loader refuses a role whose dials the flow lacks.

### D16

Built in `pixel-flow`. This version leaves the `checkpoint` role patched from a choice's `checkpoint`, so the pixel flow
needs no code of its own for it.

### D17

Built in `pixel-flow`.

### D18

No phase here rents a pod or holds a person's step. The gothic flow's first render is the person's, after the image is
re-pinned.

### D19

The models of the brief's row are the run's; nothing in the change names a model.

### D20

```
flow.py   LoraChoice(name, strength)
          Choice(id, label, checkpoint, lora, prompt, dials)
          DraftRules(replace, add, drop)   each a mapping field → tuple of tags
          NO_RULES                        the rules of a flow with none
          Flow.model_choices, Flow.draft, Flow.choice(model), Flow.choice_ids
          assemble(fields, order, flow, model=None)
          apply_rules(fields, rules)
```

`Flow.choice(None)` is the first choice, and an id the flow lacks is a `Refusal` naming the ids it has. `assemble` lays
the choice's `prompt` keys over the flow's.

### D21

The refusal is the mirror of the roles' own: a `lora` role without a LoRA in each choice reads another choice's file under
this one's id.

### D22

`replace` sets a field's tags and `add` appends the ones it lacks, then `drop` removes tags from what is left. A rule
that names a field the schema lacks is a `Refusal` at load naming the field. The sheet-compare of `edited` and of a waiting
draft is untouched.

### D23

```
save_draft(run, flow, fields, renders=None, model=None, offered=())   refuses a model not in offered
approve(…, definition)                                                refuses a model the definition lacks
prompt_artifact, render                                               Flow.choice(model) refuses an unoffered id
```

### D24

The sidecar's `Render` gains `model: NotRequired[str]`. `RENDER_FILE`'s version does not move.

### D25

```
AGENTS.md                      `.minions/` bullet names `.factory/local/`
scripts/metrics/backlog.py     counts the cards of every file under `.factory/debt/` of the primary checkout
scripts/metrics/conformance.py counts the tracked files under `.factory/local`; the measure keeps its name `minions`
metrics/changes/*.json         the records that name `.minions` in a reason: the reason drops the folder
.gitignore                     the `.minions/` line and its comment go
```

### D26

A phase that moves a flow's bytes regenerates the record in the same phase. `tests/golden/prompt.json`, `render.json`,
`sheet.json` and `sheet-empty.json` name `summon-anime-wai`'s digest, and `render.json` gains `model`.

## Tests

The change adds unit tests and no end-to-end test. The recorded pass already drives every flow in `flows/` through the
verbs, so the gothic flow is reached by it with no step added. It moves the record under `tests/record/`, of which
`tests/record/graphs.json` is the file that holds the graphs, and the goldens edited by hand are
`tests/golden/prompt.json`, `tests/golden/render.json`, `tests/golden/sheet.json` and `tests/golden/sheet-empty.json`.

| layer | adds | removes | reason |
|---|---|---|---|
| unit | the tests the tasks name, in `tests/test_flow.py`, `tests/test_review.py`, `tests/test_generate.py`, `tests/test_provision.py`, `tests/test_manifest.py` and `tests/test_metric_scripts.py` | none | `T1`: each is a refusal or a patch a unit test sees |
| end-to-end | none | none | `T2`: the recorded pass reaches the same state, and `make e2e` is out of the gate |

No test is deleted or merged, so there is no mapping table. Tests the change edits, none for a lost assertion:
`test_every_key_this_build_reads_is_required` reads version 6 and the new keys, `_fewer_roles_flow` in
`tests/test_generate.py` declares them, and the metrics tests read the new folders.

## Dependencies

None.

## Risks / Trade-offs

- **A gothic draft reads as edited.** The rules change its fields, so the approval's `edited` is true and a waiting draft
  holds work. A new draft into the gothic flow, from another image, refuses beside it until the operator discards it
  ([D22](#d22)).
- **A style flow does not render until the image is re-pinned.** The pod's image holds the models manifest and the
  fetcher it was built with, so a render of the gothic flow fails there until the person rebuilds and proves it. The
  flow is offered in the hub meanwhile.
- **The two LoRA entries are written by hand.** The deriver is not run, so the weekly drift run is what finds a typo.
  The sha256 and size of each are the row's, and its sources agree on both.
- **`.minions/` leaves `.gitignore`.** A checkout whose run folder is `.minions/` would show it untracked. The tracked
  `.factory/.gitignore` holds `.factory/local/`, which is where the run writes here.
- **Metrics records are edited.** Each keeps its value and its `unavailable` mark and loses a folder name from its reason.
- **The delta holds a `ui` requirement the cut did not write.** Converge's round 1 found the living `ui` spec's
  *Draft from this* diagram listing five flows where the app offers six (conformance R2), so the fix added
  `specs/ui/spec.md` with the requirement modified to list `summon-gothic-ill`. Its commit names R2 under
  `Plan-text:`, a blank line above its trailer block.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Each phase ends on a green `make gate`, and the phases before the
gothic flow's leave `tests/record/graphs.json` as it is.
