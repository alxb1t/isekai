# Model pick — design

The review input, the draft's save and the render's detail carry the model; Review picks it and the large view names it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

This is the second of a chain of versions and builds on [style-models](../0213-style-models/design.md), whose design
and tasks stand in the change directory of its own. That version made the choice a fact of the manifest, the draft,
the approval and the render: the draft and the approval hold an optional `model`, `save_draft` takes it and the ids the
flow offers, `token_budget` counts the chosen words, and every new render's record names the id it applied.
Nothing in the app reads or writes it yet, so a draft's file is the only way to pick.

```
flow.json model_choices ─▶ review input  models [{id,label}], model ─▶ Review ④ select
                                                                         │ PUT draft  fields, renders, model?
render record  model ────▶ render detail model, model_label ──────────▶ large view's line
approval  model ─────────▶ revision: another model is a change
```

The answers' shapes are declared in `shapes.py` ([D63](../../../docs/decisions.md#d63--the-wire-is-declared-in-shapespy-and-held-by-tests))
and the page's types are derived from them ([D67](../../../docs/decisions.md#d67--the-pages-wire-is-derived-from-shapespy-and-a-test-re-derives-it)),
so a new key is declared once and the record under `tests/record/` is regenerated.

## Goals / Non-Goals

- Review shows the models the flow offers and saves the operator's pick with the draft; an approved sheet shows its model.
- The large view's side panel names the model a render was made with, from the render's own record.
- A revision under another model is approved, not refused as a repeat.
- Not here: a flow, a manifest key, a frozen file, a CLI flag, a `was` line for the model on Review, the model in a
  comparison's side, and the image's rebuild.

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
| [D20](#d20) | This version reads what `style-models` left and writes no flow-side code: `Flow.model_choices`, `Flow.choice(model)` and `Flow.choice_ids`, the draft's and approval's `model`, `save_draft`'s `model` and `offered`, `token_budget`'s model argument, and the render record's `model` | Mine: the chain's point is that the app's side stands on the flow's, so a name the app needs is read, not added | adding a reader of the manifest here |
| [D21](#d21) | `shapes.py` gains `ModelChoice` (`id`, `label`); `InputDetail` gains `models: list[ModelChoice]` and `model: str \| None`; `RenderDetail` gains `model: str \| None` and `model_label: str \| None` | Mine: [D14](#d14) asks for the flow's choices by id and label, the draft's model, and the render's model; the label of a detail is the flow's present word for the id, so it is a second key and the id stays what ran | a nested `{id, label}` in the detail, which the label's absence would make a second null form |
| [D22](#d22) | A draft update's `model` is an optional string: absent or null leaves the draft's model as it was, a non-string is refused naming the key, and an id is checked against `Flow.choice_ids` by `save_draft` | Mine: [D5](#d5) says the save takes it and refuses an id the flow lacks; the route owns the body's shape and `save_draft` the ids, as for `renders` | a null that clears the model, which the select has no act for: the first choice is picked by name |
| [D23](#d23) | `token_budget` is called with the draft's model by the input and by the update: the input's own, the update's after the write, and the flow's first where the flow does not offer the id | Mine: `style-models` counts the window over the chosen words at approval ([D5](#d5)), and a page that showed the first choice's count beside another choice's words would state a number nothing reads | leaving the page's budget on the first choice |
| [D24](#d24) | Approval of a draft copied from an approval treats a model that differs from that approval's as a change, comparing the id each reads: an unnamed model is the flow's first choice, and an id the flow lacks differs from any other | Cutter's, recorded as `C1`: the select makes the revision the main use of a second model, and `_refuse_unchanged` compares fields and seeds alone, so the same fields and seed under another model would be refused as a repeat | leaving it, which makes the select a no-op on every revision |
| [D25](#d25) | The render's detail reads `model` from the render's record, null where the record names none or cannot be read, and `model_label` from the flow's choices, null where the flow lacks the id | Mine: [D14](#d14), and [D7](#d7) of `style-models` made the record the one place a render's model is written; a damaged record costs only its own line, as a damaged bake costs only its row | falling back to the approval's model, which a render made before this has not been shown to have used |
| [D26](#d26) | `useSheet` holds `model` beside `renders`, read from the input, saved in the one draft update outside the undo history; the update sends `model` only once the operator has picked | Mine: it follows `renders`; sending none for an untouched draft keeps a draft's file as it was, so [D22](#d22)'s absent key means no pick | sending the first choice always, which writes a key nobody chose |
| [D27](#d27) | `RendersBlock.vue` draws the select at its head, one option per choice labelled by its label; it draws the label as text for a flow with one choice, for an approved sheet and for an id the flow lacks, where it shows the id | Mine: [D14](#d14) names the first two; an id the flow lacks has no label to give and an option for it would invite a pick the server refuses | a disabled option for the missing id |
| [D28](#d28) | The large view's line is made by `modelLine` in `ui/src/models.ts`, the label or else the id or else none, and is drawn under the head on every view that shows the sheet | Mine: a pure function a test reads without drawing a view that fetches on mount; a bake's and a video's view keep the render's sheet, so they keep its model | drawing it on the render's own view alone |
| [D29](#d29) | `tools/derive_wire.py` writes `ui/src/wire.ts` and `tests/record` is regenerated in phase 1, the phase that moves the shapes | Mine: [D67](../../../docs/decisions.md#d67--the-pages-wire-is-derived-from-shapespy-and-a-test-re-derives-it) holds the committed file equal to the tool's, and the record holds each answer's shape | a hand edit of either |

### D1

Built on the default branch and in this chain: this version is the second, after `style-models`, and `pixel-flow`
follows it. It regenerates `tests/record/` once, in phase 1.

### D2

The pool's debt is not paid here; `style-models` pays 0000·U1. This version opens no file the card lists.

### D3

Read here, built in `style-models`: the choices and the rules are the manifest's. This version reads `id` and `label` of
each choice and nothing else of it.

### D4

Read here: each shipped flow offers one choice, `wai-v17`, so every recorded answer holds one model and the select is
text for each of them. The gothic flow, offering two, is the one whose select a test draws.

### D5

Read here, and extended: the draft's save takes `model` through the route ([D22](#d22)). The draft's file still sets it
by hand, and no CLI flag is added.

### D6

Read here, not built: the draft's rules start a draft of the gothic flow; Review shows the result as any draft's fields.

### D7

Read here: the render's record names the id applied, and [D25](#d25) is where the app reads it.

### D8

Not built here: the pixel flow's checkpoint enters with `pixel-flow`. No file of the models manifest moves.

### D9

Not built here: `LoraLoader` is classified in `style-models`. The last phase checks that no frozen file moved.

### D10

Not built here: the gothic flow stands from `style-models`.

### D11

Read here: the gothic flow offers `moriimee` and `sinozick`, which the tests of the select and of the budget draw.

### D12

Not built here. The decision `D79` it adds is cited by the requirement [D24](#d24) amends.

### D13

Not built here: `config/ui.json` is a file of `style-models` and `pixel-flow`.

### D14

This version. Review's renders block gains the select, the input carries the models and the draft's model, the draft's
save takes `model`, the large view's side panel gains a line, and the render's detail carries the model. Phases 1 to 4.

### D15

Not built here: the pixel flow is `pixel-flow`'s.

### D16

Not built here: the pixel flow's model is `pixel-flow`'s.

### D17

Not built here.

### D18

No phase here rents a pod or holds a person's step.

### D19

The models of the brief's row are the run's; nothing in the change names a model.

### D20

```
isekai/foundation/flow.py            Flow.model_choices, Flow.choice(model), Flow.choice_ids     read
isekai/pipeline/review/records.py    save_draft(run, flow, fields, renders, model, offered)       read, called
isekai/pipeline/review/budget.py     token_budget(fields, schema, flow, <model>)                  read, called
isekai/foundation/artifacts.py       Render.model                                                  read
```

The model argument of `token_budget` is the name `style-models` gave it. Phase 1's first tasks halt if the foundation
holds none of these, so a plan built on names that were never built stops before an edit.

### D21

```
class ModelChoice(TypedDict):   id: str, label: str
InputDetail   + models: list[ModelChoice]   + model: str | None
RenderDetail  + model: str | None           + model_label: str | None
```

`models` is the manifest's order, the first the default. `model` of the input is the key the draft or the approval
holds, so a null says the flow's first applies.

### D22

```
payload  {"fields": …, "renders": …, "model": "sinozick", "saved": …}
         model absent or null ─▶ save_draft(…, model=None)    the draft's model stays
         model "sinozick"     ─▶ save_draft(…, model="sinozick", offered=flow.choice_ids)
         model 3              ─▶ Refusal: the update's `model` is not an id
```

The route reads `model` before the lock, as it reads `renders`, so a malformed body refuses without waiting on a write.
`save_draft` refuses an id outside `offered`, naming the ids; the route does not repeat it.

### D23

The input counts over `model` of the draft or the approval it shows, null where none is read. The update counts over the
model it was given, else the one the draft holds, read from the file it wrote: a pick-less save of a draft that already
holds a model counts over that model. `Flow.choice` refuses an id the flow lacks, so each call passes the id only where
`Flow.choice_ids` holds it and null otherwise, and a sheet holding a retired id still opens.

### D24

```
approve(…, definition)    model   = draft's model
_refuse_unchanged(…, definition, model)
  read   = model if model is not None else definition.choice(None).id      (no definition: the keys as written)
  same   = read(draft) == read(origin approval's model)  and fields equal and seeds covered
```

Only an equal model with equal fields and covered seeds is refused. The origin's id is compared as it is, never resolved
by `Flow.choice`, which would refuse an id the flow no longer offers: that id differs from every other, so the revision
is a change. A draft that names such an id itself is refused earlier, by `approve`'s check of its `definition`.

### D25

`read_render` reads the record at `render_record(image.parent, seed)` with `read(…, RENDER_FILE)` and takes its `model`;
a `Refusal` of the read or a missing key gives null. The label is the first label of `Flow.model_choices` whose id is
the record's. Each test writes the record's `model` by hand over `_rendered_twice`'s render of `FLOW`; the case with no
model covers a record without the key and one that is not JSON.

### D26

```
useSheet   model: Ref<string | null>    from detail.model on open; null until picked
           models                       detail.models
           function setModel(id)        sets model, marks dirty, schedules, as setRenders does
saveDraft(place, fields, renders, model, saved)   body gets `model` when model is not null
Draft      payload, asking, asked, + model    a queued save carries the pick as it carries `renders`
```

### D27

```
flow offers two, draft           [ MoriiMee Gothic Niji ▾ ]      select, the held model or the first selected
flow offers one                  WAI-illustrious v17             text
approved sheet                   MoriiMee Gothic Niji            text, the held model's label or the first's
id the flow lacks                old-model                       text, the id
```

The row sits under ④'s label and above the count. `Tab` reaches the select; the keys `j` `k` still walk the count and the
slots, since a select is a control the key store passes over.

### D28

```
modelLine({model: "sinozick", model_label: "Sinozick"})   ─▶ "Sinozick"
modelLine({model: "sinozick", model_label: null})         ─▶ "sinozick"
modelLine({model: null,       model_label: null})         ─▶ null
```

The view draws `model <line>` in the head's own style, under `data-heading`, only where the line is not null.

### D29

`uv run python -m tools.derive_wire` writes the page's types, and `uv run python -m tests.record` rewrites the recorded
answers. The goldens under `tests/golden/` name no answer of the UI and stay as they are.

## Tests

The change adds unit tests and no end-to-end test. The page's tests are vitest files that draw a component to a string or
call a composable, and the server's are `TestClient` cases, so each is the lowest layer that can fail for its behaviour
(`T1`). `make e2e` is out of the gate and no step is added to it (`T2`).

| layer | adds | removes | reason |
|---|---|---|---|
| unit, server | cases in `tests/test_ui_api.py` for the input's models, an input holding an unoffered model, the update's model, its refusal, a row of the wrong-shape table, the budget and the detail's model, label and absence; cases in `tests/test_review.py` for another model, a model the flow lacks and the first choice named | none | `T1`: each is an answer or a refusal a `TestClient` or a call sees |
| unit, page | `ui/src/components/RendersBlock.test.ts` for the select and the text; a case in `ui/src/composables/useSheet.test.ts` for the pick's save; a case in `ui/src/views/RenderLarge.test.ts` for the line | none | `T1`: a string of a drawn block, a request body, and a pure function |
| end-to-end | none | none | `T2`: the recorded pass reaches the same answers |

No test is deleted or merged, so there is no mapping table. Tests the change edits, none for a lost assertion: the `write`
stand-ins of `save_draft` in `tests/test_ui_api.py` take the keywords `model` and `offered` the route now passes, and the
`InputDetail` literals of `ui/src/composables/useSheet.test.ts` and `ui/src/composables/useReviewActions.test.ts` hold the
keys `models` and `model`.
The files the phase moves are `ui/src/wire.ts`, `tests/record/routes.json` and the rest of `tests/record/`, written by
their tools.

## Dependencies

None.

## Risks / Trade-offs

- **The names are `style-models`'.** This design reads `Flow.model_choices`, `Flow.choice_ids`, `save_draft`'s `model` and
  `offered`, and `token_budget`'s model argument as that version's design and tasks give them. Its build may spell one
  otherwise, and the first tasks of phase 1 halt where a name is missing; a spelling that differs is the build's to follow
  in the code it finds.
- **`save_draft` leaves the model where it is given none.** `style-models` gives `save_draft` a `model` that defaults to
  none and states it as it states `renders`, which a save without leaves alone. If its build clears the model instead,
  the tests of phase 1 fail and the build halts, since `save_draft` is that version's.
- **A second model's compare is not shown.** The comparison's side counts its tokens over the flow's first choice, as
  today, and Review marks no `was` line for a changed model. A model is visible on Review's select and the large view's line.
- **A version that differs only in its model reads as a re-roll.** The large view heads a version by comparing the
  fields alone (`_origin` in `isekai/interface/ui/library.py`), as the requirement on a version says, so another model
  alone is a re-roll there while approval counts it a change. The model's own line says which model it was.
- **A model the flow no longer offers is text.** A draft whose file holds such an id cannot be repaired on the page:
  approval refuses naming the ids the flow offers, and the file is the fix.
- **The frozen-file check compares with the stack base.** This version is stacked on `style-models` at `2fe5cd1`, which
  is not yet on `main` and moves the flows, the manifests and `config/models.json` itself; the check of the last phase
  compares with `2fe5cd1`, so it holds for what this version moves alone.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Each phase ends on a green `make gate`, and no phase moves a flow, a
manifest, a frozen file or `config/models.json`.
