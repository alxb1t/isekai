# Cartoon flow — design

Two Civitai files land on the pod at session time by links that grant one file each, the pixel flow gets its second model, and the cartoon flow stands on one of the files. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

This version builds on [pixel-flow](../0215-pixel-flow/design.md), which builds on [model-pick](../0214-model-pick/design.md)
and [style-models](../0213-style-models/design.md). Those made the choice of model a fact of the flow's manifest, the draft,
the approval and the render, added the roles `checkpoint`, `lora`, `grid_down` and `grid_up`, and gave the pixel flow one
choice, Nova Pixels. This version adds a second choice to the pixel flow and a flow of its own, and both need a LoRA that
the image's fetcher cannot take: Civitai answers 401 to a request with no login, and the fetcher takes a Hugging Face
address at a pinned revision and sends no credential.

```
this machine                                                   pod
.env CIVITAI_API_KEY ─▶ civitai.com/api/download/models/<version>
                    ◀── 307 Location: a link for that one file      (not followed)
free pass ... links in hand ... rent ... endpoint answers
        ── SSH, standard input: script + [dest, sha256, bytes, link] a file ──▶ python -
                                                 link ─▶ <dest>.partial ─▶ sha256 ─▶ <dest>
```

The key never leaves this machine. The chain's earlier versions stand on `main` when this one builds, so the names below
are theirs: `Flow.choice`, `Flow.choice_ids`, the role `lora` and its patch, `GRID_METHODS` and `_grid_target`. The first
tasks of phase 1 and phase 4 halt where one is missing.

The ship line's workers reach package hosts only. The build cannot ask Civitai or rent a pod, so each digest is the one
[D8](#d8) states, the ask and the landing are tested on stand-ins and on a child Python over `file://` links, and the
person's first render on a pod is the proof.

## Goals / Non-Goals

- A render session lands the Civitai files its queued choices name, from links asked for before anything is rented, with
  the key kept on this machine.
- The pixel flow offers Nova Pixels and New Pixel Core, and a flow may offer a choice with a LoRA beside one without.
- The cartoon flow is offered in the hub on Sakimichan cartoonish.
- Not here: the image's rebuild, a Hugging Face model moved to session time, a palette cut, a render on a pod, a new
  dependency, a new step line in the session's report, and any change to the page's wire.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | This version comes after `0215-pixel-flow`, which with `0213-style-models` and `0214-model-pick` brings the manifest's `model_choices`, the app's side and the pixel flow | Mine, recommended: it needs all three | — |
| [D2](#d2) | The cartoon flow is `summon-cartoon-ill`: `summon-vivid-anime-wai`'s graph with a `LoraLoader` after the checkpoint, as the gothic flow has it, the hires pass kept, that flow's schema and dials with `ip_weight` 0.9, an empty `draft`. Its one choice is `sakimichan`, labelled `Sakimichan cartoonish`: the LoRA `Sakimi_Cartoon_Ill.safetensors` at 0.6, trailer `sakimicartoon, western cartoon, painterly, soft shading, detailed eyes, soft lighting`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, realistic, photorealistic, 3d, monochrome, greyscale, muted color, anime coloring, anime screencap, see-through, large breasts, signature, watermark, artist name`. `config/ui.json` offers it after `summon-pixel-ill` | Mine, recommended: the settings of the prototype renders the person kept | — |
| [D3](#d3) | The pixel flow offers both models, Nova Pixels first. Its second choice is `core`, labelled `New Pixel Core`: the checkpoint `waiIllustriousSDXL_v170.safetensors`, the LoRA `new_pixel_core-ILL.safetensors` at 0.8, prefix `masterpiece, best quality, amazing quality, newest`, trailer `newpixelcore, pixel, many details, pixel art`, negative `bad quality, worst quality, sketch, lens flare, light particles, dust, realistic, photorealistic, 3d, semi-realistic, monochrome, greyscale, muted color, anime screencap, blurry, jpeg artifacts`, dials `grid_cell` 4 and `grid_method` `nearest-exact`. The pixel graph gains a `LoraLoader` and the roles `checkpoint` and `lora`; the Nova choice names its checkpoint. The flow is re-pinned | The person's: "I need both Nova Pixels XL and New Pixel Core". The words are the prototype's | — |
| [D4](#d4) | A choice with no LoRA, in a flow whose graph has the `lora` role, renders with the loader bypassed: every input reading it reads what it read, and the node leaves the graph | Mine, recommended: Nova has no LoRA, and a loader at strength zero would still need a file to name | — |
| [D5](#d5) | The two files come from Civitai | The person's: "if it is on the civitai we can allow it". Civitai answers 401 without a login for both, no Hugging Face repository holds Sakimichan's bytes, and New Pixel Core has one public mirror where the manifest's rule wants two | — |
| [D6](#d6) | The Civitai key stays on this machine. `isekai render` reads `CIVITAI_API_KEY` from the session's environment, asks Civitai's download address for each file with it, and takes the redirect's address without following it: a link on `b2.civitai.com` that carries a download grant for that one file and not the key. Only the links cross to the pod. The key enters no pod's environment, no command line and no log | Mine, recommended: the person allowed Civitai; this is narrower than a key on a rented machine, whose operator can read its memory. Tried 2026-12-22: both files answer 307 to such a link, and the link serves the file with no credential | — |
| [D7](#d7) | The files land at session time. After ComfyUI answers and before the first render, the session sends over its SSH, on standard input, a short stdlib Python script and one line a file: dest, sha256, bytes, link. On the pod each file is skipped when present with that digest, else downloaded beside its place, hashed, and moved in only when the digest matches; a mismatch or a failed transfer ends the session before a render, tried three times as the video's models are. The pod's lines are printed with their printable characters alone, and a link is never printed | Mine, recommended: a link lives for hours, so it cannot sit in the image's manifest; the image's fetcher takes Hugging Face addresses alone, and this needs no image rebuild | — |
| [D8](#d8) | The files are declared in a new `config/civitai_models.json`: for each, dest, sha256, bytes, Civitai's version id and file id. `loras/Sakimi_Cartoon_Ill.safetensors`, sha256 `870c0c50ab576275ade22bcaa5bb04ad655c0b6e45bce9f575d262edb0e8d212`, 228454596 bytes, version 1549429, file 1449228. `loras/new_pixel_core-ILL.safetensors`, sha256 `228813350da10758a0ad3909bdff315de17e7d903148a1ce2f8c54fdb925ed17`, 228461428 bytes, version 2392525, file 2282688. The gate holds every model file a flow's choices name to `config/models.json` or to this manifest, and to the flow's `models` | Mine, recommended: one file a question, as the other manifests are; each digest is the one Civitai publishes for the file | — |
| [D9](#d9) | Free work first: a queue with a render whose choice names a Civitai file is refused before anything is rented when the key is absent, and the links are asked for before the pod is made, so a refused key or a withdrawn file costs nothing. A session with no such render asks Civitai nothing and needs no key | Mine, recommended: the session's own rule | — |
| [D10](#d10) | The estimate gains `style_models_s`, 120, from `config/render.json`, added when a queued render's choice names a Civitai file | Mine, recommended: two files of 228 MB on a pod's link; the quote is a bound | — |
| [D11](#d11) | `./THREAT_MODEL.md` says so: `.env` holds the Civitai key, which reads what the account may download; this machine asks Civitai for links; the pod fetches from Civitai's storage and keeps a file only by its pinned digest; a link is a grant for one file, sent over the session's SSH. `.env.example` declares the key's shape. New decision D80; D27 and D28 gain the sentence that a Civitai file lands at session time | The person's, in substance: they allowed Civitai. The text records the narrower way taken | — |
| [D12](#d12) | No dependency: the request and the script are the standard library's | Mine, recommended | — |
| [D13](#d13) | The version builds on claude-opus-5-5 high, its moderate phases and its close on claude-sonnet-5-5 high; converge on claude-sonnet-5-5 high with conformance on claude-sonnet-5-5 high, adversarial on claude-opus-5-5 high and the fixer on claude-sonnet-5-5 medium; release and cut on claude-sonnet-5-5 high. `decide: recommended` stands | Mine, recommended: a secret and a paid session are in its path | — |
| [D14](#d14) | The manifest's reader and the pure rules are `isekai/foundation/civitai.py`; the request, the pod's script and the landing's input are `isekai/boundary/civitai.py`; `isekai/boundary/gpu.py` sends them and holds the key's reads; the queue's files and the estimate are `isekai/interface/plan.py`'s; the session's order is `isekai/interface/render.py`'s | Mine: a config's reader sits in the foundation as `flow.py` does, the network and the SSH are the boundary's, and the quote and the session share `plan.py` as `estimated` already makes them | a block in `provision.py`, which the image copies and no version edits |
| [D15](#d15) | `config/civitai_models.json` is `manifest_version` 1 and `entries`, each with `dest`, `sha256`, `bytes`, `version` and `file` and no other key; `read_keyed` reads it; `dest` is under `loras/` or `checkpoints/`; a destination is held once. `civitai_dest(filename, files)` matches a graph's name to the tail of a destination as `manifest_dest` does. It is declared by hand, with no deriver | Mine: the refusals are the other manifests' own, named by file and entry. The ids are what a person finds on Civitai's page; the ask uses the version. The build reaches no Civitai, so a wrong digest shows at the first landing as a mismatch before any render | a deriver reading Civitai's public record, which the ship line cannot reach |
| [D16](#d16) | `ask_link` sends one GET to `https://civitai.com/api/download/models/<version>` with the key as a bearer token, through an opener that follows no redirect, and takes the 307's `Location` as the link. It refuses, naming the file and never the key: a status of 401 or 403 as a refused key, 404 as a withdrawn file, any other status or no `Location`, a link that is not https, one holding the key, one with a space, a quote, a backslash or a control character, and an ask that does not answer. One try | Mine: a grant for one file is all the pod needs. A link holding the key would put it on the pod, so it is refused; a link with a quote or a space could break the line the pod reads. A blip costs a re-run of a free pass | following the redirect, which hands the key to the storage host; three tries, which spend the free pass's time on a withdrawn file |
| [D17](#d17) | `landing_input(root, rows)` is `ROOT = ` and the root as a JSON string, `FILES = [` and a JSON array a file, `]`, then the script, one text; the pod runs it as `/opt/ComfyUI/.venv/bin/python -u -` with the root `/opt/ComfyUI/models`, and a test hands it a scratch directory. The script, for each row: skips a file present under its digest, else downloads to `<dest>.partial` beside it, hashing as it reads, and moves it in with `os.replace` only when digest and size match; it prints `<dest>: present`, `landed` or `refused: <reason>` with the exception's class name and never a URL, and exits 1 at the first failure after removing its partial | Mine: one standard input carries script and data, so no link is on a command line, and a JSON array of strings and whole numbers is a Python literal, so the script reads its rows with no parser | a file of the script sent first and a second call, which doubles the tries; a shell loop with `curl`, which the image may lack |
| [D18](#d18) | `land_civitai(ssh, payload, links, say, *, run, pause_s)` in `gpu.py` shares one send-and-retry with `land_models`: `LAND_TRIES` tries, `retry_s` between, each line said in printable characters with each link in it said as `<link>`, a refusal after the last. `land_models`'s lines and refusal stay byte for byte | Mine: the video's models are tried as D7 says these are, and one loop holds both to it | a second copy of the loop |
| [D19](#d19) | The key is `CIVITAI_API_KEY`, read by `civitai_key(seams)` from the environment `environ_of` gives. `without_civitai_key(environ)` takes it out of what `in_pod` hands `open_session` and of what `run_gpunit` hands its child. No refusal, line or record is built from the key | Mine: gpunit reads one key of its environment and builds the pod's environment from its spec, so it needs no other, and a test can hold that the key is nowhere else | handing gpunit the whole environment, as the RunPod key is |
| [D20](#d20) | `_session` asks after the free pass and before `seams.busy`: `civitai_of(lines, wired)` names the files the queue's choices need; with none it reads no key and asks nothing; with some and no key it refuses naming the first file and `CIVITAI_API_KEY`; else `seams.ask_link(file, key)` is called for each, in order, and the links are kept in a `Landing`. `_rendered`'s body lands them before its first line, with no step line and no record; a refusal there leaves through gpunit's teardown as any refusal in the body. `Seams.ask_link` defaults to `ask_link` | Mine: [D9](#d9) as the session's order, with the seam a test replaces as every other reach of the session is. A step line would add a key to the drawer's steps, which the page's wire does not carry | a `models` step in a render session, which moves `shapes.py` and `wire.ts` |
| [D21](#d21) | `civitai_of` takes each line's flow and each run the line plans, reads the approval's choice with `queued_choice(run, flow)` of `pipeline/generate.py` (the approval's `model` through `Flow.choice`), and returns the Civitai files that choice names, each once, in first-seen order. A choice names a file by its checkpoint's name and its LoRA's name, each matched by `civitai_dest` | Mine: the render resolves the same choice from the same approval, so the session and the render cannot disagree about what a queue needs | reading the flow's graph, which names the first choice's files whatever the approval picks |
| [D22](#d22) | `Timing` gains `style_models_s`, required in `config/render.json` at 120 as every figure is. `estimate` takes `landing_s` and adds it before the factor; `estimated` takes `landing` and passes the figure when true; `quote` and `_session` each pass whether `civitai_of` found a file. `Quote` gains `landing_s`, and the page's `boot_s` is the boot plus it, so the dialog's parts add up and the wire does not move | Mine: [D10](#d10), with the quote and the session taking it from one function as the edits' time is | a new key on the quote's wire, which moves the browser's types for a figure the dialog already sums |
| [D23](#d23) | A flow with the role `lora` loads with a choice that names no LoRA. `build_graph` then removes the loader: each input holding `[loader, 0]` takes the loader's `model` input, each holding `[loader, 1]` its `clip` input, any other output index is a refusal naming the flow, and the node leaves the graph. This overturns the refusal at load that `style-models` made | Mine, [D4](#d4) as code. The refusal kept a flow from rendering one choice's LoRA under another's name; a bypass does the same by leaving none | a loader at strength zero, which needs a file; a second graph for each choice |
| [D24](#d24) | `_grid_target` and the patch of `grid_down` read the dials the choice sets over the flow's, as `_hires_target` reads them, so `core` snaps to a cell of 4 by `nearest-exact` and `nova` to the flow's own | Mine: the choice's dials are patched over the flow's in `build_graph`, and a reader of the flow's alone would build `core` on Nova's cell | a second reader of the choice in the grid's own code |
| [D25](#d25) | The pixel graph is `0215`'s with a node `38`, a `LoraLoader` named `new_pixel_core-ILL.safetensors` at 0.8 reading node `1`'s model and clip, node `8`'s `model` and node `23`'s `clip` reading it. Its manifest gains the node role `lora` `38`, the base checkpoint and the LoRA in `models` after the Nova checkpoint in dest order, and the choices `nova` then `core` of [D3](#d3), `core` naming its prompt and dials. The flow's own words stay Nova's | Mine: the choice replaces the words and the dials it names and the flow keeps the rest, so Nova reads as it did; node `38` is an id the pixel graph never used | reusing `36`, which the grid holds |
| [D26](#d26) | The cartoon graph is the vivid graph with a node `36`, a `LoraLoader` named `Sakimi_Cartoon_Ill.safetensors` at 0.6 reading node `1`'s model and clip, node `8`'s `model` and node `23`'s `clip` reading it, the VAE reads of nodes `11`, `33` and `35` still node `1`'s. Its manifest is the vivid flow's with the identifier, `ip_weight` 0.9, the node role `lora` `36`, the LoRA among `models` in dest order, the one choice, an empty `draft`, and the flow's own trailer and negative the choice's words | Mine: it follows the gothic flow's graph in the vivid numbering, and the choice names no words of its own as the pixel flow's first choice does | a prompt override on the choice, which says the same words twice |
| [D27](#d27) | The gate reads both manifests: one helper gives each destination's digest over `config/models.json` and `config/civitai_models.json`, and the gate tests of `tests/test_flow.py` that read the models manifest read it; a test holds no destination in both | Mine: [D8](#d8) says the gate holds a file to either, and one helper keeps the tests from each choosing a manifest | a copy of each test for the second manifest |
| [D28](#d28) | The pixel flow is re-pinned and the cartoon flow pinned, each digest in `PINNED` of `tests/test_flow.py` and in the phase's changelog entry, and `tests/record/` is regenerated with `uv run python -m tests.record` in each phase that moves a flow | Mine: the pins page's rule for a model added to a flow, and the record is derived | a hand edit of the record |
| [D29](#d29) | The documents: new D80 on the decisions page, and D26, D27, D28, D36 and D79 amended where each lives; `THREAT_MODEL.md`, `.env.example`, `docs/pins.md`, `docs/modules.md`, `docs/data-flow.md`, the group READMEs, `README.md` and `AGENTS.md` | Mine: [D11](#d11) names D80, D27 and D28; the estimate and the session's order are D26's and D36's, and the bypass is D79's | a decision for each piece, which says one thing over and over |
| [D30](#d30) | No phase holds a GPU step or a person's step. The person's first render of either choice, with the key in `.env`, is after the release | Mine, recommended: the workers reach no pod and no Civitai | — |
| [D31](#d31) | Refusals that a unit test sees are held by tests of their own: the key's reach, by a session run with the key in its environment whose every line, record and gpunit call is read for it; the landing's script, by a child Python over `file://` links on a scratch root | Mine: the key and the pod's script are where a mistake is silent | trusting review alone |

### D1

Read here: the versions this one follows stand on `main`, so `Flow.choice`, the `lora` role's patch and the pixel flow exist. The
first tasks of phase 1 and phase 4 halt where one does not.

### D2

Built in phase 5. The decision's own text is the flow's words.

### D3

Built in phase 4. The pixel flow's second choice and its LoRA are phase 4's; the Civitai file it names is phase 1's.

### D4

Built in phase 4 with [D23](#d23).

### D5

Read here: these files are the Civitai manifest's whole content.

### D6

Built in phases 2 and 3. The key's reads are `civitai_key` and `without_civitai_key` of `isekai/boundary/gpu.py`; the ask is
`isekai/boundary/civitai.py`'s.

### D7

Built in phase 3, shaped by [D17](#d17) and [D18](#d18).

Fix note (2026-12-23, R3): bytes that are not the manifest's, by size or digest, end the landing on its first try, as the delta's *bytes that are not the manifest's end the landing at once* says; a failed transfer is still tried three times.

Fix note (2026-12-23, R2, round 2): the delta's requirement sentence says the same as its scenarios — three tries
when a try fails in transfer, one when it ends as a digest or size mismatch; the edit is conformance R2's.

### D8

Built in phase 1.

```
config/civitai_models.json
  loras/Sakimi_Cartoon_Ill.safetensors      870c0c50…  228454596  version 1549429  file 1449228
  loras/new_pixel_core-ILL.safetensors      22881335…  228461428  version 2392525  file 2282688
```

The gate's reads are [D27](#d27). The digests and sizes are the rows above, which each equal Civitai's published value.

### D9

Built in phase 2, in the session's order of [D20](#d20).

### D10

Built in phase 3, as [D22](#d22) says.

### D11

Built in phase 6.

### D12

Read here: `urllib.request` for the ask, `urllib.request` inside the pod's script, `hashlib` and `os` for the rest.

### D13

The models of the brief's row are the run's; nothing in the change names a model.

### D14

```
foundation/civitai.py   CivitaiFile(dest, sha256, bytes, version, file)   load_civitai_models(path)   civitai_dest()
                        civitai_files_of(choice, files)
boundary/civitai.py     KEY_NAME   ask_link(file, key, *, opener)   landing_input(root, rows)   unkeyed(dests)   the script
boundary/gpu.py         civitai_key(seams)   without_civitai_key(environ)   land_civitai(…)   Seams.ask_link
interface/plan.py       civitai_of(lines, wired)   Timing.style_models_s   estimate(…, landing_s)   Quote.landing_s  Quote.unkeyed
interface/render.py     Landing   civitai_links(…)   the body of _rendered
pipeline/generate.py    queued_choice(run, flow)   the bypass   the grid's dials
```

`boundary/gpu.py` imports `boundary/civitai.py`, which imports `foundation/` only, so no layer points up and `-S` finds
no wheel on the entry point's graph.

### D15

```
{"manifest_version": 1,
 "entries": [{"dest": "loras/…", "sha256": "<64 hex>", "bytes": <n>, "version": <n>, "file": <n>}]}
```

A refusal names the file and the entry, as `read_keyed`'s do. The version and file ids are positive whole numbers and are read by no
code; the test holds their form.

### D16

```
GET /api/download/models/<version>   Authorization: Bearer <key>   ─▶ 307  Location: <link>
401, 403 ─▶ "refused the key"   404 ─▶ "no longer offers"   other ─▶ "answered <status>"   no Location ─▶ "gave no link"
link not https · holds the key · holds a space, a quote, a backslash or a control character ─▶ refused
```

The opener is `urllib.request.build_opener` with a handler whose `redirect_request` returns `None`, as the fetcher's own
`_KeepRedirect` does; the 307 then reaches the caller as an `HTTPError` carrying its headers. The ask reads the opener from
a parameter, so a test hands it one that answers. The client name sent is `isekai`.

### D17

```
stdin   ROOT = "/opt/ComfyUI/models"
        FILES = [
          ["loras/…", "<sha256>", 228454596, "<link>"],
        ]
        <the script>
argv    ssh -o BatchMode=yes -o ConnectTimeout=10 … /opt/ComfyUI/.venv/bin/python -u -
```

A try's exit is the script's: 0 when every file is present or landed, 1 at the first that is not. A partial file is
removed on every failing path, so a failed try leaves nothing beside the destination and the next try starts clean.

Fix note (2026-12-23, R3): the script exits 2, `MISMATCH_EXIT`, at the first file whose bytes arrived and are not the manifest's by size or digest, and 1 at the first whose transfer failed; the row's "exits 1 at the first failure" holds for the transfer alone.

### D18

`land_models` and `land_civitai` differ in what they send, what they name in their refusal and what they hide in a line;
the loop, the argv and the pause are one function's. `LAND_SCRIPT` and the video's refusal text stay as they are.

Fix note (2026-12-23, R3): `_landed` takes `final`, an exit it does not try again; `land_civitai` passes `MISMATCH_EXIT` and refuses that exit at once naming `config/civitai_models.json`, and `land_models` passes none, so the video's tries stay three.

### D19

`keyed(seams)` and `environ_of(seams)` stay as they are. The key is read through `civitai_key(seams)`, which returns
`None` for an absent or empty value, so an empty line in `.env` is no key.

### D20

```
_session:  free pass ─▶ civitai_of ─┬─ none ─▶ (no key read, nothing asked)
                                    └─ some ─▶ key? ─ no ─▶ Refusal
                                                    └ yes ─▶ ask_link each ─▶ Landing(files, links)
           ─▶ seams.busy ─▶ records ─▶ watched ─▶ _rendered(…, landing)
_rendered: body(session, client, server): land_civitai(session.ssh, …) if landing ─▶ the lines
```

`session.ssh` is on `Pod` already. A session of edits alone has no line, so `civitai_of` finds none.

### D21

```
choice = queued_choice(run, flow)        approval's `model` ─▶ Flow.choice(model)
names  = [choice.checkpoint, choice.lora.name]  where present
files  = civitai_files_of(choice, manifest)     each name found by civitai_dest
```

### D22

```
estimate(…, landing_s=0.0)      seconds = boot + landing_s + teardown + images + edits
estimated(…, landing=False)     landing_s = timing.style_models_s if landing else 0.0
quote   `boot_s` on the page    = timing.boot_s + quote.landing_s
```

`estimate_videos` takes its own `models_s` and no `landing`.

### D23

```
before   a `lora` role with a choice naming no LoRA ─▶ Refusal at load
after    loads; build_graph(flow, choice with no LoRA):
           [loader, 0] ─▶ loader.inputs["model"]    [loader, 1] ─▶ loader.inputs["clip"]    node removed
```

The scenario `image-generation:models:a-lora-flow-needs-a-lora-in-each-choice` leaves the spec, and its case leaves the
refusals' test, carried as the Tests table says. Docs D79, which `style-models` writes, loses the rule and gains the
bypass in phase 6.

### D24

The grid's dials come from the same merge of choice over flow that `build_graph` already does for the sampler and the
hires roles. A test builds `core` and `nova` and holds each cell and method.

### D25

```
11 decode ─▶ 36 grid_down ─▶ 37 grid_up ─▶ 12 save
1 checkpoint ─▶ 38 LoraLoader ─┬─ model ─▶ 8 identity
                               └─ clip ─▶ 23 clip skip ─▶ 3, 4 prompts
1 vae ─▶ 11
nova: node 38 removed, 8 and 23 read node 1      core: node 1 holds the base checkpoint, node 38 holds the LoRA at 0.8
```

The graph's own file names are `core`'s, so the gate's reading of the graph holds the LoRA to the Civitai manifest and to
the flow's `models`. `nova` is first, so `ckpt_name` in `graph.json` stays Nova's.

### D26

```
1 checkpoint ─▶ 36 LoraLoader ─┬─ model ─▶ 8 identity ─▶ 10 sampler, 34 hires sampler
                               └─ clip ─▶ 23 clip skip ─▶ 3, 4 prompts
1 vae ─▶ 11, 33, 35
```

The loader's name and strength in `graph.json` are the choice's, so the graph holds the default choice's files.

### D27

```
declared(dest) = sha256 in config/models.json   or   in config/civitai_models.json
gate tests     every flow model · every graph file · every choice file    ─▶ declared
               a destination in both manifests ─▶ fails naming it
```

### D28

The pixel flow's old digest stays in the changelog, where the entry that pinned it carries it. A phase that moves a flow
adds its entry and its digest in the same phase, so the test that holds every pinned digest in the changelog runs green
at the phase's gate; a task's own check of a digest leaves that test out.

### D29

```
docs/decisions.md   + D80 · A Civitai file lands at session time, by a link that grants one file
                    ~ D26 the estimate adds the landing   ~ D27 and D28 the sentence   ~ D36 the session's order
                    ~ D79 a choice with no LoRA leaves the loader out
THREAT_MODEL.md     the key, the links, the pod's fetch, the grant
```

### D30

No phase here rents a pod or holds a person's step.

### D31

```
test_civitai.py   the script runs as `python -I -` on a scratch ROOT, file:// links, in a child process
test_render.py    a session with CIVITAI_API_KEY = "sekret" in `Seams.environ`: gpunit's environment, every printed line,
                  the session record, the ssh argv and the ssh input are searched for it
```

## Tests

The change adds unit tests and no end-to-end test. The pod's script runs in a child Python on a scratch root over
`file://` links and the ask runs on a stand-in opener, so no test reaches the network (`T1`). The recorded pass drives
every flow in `flows/` through the verbs, so the cartoon flow and the pixel flow's choices are reached by it with no step
added (`T2`); it moves the record under `tests/record/`, written by `tests.record`, and no golden.

| layer | adds | removes | reason |
|---|---|---|---|
| unit | the tests the tasks name, in `tests/test_civitai.py`, `tests/test_flow.py`, `tests/test_generate.py`, `tests/test_render.py` and `tests/test_ui_api.py` | none whole | `T1`: each is a refusal, a patch, a comparison of files, a read of a manifest or a run of the script |
| end-to-end | none | none | `T2`: the recorded pass reaches the same state, and `make e2e` is out of the gate |

These tests lose a part of their assertions to a decision of this change ([D23](#d23), [D25](#d25)), each carried as follows:

| test removed | carried by |
|---|---|
| `test_the_pixel_flow_offers_the_one_model_and_holds_its_checkpoint` in `tests/test_flow.py` | `test_the_pixel_flow_offers_two_models_and_holds_their_files`, which holds the first choice `nova` naming the graph's checkpoint and the upscaler's absence; its clause that the base checkpoint is absent is overturned by [D25](#d25) |
| the case of a `lora` role with a choice naming no LoRA, in `test_a_choice_that_cannot_resolve_is_refused_at_load` of `tests/test_flow.py` | `test_a_choice_without_a_lora_is_allowed_in_a_lora_flow`, which loads the same flow and holds it accepted; the scenario it bound leaves the spec with [D23](#d23) |

Tests the change edits, none for a lost assertion: `TIMING` in `tests/test_render.py` gains the new figure; the gate tests
of `tests/test_flow.py` read both manifests; `test_the_pixel_graph_differs_only_in_the_grid` sets the loader aside;
`PINNED` gains the cartoon flow's digest and takes the pixel flow's new one; and the recorded files move with the flows.

## Dependencies

None.

## Risks / Trade-offs

- **The names are the chain's.** This design reads `Flow.choice`, the `lora` role's patch, `GRID_METHODS`, `_grid_target`
  and the tests named in the Tests table as `style-models` and `pixel-flow` built them. The first tasks of phase 1 and phase 4
  halt where one is missing, and a test named here that is spelled otherwise is found by the key it binds.
- **The ask is proved on a stand-in.** The request's shape and the 307 are the person's trial of 2026-12-22, and a version
  holding more than one file would answer with Civitai's primary one. The pod's digest check refuses a wrong file before a
  render, and the first render on a pod is the proof.
- **The digests are written by hand.** A typo lands nothing and refuses the session at its first landing, naming the file.
- **A link may not outlive the free pass.** Links are asked before the pod is made and used once the endpoint answers,
  within the boot's time, far inside a link's hours.
- **The app opens the window's volume before its child asks.** A withdrawn file is found after that, so the app costs the
  window's volume where the terminal costs nothing. A missing key is refused before, by the quote ([D22](#d22)).
- **Civitai's storage sees the pod's address, and the pod's operator can read a link in memory.** A link is a grant for
  one file, which is what [D6](#d6) accepts and D80 on the decisions page records.
- **The estimate is a bound.** `style_models_s` is the files on a pod's link, and the person's first render measures it.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Each phase ends on a green `make check`, and the last on a green
`make gate`. No frozen file moves: the image is not rebuilt, and `config/models.json` and `config/image.json` stay as
`main` has them.
