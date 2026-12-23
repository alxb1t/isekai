# The data flow

A photograph goes in and an anime image of the same person comes out. Between
them are the staged verbs, each one a command an operator runs, each one writing
numbered artifacts into a run directory that another verb reads.

**Nothing here is implicit.** No stage reads another's output by calling it; each
is handed a path inside a run and hands back a numbered file. No stage imports
another. That is what makes a run resumable from disk and a failure survivable by
its neighbours.

## The verbs

```
  a file the operator chose
      │
      ▼
  import ── cleaned, verified ──▶ <collection>/sources/   pixels and orientation only
      │
  assign ── a flow ticked ──▶ runs/<input-id>/<flow-id>/   empty
      │
  photograph                    written once into photo/, read by every flow
      │
      ├──▶ ① tag ──────▶ photo/wd14/      scored tags, from a local ONNX session
      │               ──▶ photo/tags/      raw tags, from the hosted model
      │
      ├──▶ ① caption ──▶ photo/captions/  prose, for a human to read
      │
      ▼
  ② sheet  ── reads photo/wd14/ ──▶ sheets/   the flow's fields, filled
      │
      ▼
  ③ review ── reads sheets/ ──▶ review/NNN.draft.json
     approve ── reads the draft ──▶ review/NNN.approved.json
      │   with --from, reads the source flow's approval instead, onto its own sheet
     draft ── reads an image's approval, and another flow's own sheet ──▶ review/NNN.draft.json
      │           its seed listed; another flow's sheet filled first from the photograph's tags where none
      │           (or `ui`, the same stage in a browser)
      ▼
  ④ generate ── reads the approved sheet ──▶ prompts/   assembled, offline
              ── then renders each prompt ──▶ outputs/   on a rented GPU
```

**`import` is how a photograph enters a collection.** It reads each file into the
library's `.staging/`, keeps its pixels and orientation and nothing else — a
non-sRGB colour profile converted, a HEIC or WebP turned into a JPEG or PNG —
verifies it by the strip's own walk, and commits the collection's `sources/` in one
move ([D43](decisions.md#d43--a-source-holds-pixels-and-orientation-only)). A RAW,
a file of several images, one past `config/ui.json`'s limit, one past 50 MP and one
render would refuse are refused by name. **`isekai assign`** ticks a flow: it opens the source's
run and gives it that flow's empty directory, which is the stage the hub calls
*assigned*; `--remove` takes one away only while it is empty.

**`isekai draft --flow FLOW <image.png> …`** sends a render back to ③. Into another flow,
the image is copied into that flow's `sources/` under the draft's number. Each path names its
run, flow, approval and seed, `outputs/<NNN>/<seed>.png`; the draft is copied from
that approval, newest or not, with a count of one and the seed listed — into the image's
own flow a revision, into another its fields both flows declare, the rest from that flow's
sheet. Every image is checked first, and a selection is written whole or not at all; a
waiting draft with edits of its own refuses it, and `review --discard` deletes that draft,
while one equal to its sheet is replaced. Approval refuses a
revision that would only re-render images its approval already made. The app's
Compare sets any image of a source — any flow's, or the photograph — or any made video of one on the left of the
image or video it started from. From an image its pick opens on the newest older version that rendered the seed:

```
outputs/001/7.png ─▶ draft ─▶ review/003.draft.json   {count 1, seeds [7]}
                                │ edit · approve · render
                                ▼
                     outputs/003/7.png ─▶ Compare: 001 ⇄ 003, side by side
```

**`isekai discard <image.png>`** deletes one render: its image, its record, its group when that leaves it empty or
holding failure records alone, and its thumbnails in the library's cache. A delete that empties an approval's group
deletes that approval, older ones with no render and the newest's waiting draft; a flow left with no approval keeps
only its assignment (D50). One that leaves images renders what it lacks at the next session. It takes every edit and
video of the render's seed with it, and given an edit's image it deletes that edit, every edit chained from it and the
videos made from their images. Each image's thumbnail goes with it. Given a video's path, it deletes that video alone.

**A tattoo is added by an edit, after the flow** ([D51](decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)).
The operator places it by hand on a finished render; the verbs below cut it, request the bake and run it:

```
  photo ─ isekai ink ─▶ ink.png ─ Krita ─▶ composite.png      free, local, the photograph stays on the machine
  render.png + composite.png ─ isekai edit ─▶ outputs/NNN/<seed>.edit-<k>.{composite.png,json}   pending
  isekai render ─ the session ─▶ crop, mask and control to the pod ─▶ <seed>.edit-<k>.png        the one paid step
```

**`isekai ink <image> <out>`** cuts a tattoo's photograph or image into a layer to multiply over a render. It reads
`config/ink.json`; `--outline` keeps the ink inside a mask and makes it the layer's alpha, `--neutral` and `--depth`
override what the input implies. **`isekai edit <edit> <render> --composite <png>`** derives the ink, the mask, the
crop and the control from the render and its composite, refuses what a Multiply composite cannot be, and writes the
composite and a pending record into the render's group, `<seed>.edit-<k>.*`; the edit is `edits/<id>/`, and its
dials, `--denoise`, `--strength` and `--lines`, may be overridden for one request. Naming an edit's
`<seed>.edit-<k>.png` as the render chains the next edit. **`isekai render <runs>…`**, with no request, then runs each named collection's pending
edits on its pod, after its renders and less each `--without`; every cell is derived and checked first, free, so a
source that changed since the request refuses before anything is rented. The pod receives the crop, its mask and its
control alone; the stitch and the lines are multiplied back here. `show` reads an edit's files, and no render
listing counts an edit.

**A video is requested from a finished image**
([D78](decisions.md#d78--a-video-is-requested-free-and-lives-and-dies-with-its-render)). The request is free and local.
The clip is a video session's work, `isekai render --videos`, which spends money:

```
  render.png or <seed>.edit-<k>.png ─ isekai video --prompt ─▶ outputs/NNN/<seed>.video-<k>.json   queued, free
  isekai render --videos ─▶ <seed>.video-<k>.raw.mp4 ─▶ <seed>.video-<k>.mp4                        the paid step
                            or, past 5 s, raw-<n>.mp4 per segment ─ join ─▶ the same .mp4          a chain
  a failed video ─ isekai video --again ─▶ queued
  <seed>.video-<k>.mp4 ─ isekai discard ─▶ that video's files go
```

**`isekai video <image> --prompt <text>`** takes a render or a baked edit's image and the whole prompt. `--motion`
keeps a motion's name, `--edited` records that a person edited the prompt, `--seed` repeats a sampling seed, else
one is drawn, and `--seconds` sets the length, a whole number from 2 to 10 and 5 by default. Before anything is written
it refuses a blank prompt, an edit with no image, an image with a side the size rule of the recipe's `video.json`
cannot take, seconds outside 2 to 10 or past 5 for a loop, a video that already holds the same image, prompt and seed,
and an image deleted meanwhile.

**The motion picks the recipe.** A name in `videos/loop-wan/motions.json` takes `loop-wan`, a loop, and one in
`videos/oneway-wan/motions.json` takes `oneway-wan`, a clip that ends in a new pose. With no motion, or a name neither
holds, the request takes `loop-wan`, and `--recipe` names the recipe for a prompt of one's own. A `--recipe` that is
not the one holding `--motion`'s name is refused, naming both.

**The app queues the same video.** *Make a video* composes each motion's prompt from both recipes' `motions.json` and
a sentence about the still, written from its render's approved sheet with no model call; *Queue* then runs
`isekai video`, and *Take back* runs `isekai discard`, each a child of the server
([D4](decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)). *Take back* takes a queued video with no paid
clip waiting, and refuses any other, naming what to run.

**A finished video has a view in the app.** A made one plays there, its clip served whole or by byte range. *Queue
again* on a failed one runs `isekai video --again`, *Delete* on a made, failed or missing one runs `isekai discard`,
and *Make another* opens the make-a-video screen filled from it. A made video whose clip is gone reads `missing`: the
app derives the word, and the record still says `made`.

**A video's files** sit in its render's group: the record `<seed>.video-<k>.json`, which the request writes, the pod's
clip `<seed>.video-<k>.raw.mp4`, or one clip `<seed>.video-<k>.raw-<n>.mp4` per segment of a chain, and the video
`<seed>.video-<k>.mp4`. `k` counts per seed, so a video of an edit's
image counts on its render's seed. A video is named by its `.mp4` path, on disk or not. The record holds the recipe and
its digest, the source image and its digest, the size, the prompt, the seed and the seconds, and an `outcome`:
`queued`, `made` or `failed`. A record with no seconds reads as 5.

**`isekai video --again <video>`** queues a failed video again, under its own number, prompt and seed, unless its recipe
has changed since the request. `show` lists each
video under its seed: its number, state, motion and source image, or why its record cannot be read. The app counts a
render's videos on its tile and lists them in its chain.

**`isekai render --videos <runs>…`** makes the queued videos of those runs roots, on a pod of its own, `video/gpunit.toml`'s,
and renders nothing an approval lacks ([D36](decisions.md#d36--a-render-session-is-isekai-render)). `--without <video>`
keeps one out, and `--limit` bounds the session.

```
  port 8189 free ─▶ ffmpeg ─▶ --limit ─▶ hold each root ─▶ find ─▶ check ─▶ finish each raw clip   free
      └─ something queued ─▶ quote ─▶ record ─▶ pod ─▶ land models ─▶ each video ─▶ teardown       paid

  each video:  still ─▶ pod ─▶ raw.mp4 on disk ─▶ colour match · loop blend, a loop's ─▶ mp4 ─▶ made

  a chain:     still ─▶ pod ─▶ raw-1.mp4 ─▶ its last frame ─▶ pod ─▶ raw-2.mp4 …   each kept before it is read
               every raw-<n>.mp4 ─▶ join, dropping each later first frame ─▶ one colour match ─▶ mp4 ─▶ made
```

A video of `s` seconds is ⌈`s` ÷ 5⌉ segments of an equal split, so a clip of 5 s or less is one pass. The quote counts
each segment as a video, and a drawer tile reads `running 2/2` while a chain's second segment runs.

Before it rents it reads every video's record, and refuses the whole session for one it cannot read, a source gone or
changed, or a queued video's changed recipe. A raw clip on disk is finished first, and one that cannot be finished stops
the session before it rents, naming `--without`. The video's models are sent over the session's SSH to the image's own
fetcher once the endpoint answers. A video is sampled from its still, the source scaled to the record's size, and the
graph smooths it on the pod; the Mac's `ffmpeg` reads the clip, the finish takes it to the still's colours and fades a
loop's end into its start, a `oneway-wan` clip's not at all, and `ffmpeg` writes the video. A graph the endpoint refuses records that video `failed`; a finish
that fails leaves it queued beside its raw clip. Each collection's session record is
`<collection>/video-sessions/<id>.json`, in a render session's form and apart from `sessions/`. While the session holds
a runs root, a delete that takes a video and an approval's cancel are refused there
([D74](decisions.md#d74--a-terminal-delete-or-cancel-refuses-beside-a-live-render)).

**The app runs the same session as a job**, in a video slot of its own. `⇧V` on a hub opens the video dialog, whose
quote is the verb's own checks and price over every collection with a queued video, and whose confirmation spends:

```
  dialog: quote ─▶ confirm ─▶ gpunit volume up, in video/ ─▶ render --videos --limit … --session <id>
          --progress json ─▶ gpunit volume down, unless kept ─▶ the video drawer
```

It opens no volume when every paid clip is on disk. Under `--progress json` the verb adds a `models` step, and a line
per video, made or left unmade, naming its number; the slot's videos move by those lines. The app reads no
`video-sessions/` record, so a session run from the terminal is drawn nowhere, while its pod and volume show in billing.
Billing is read from both projects' gpunit records, `.gpunit/` and `video/.gpunit/`, each judged apart: a video pod
alert or a video volume past its window holds the video dialog and leaves Render offered.

Beside them, `show` reads a run's artifacts, versions, producers and failure records,
names what below `photo/` or a flow it does not read, and decides nothing — it writes no file and reaches no model. `compare` reads a collection's runs the
same way and writes one page into the collection directory, `compare.html`: each run's
photograph beside each flow's renders, linked and never embedded.

Every stage verb on a flow — `sheet`, `review`, `approve`, `generate` — takes
`--flow`, required and repeatable, because the flow supplies the schema a stage
fills against and the directory it writes into. `tag` and `caption` take no flow:
they describe the photograph, once, into `photo/`, and every flow reads it, so a
`--flow` is refused naming the command without it
([D17](decisions.md#d17--input-above-flow-below)). `show`, `compare`, `migrate`
and `ui`, which are not stage verbs,
take no `--flow`: `show` and `compare` report every flow the runs already hold —
`compare` takes the collection directory instead of `--runs` — and `ui` takes no
argument at all. It serves the library `ISEKAI_LIBRARY` names, `~/isekai` by
default, where a collection is a folder holding `sources/` with its runs root `runs/`
beside it ([D40](decisions.md#d40--a-collection-is-a-library-folder-holding-sources)).
Its page names the collection, the run's digest and the flow in every URL. It writes
through the functions that own each write — import's for a source, `assign` for
a tick, review's for a draft, its edits and an approval, the foundation's
`delete_render` for a deleted render, and `sheet()` for a target's first sheet when
a draft is made from another flow, which
`interface/drafting.py`'s `draft_across` runs in the server's process, the
sequence `draft --flow` runs too. Every other stage it runs only as the CLI's
own verb, a child of the server
([D4](decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)).

**Prepare is a job of those children.** It asks Ollama first, then runs `prepare`
once over every assigned cell with no sheet,
each photograph tagged, captioned and sheeted before the next, with
`--progress json`: one JSON line per item's start and end on stdout, its prose
appended to the collection's `log.txt` as `[prepare] …`. One Prepare runs at a time,
beside at most one render and one video session; Stop sends its child SIGINT, and the server stopping
interrupts every job. **`/events`** is the page's channel: a snapshot of the three job slots,
billing and the collection's hub on every connect, then a `cell` event per line,
its stage read again from disk.

```
  Prepare ─▶ probe ─▶ prepare: per photograph tag ─▶ caption ─▶ sheet   one child, --progress json
                                               │        │         │
                                               └────────┴─────────┴──▶ /events ─▶ the hub's cells
```

## What a reader needs first

**① is two independent verbs.** `tag` writes the local tag list, then the hosted
one; `caption` writes the prose. Neither reads the other's output, and each
writes only its own artifacts, so `--new-version` on one re-produces nothing the
other wrote ([D1](decisions.md#d1--stage--is-two-independent-verbs)).

Inside `tag`, each tagger's refusal is collected on its own: a hosted failure
leaves the WD14 list written, and a local failure leaves the hosted list written.
WD14 goes first because it is the sheet's input and reaches no network. An
unreachable Ollama costs the prose and the hosted list, never the sheet's input.

**The sheet is built from the WD14 list, not from the prose.** The prose is a
reading aid with no machine consumer downstream. Which is why a missing *hosted*
tag list is an absent aid and never a refusal, while a missing *local* tag list is
a refusal naming `tag`. An all-empty sheet is legal and therefore silent, which is
why that refusal exists.

**A flow that declares `"tagger": false` is the exception.** Prepare tags no
photograph for it alone, and `sheet` writes its sheet with every field empty, for a person to fill on the
review surface ([D31](decisions.md#d31--a-flow-declares-whether-it-is-tagged)).
A caption skipped altogether reaches review as *no caption*, with the `caption`
command that writes it.

Neither tag list is narrowed on the way out: no canonicalisation, no vocabulary
filtering, no re-ordering but by confidence. Narrowing is stage ②'s job, and
seeing behind it is what these artifacts are for.

## The run directory

```
  runs/<input-id>/
      run.json, photo.<ext>   the input and its frame
      photo/                  the photograph's description, every flow's
          captions/   ① prose
          wd14/       ① the local tagger's scored list
          tags/       ① the hosted tagger's raw list
      <flow-id>/              every directory but photo/
          sheets/     ② the flow's fields, filled from photo/wd14/
          review/     ③ NNN.draft.json, then NNN.approved.json
          prompts/    ④ the assembled prompt, written before any endpoint is acquired
          outputs/    ④ the rendered image
          sources/    ③ the image a draft from another flow was drafted from
```

**Input and its description above, flow below.** Above the split is what every
flow shares: the input — the run holds a *copy of the photograph*, which is what
makes it reconstructable from disk — and its description, which one briefing, one
model and one pinned tagger read alike for every flow
([D17](decisions.md#d17--input-above-flow-below)). `photo` is a name the run
keeps, never a flow. Below the split is one subtree per flow, so adding a flow
adds a subtree and no flow can read another's work unless the operator names it as
a source ([D49](decisions.md#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once)).

**A run written before the description was shared holds it under its flows**, and
every stage that reads or writes the description refuses it, naming
`python -m isekai migrate`. `isekai migrate` walks `.data/runs` and every
collection's `runs/`, or the one `--runs` names, and copies each run's caption and
tag lists into `photo/`, byte for byte: a list keeps its number, the newest caption
wins, lists that differ between flows refuse that run, and the old files stay, which
`show` names as not read, until a delete leaves the flow no approval (D50).

The names above are read from `run.py`, which re-exports `names.py`'s, not each stage's: the run owns the layout. Inside
a directory an artifact is `NNN.json`, with `NNN.draft.json` and
`NNN.approved.json` where a stage has that concept — `approved` is a filename
label, not a directory of its own.

What a file holds is `artifacts.py`'s: each kind's shape is declared there once,
with its own version, and every stage reads and writes through its `read` and
`write`.

## How identity is carried

Identity is carried by mechanisms, not by a sentence someone types into a prompt. Each axis is a leg
of the graph, and each leg's strength is a **dial the flow's manifest declares** — the values live in
`flows/<id>/flow.json` and are not repeated here, because a value written twice is a value that can
disagree with itself.

| axis | carried by | its dials |
|---|---|---|
| Face | InstantID + InsightFace — face embedding and keypoints | `ip_weight`, `identity_cn_strength` |
| Composition | **from noise** — `EmptyLatentImage` at full `denoise` | — |
| Pose | a ControlNet on OpenPose, off `DWPreprocessor` | `openpose_strength` |
| Detail | a hires pass — `RealESRGAN_x4plus_anime_6B` upscale, then a second sampler | `hires_scale`, `hires_denoise` |
| Grid | a flow's `grid_down` and `grid_up` nodes snap the decode to a coarse grid, from the photograph's size | `grid_cell`, `grid_method` |
| Register | the prompts, **assembled per run** from an approved sheet | the manifest's prefix, trailer and negative |

**Composition comes from noise, and that is settled.** Taking the photograph out of the latent is what
removed the blur; img2img is a closed avenue for a flow. An edit encodes a render, never the photograph, so
composition still comes from noise ([D51](decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)).

**Register is the one a human touches.** The manifest carries a prefix, a trailer and the negative;
the subject's own canonical tags come from the sheet a human corrected. That correction is the single
largest measured gain in this pipeline, which is why only an approved artifact is ever rendered.

Before any node reads the photograph, an `ImageScale` node puts it on one working resolution computed
by `isekai/shared/image.py` from the photograph's own JPEG or PNG header: aspect preserved, short side
fixed, both dimensions on the grid the sampler needs, and refused past the aspect limit rather than
clamped. No node available here can derive that. A header the reader cannot parse refuses *that
photograph*, rather than defaulting or ending the batch. `clip_skip` is declared in the manifest
rather than committed to the graph file, because the published samples for this base all generate at
a clip skip their prose never states.

**`models/wd14/` is one artifact split in two**, and both halves are pinned in
`config/vocabulary.json`. Row N of `selected_tags.csv` names output neuron N of `model.onnx`, so a
pair from mismatched revisions mislabels every tag — silently, because the vector still has the right
length and every name in it is still a real tag. Both digests are verified before the first inference.
A WD14 artifact records `pinned: true`, and a sheet built from it carries that across. The reader and
the hosted tagger record `true` too: before its first call, the alias is checked against the model and
projector digests `config/reader.json` pins, and a model built from other files is refused.

## What costs money, and what does not

Everything before `generate` is free and local. Prompt assembly happens for the
whole batch *before* an endpoint is acquired, so a malformed sheet costs nothing
rather than a boot. `render` reaches the rented GPU, for the images, and under `--videos` for the videos.

A flow's `model_choices` list the models it offers, the first the default, and its `draft` holds the rules a
draft starts by. A draft first written from a sheet, or from another flow's approval, is changed by those rules in
`isekai/foundation/flow.py`'s `apply_rules`; one copied from the flow's own approval is not. The draft's file sets
`model`, a choice's id, and `approve` copies it into the approval. The render reads the approval's `model`, applies
the choice to the prompt and the graph, and writes `model` in its record, the first choice's id when the approval
names none ([D79](decisions.md#d79--a-flow-offers-models-and-the-approval-picks-one)).

Review's select sets the draft's `model` as the draft's file does, saved with the sheet and checked against the
flow's choices; approving a revision under another model is a change, not a repeat. The large view reads the
render's own `model` back from its record, and names it by the flow's label where the flow still offers the id.

An approval carries `renders`, a count and seeds set in Review's ④, and
`render <runs>…` with no request renders what each approval lacks of its count,
its listed seeds first, leaving out each unapproved flow by name — many collections
in one session, on one pod, in the order named. Each render
records its `duration` and the card it ran on, and the next session's limit is
estimated from the durations, each image at no less than the configured time
per image
([D26](decisions.md#d26--renders-run-on-a-rented-gpu)). The app's Render runs the
same verb as a job, quoted first. The verb keeps the session's record beside each
collection's log, `<collection>/sessions/<id>.json`, one id across them, and the app's drawer reads each. The initial record is published
exclusively, so an occupied id refuses without replacing history. The render process holds `<id>.lock` until it
exits; the app reads these locks across the library every two seconds, so a terminal render stays live as well:


```
dialog: quote ─▶ confirm ─▶ gpunit volume up ─▶ render --limit … --session <id> --progress json
          ─▶ gpunit volume down, unless kept ─▶ the render drawer ─▶ the hub
```

A render whose approval's choice names a Civitai file adds two steps to the session, and a queue naming none adds
neither ([D80](decisions.md#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)):

```
  free pass ─▶ key ─▶ ask Civitai for each file's link ─▶ rent ─▶ endpoint answers ─▶ land each file ─▶ first render
  this machine, free: a refusal costs nothing          the pod, over the session's SSH: a digest mismatch ends it
```

The key is `CIVITAI_API_KEY` of `.env`, read here and kept here: a missing key or a withdrawn file refuses before a pod
exists. The links and each file's digest go over the session's SSH on standard input, and the pod keeps a file only
under its digest, skipping one it holds. The quote's boot and the session's limit carry the landing, `style_models_s`
of `config/render.json`.

`caption` and `tag` reach a model too, but a local one: Ollama over HTTP to this
machine. It costs a warm model and no money.
