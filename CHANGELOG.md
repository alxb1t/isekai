# Changelog

Notable changes, per [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0/).

A version's heading is its tag and date, `## [0.60.1] - 2026-11-01`; each from `0.7.0` through `0.60.0` also
names its change. A bullet is one change an operator notices, in 1–3 short lines — what changed and why — ending
with its design id, `(0035 D2)`. It holds no figure, file:line reference or pod id; a re-pinned flow's bullet names
its new digest.

## [Unreleased]

## [0.99.1] - 2026-12-29

Gate: local 1m41s · CI 3m34s (build-image at 7cf7fdf) · 0.99.0: local 3m48s · CI not read under mf-ship

- A Civitai file's download on the pod names its client, as this machine's ask does: Civitai's storage refused
  the unnamed request, so `summon-cartoon-ill` and the pixel flow's `core` model ended their session with nothing
  rendered (0217 D1, D2).

## [0.99.0] - 2026-12-23

Gate: local 3m48s · CI not read under mf-ship · 0.98.0: local 1m37s · CI not read under mf-ship

- New `config/civitai_models.json` declares the two Civitai files by destination, digest, size and ids, and a flow's
  files are held to it or to the models manifest, never both (0216 D8, D14, D15, D27).
- A render session whose queued choices name a Civitai file reads `CIVITAI_API_KEY` and asks Civitai for a link to
  each file before anything is rented, refusing with nothing rented when the key or a link is lacking; gpunit is
  handed no Civitai key (0216 D6, D9, D16, D19, D20, D21).
- The session lands those files before the first render, by a stdlib script and their links over its SSH, kept by
  digest: a failed transfer gets three tries, a mismatch ends the landing at once; the estimate adds
  `style_models_s`, and the app needs the key (0216 D7, D17, D22).
- `summon-pixel-ill` re-pinned at `cbed9b4a0f0d77fb867e75ca23c8b4e7b443f451c413eeef2e5b4ea1ea50fa7d`: it offers
  New Pixel Core after Nova Pixels; a choice naming no LoRA renders with the loader left out, and a choice's grid
  dials win (0216 D3, D23, D24, D25, D28).
- `summon-cartoon-ill` pinned at `d0e4110dcd608d2d7c26306487a08782d15f1f8f400ad271ae319a979c9431ae`: the vivid
  flow's graph behind a LoRA, one choice, Sakimichan cartoonish, offered in the hub after the pixel flow (0216 D2,
  D26, D28).
- The documents say it: `THREAT_MODEL.md` names the Civitai key and the links, `.env.example` declares the key, and
  decision D80 is new, amending D26, D27, D28, D36 and D79 (0216 D11, D29).

## [0.98.0] - 2026-12-22

Gate: local 1m37s · CI not read under mf-ship · 0.97.0: local 1m41s · CI not read under mf-ship

- A flow may declare the grid roles `grid_down` and `grid_up`, both or neither; a render scales the decode down to the
  canvas over `grid_cell` by `grid_method` and back up, and refuses an uneven cell or an unknown method (0215 D20, D21).
- The models manifest gains the checkpoint `novaPixelsXL_v30.safetensors` with two pinned sources, and
  `config/image.json` follows it; a render's `boot_s` is 600, for the window's longer first boot (0215 D8, D17, D24).
- New flow `summon-pixel-ill` at `a4d05c9e81f8be55640b155bcb3e9bbc405d9ffaaa27413b468cbadd052fac00`: the vivid flow
  on the Nova Pixels checkpoint, snapped to a grid, offered in the hub; a checkpoint beyond the base that no flow's
  choice names fails the suite (0215 D15, D16, D22, D23, D25, D28).
- The guide, the README's tree and the data-flow page name `summon-pixel-ill` and the grid roles with their dials
  (0215 D15).

## [0.97.0] - 2026-12-22

Gate: local 1m41s · CI not read under mf-ship · 0.96.0: local 1m58s · CI not read under mf-ship

- The review input and a draft update carry the flow's models and the draft's `model`; the budget counts its words.
  A render's detail names its record's model and label, and another model is a change to a revision (0214 D21-D25).
- Review's ④ opens on a `model` select of the flow's models, saved with the draft once picked; a flow with one model,
  an approved sheet and an id the flow lacks show text (0214 D26, D27).
- The large view's side panel names the render's model under its heading, by label, else id, else no line (0214 D28).
- The design spec's Review and large view, the data-flow page and the README say where the model is picked and read
  (0214 D14).

## [0.96.0] - 2026-12-22

Gate: local 1m58s · CI not read under mf-ship · 0.95.0: local 1m37s · CI not read under mf-ship

- BREAKING: the flow manifest is format 6, with the required keys `model_choices`, the models a flow offers, its
  default first, and `draft`, the rules a draft starts by. A choice or a rule that cannot resolve is refused at load
  (0213 D3, D20, D21, D22).
- The shipped flows each offer one plain choice, `wai-v17`, and no draft rules; their manifests alone moved, and each
  builds the graph it built (0213 D4).
- Re-pinned: `conjure-anime-wai` at `c84947f7cd9d566fc2c15aa67842697964c107b296bc5249dc494648a80db0f6`,
  `control-anime-wai` at `f4c0fb4ce012abee42e9b9d04e390ce5788cbb37ca15c239fa599ad8aaa35357` (0213 D4).
- Re-pinned: `summon-anime-wai` at `75edd28673410e3eb74ed51a38ccfc8e8eb24bf2e07c20b8404f6438795dfa96`,
  `summon-flat-anime-wai` at `c022915903ac30098e6d84bf6e132a704a0e63b7079012d45dbdcb0f90bb60fd` (0213 D4).
- Re-pinned: `summon-semireal-anime-wai` at `933091d7963953a7279d2dc38a931dd32925f45471018fa8b96e63c96fbd90dd`,
  `summon-vivid-anime-wai` at `80dd8a6cdf6d34832c6db4fa431bd441f1a1742409fbd39e5783d094b6f49cc3` (0213 D4).
- A draft and its approval carry an optional `model`, one of the flow's choices; a re-opened draft and a revision
  keep it, a draft or copy from another flow drops it, and an id the flow does not offer is refused (0213 D5, D23).
- A draft first written from a sheet, or from another flow's approval, starts by the flow's `draft` rules: replace,
  then add, then drop (0213 D6, D22).
- A render applies the choice its approval names, or the first: its checkpoint, LoRA, words and dials over the
  flow's. An id the flow does not offer is refused before anything is submitted, and the render's record names the
  choice as `model` (0213 D7, D23, D24).
- The models manifest and its deriver gain the two gothic LoRAs, each with two pinned sources, and the fetcher
  classifies `LoraLoader`; the image record is re-derived, and the image's rebuild is still to come (0213 D8, D9).
- New flow `summon-gothic-ill` at `834ff82a1581411ade17a03f096e8066b1f975b1c238820e2f722f7704de293e`: the semireal
  flow's graph behind a LoRA, `moriimee` or `sinozick`, with a gothic wardrobe in its draft; offered in the hub
  (0213 D10, D11, D13).
- The card 0000·U1 is paid: `AGENTS.md` and the two metric scripts name `.factory/`, the backlog metric counts every
  card file under `.factory/debt/`, the metrics records name no folder, and `.gitignore` drops `.minions/` (0213 D25).
- The decisions say so: D79 is new, and D8, D12, D14, D15 and D29 are amended; the pins page counts a model added to a
  flow as a re-pin, and the guide, the data-flow page and the README name the gothic flow and where the model is read
  (0213 D12).

## [0.95.0] - 2026-12-17

Gate: local 1m37s · CI not read under mf-ship · 0.94.0: local 1m34s · CI not read under mf-ship

- A video has a length: `isekai video --seconds` takes 2 to 10 whole seconds, a loop at most 5, and the record holds
  them, a record with none reading as 5. `--again` keeps the length, the offer carries it and its bounds (0212 D1).
- A pass's length is set in the pinned graph by role, `loop`, `kept` and a ring's `unseamed` (0212 D2, D3).
- Both recipes are re-pinned, their manifests alone changed, so a queued video of either is stale: `loop-wan` at
  `2911bff9bf0216a06f4a008a44a06405ad3a74c81ba3afca47759c5e17420ee5`, `oneway-wan` at
  `3aa1772e55596259d367686603f74eed25a4399ded79de552341a01e4ff45374`.
- A video past 5 s is a chain: each segment starts from the last frame of the one before and is kept as
  `<seed>.video-<k>.raw-<n>.mp4` before it is read, and a stopped session resumes at the first not kept (0212 D4).
- The finish joins a chain's clips, each later one without its first frame, then matches the whole (0212 D5); the
  byte-writer guard names `keep` as the one writer of `isekai/pipeline/video.py` (0212 D9).
- A chain says `segment n/of` on stderr and prints a `segment` line before each segment, and the app's job places the
  running segment of its video (0212 D6). A video is quoted as its segments, a recorded duration taken a segment (0212 D7).
- The make-a-video screen has a seconds field, stepped by `-` and `=` within the offer's bounds and held to a loop's
  most for a loop motion; the queue sends it and the shape line reads fps × seconds. The offer holds no frame count, and
  a chain's drawer tile reads `running n/m` (0212 D6, D8).
- The documents say it: D78 names a video's length and each segment's `raw-<n>` clip, J10 shows the seconds field and
  `running 2/2`, and the READMEs and `docs/` name the chain, the join and both recipes' roles (0212 D1, D4, D5, D8).

## [0.94.0] - 2026-12-17

Gate: local 1m34s · CI not read under mf-ship · 0.93.0: local 1m43s · CI not read under mf-ship

- A new video recipe, `oneway-wan`, starts at the still and ends where its motion does, with motions of its own, so a
  clip may end in a new pose. Its digest is `73310ce7938574712b7b4bdc8de68a3db59d4d296555e4afd8db880e1bda7875`
  (0211 D6, D7, D8).
- The motion picks a video's recipe, so a one-way motion is requested under `oneway-wan` and anything else under
  `loop-wan`. `--recipe` names one for a prompt of one's own, refused beside another recipe's motion. The offer names
  each motion's recipe (0211 D14, D19, D20, D21).
- A one-way clip takes the still's colours and is not faded, while a loop's end still fades into its start: the recipe on
  the video's record decides (0211 D7, D22).
- The make-a-video screen shows its motions in a *loop* group and a *one-way* group, so a person sees which kind of
  clip they queue; `j` and `k` walk from one group into the other (0211 D1, D23).
- The decisions, the design spec and the operator's pages say that the motion picks a video's recipe and that a one-way
  clip is not faded, so they match the code (0211 D1, D7, D14).

## [0.93.0] - 2026-12-17

Gate: local 1m43s · CI not read under mf-ship · 0.92.0: local 1m34s · CI not read under mf-ship

- `render --videos --progress json` reports the models landing as a step of its own and names each video's number; a
  video left unmade gets a line saying why, so whoever watches does not take it for running (0210 D17, D18).
- The app holds a third job slot, the video session's: `render --videos` as its child, between the video project's
  `volume up` and `volume down`, with none when every paid clip is on disk; its lines move each video, and Stop and a
  stopping server treat it as a render (0210 D19, D21, D22).
- `⇧V` on the hub opens the video dialog: the queued videos by collection, each taken out by `×` or `⌫`, quoted by
  the verb's own checks and price; `⌘↵` starts the session in the video slot (0210 D20, D22).
- The session drawer draws a video session too: its steps, a tile per video, made, running, failed with the CLI's words
  or queued again after a stop, and a made one's player on `↵`. `⌃;` opens on the session shown last, and `⇧G` and `⇧V`
  switch while both run (0210 D24).
- Every screen shows a clock for each running session, the job strip reads the video job, and the hub's bar holds the
  queued videos with *Make videos*, or the running session's totals, so a billing session is seen anywhere (0210 D19).
- Billing reads the video project's records too, so a video pod or volume left behind is named in the app and holds
  the video button alone; a volume a session closed is told to the page without asking gpunit (0210 D23).
- The design spec, the decisions, the threat model and the operator's pages say a video session runs from the app, its
  dialog's confirmation spending money, so no page still sends it to the terminal alone (0210 D14).

## [0.92.0] - 2026-12-17

Gate: local 1m34s · CI not read under mf-ship · 0.91.0: local 1m40s · CI not read under mf-ship

- A made video's clip is served whole and by byte range, checked again before a reuse, so a player can seek and
  loop it; a video that is not made, or whose clip is gone, is refused (0209 D17).
- Every video's row but a damaged one opens its view. A made video's plays there, muted and looped, `space` pausing
  it and *reduce motion* opening it paused; the record adds its time and marks an edited prompt (0209 D18, D19).
- A made, failed or missing video is deleted from its view after asking, and a failed one is queued again there, so
  neither needs the terminal; a gone clip reads `missing`, and *Delete this render?* names what goes (0209 D20–D23).
- A made, failed or missing video offers *Make another* (`⇧V`), which opens the make-a-video screen holding its motion
  and any edited prompt, so a nearly right clip is remade by changing one thing; *Back* returns to it (0209 D24).
- Compare sets a video beside an image or a video: the pick holds each made video, `⇧C` opens it on a made video's view
  too, and two videos start and loop together, `space` pausing both, so clips are judged side by side (0209 D25, D26).
- The design spec, the decisions and the operator's pages say what the app does with a finished video, so none of them
  still says the app plays no clip (0209 D4).

## [0.91.0] - 2026-12-17

Gate: local 1m40s · CI not read under mf-ship · 0.90.0: local 1m18s · CI not read under mf-ship

- A video's offer composes each motion's prompt from the approved sheet, in its own field order and with no model
  call; the motions, `videos/loop-wan/motions.json`, are outside the recipe's digest, so a retuned one makes no
  queued video stale (0208 D2, D17, D19, D27).
- The app's server queues a video and takes a queued one back by running the CLI's own verb as a child; a made or
  failed video, or one whose paid clip waits, is refused, naming what to run (0208 D20, D22).
- *Make a video* (`⇧V`) on a render or a baked bake opens a screen to choose a motion, word its
  prompt, draw a seed and queue it free; leaving with an edited prompt asks first (0208 D21, D23).
- A render's chain lists its videos, walked by `j` `k`, and *Queue* opens the queued one's view, where
  *Take back* deletes it free, so a queued video is seen and undone without the terminal (0208 D8, D22, D24).
- A render's tile on the Hub and in the cell modal counts its videos, and `isekai show` lists each under its seed;
  a request whose image is deleted as its record lands is refused and leaves no record (0208 D7, D25, D26).
- The app's design spec, the decisions and the operator's pages say how a video is queued and taken back from the app,
  and that `motions.json` is outside the recipe's digest, so the pages match what ships (0208 D4, D17).

## [0.90.0] - 2026-12-17

Gate: local 1m18s · CI not read under mf-ship · 0.89.0: local 1m16s · CI not read under mf-ship

- The Mac's `ffmpeg` reads a clip as an MP4 file alone and writes a video whole, refusing one missing or without `libx264`; a video's finish takes it to the still's colours and closes its loop (0207 D3, D4, D17).
- A video session has a pod, a volume and a port of its own, `video/gpunit.toml`, and lands the video's models over SSH with the image's own fetcher, so no image rebuild; `render.py`'s runs-root checks and pod block are shared with it (0207 D2, D7, D8, D16, D21).
- A video session makes each queued video on its pod: the pod's clip is kept as the raw file first, then finished on the Mac and recorded made; one the endpoint fails is recorded failed with its reason (0207 D10, D11, D18).
- `isekai render --videos <runs>…` makes the queued videos alone, quoting its limit and price from them; a clip left on disk is finished free first, and a stale record, a busy port or a wrong `--without` refuses before anything is rented (0207 D1, D12, D19, D20, D22).
- A video session holds its runs roots, so a delete that takes a video and an approval's cancel refuse beside it, in the terminal and the app; its records go to `<collection>/video-sessions/` (0207 D13, D23).
- The decisions, the threat model and the operator's pages say how `render --videos` rents, what bounds it and how its pod and volume are closed, so a queued video has a documented way to be made (0207 D1, D12).

## [0.89.0] - 2026-12-16

Gate: local 1m16s · CI not read under mf-ship · 0.88.15: local 1m11s · CI 2m0s (ci at 103b23d)

- A video recipe, `videos/loop-wan`, pinned at `ced7a9f32ec24c857a565ad9d19358838feb949d3a205f852950de864c875b5d`, so what shapes a paid clip reads back; its models are declared in `config/video_models.json`, derived by `make drift`, at no image rebuild (0206 D2, D19).
- A video has its file names beside its render and a versioned record, and `show` reads them, so a video's files are part of its run (0206 D6, D16).
- `isekai video` requests a video of a render or an edit's image, free and local, refusing one that would waste a paid clip; `--again` queues a failed video. It waits for a video session, which this build lacks (0206 D5, D10, D18).
- `isekai discard` takes a video's path, and a deleted render or edit takes the videos made from it, in the terminal and the app, so no delete leaves a likeness behind (0206 D6, D20).
- The documents say how to make a video and delete it, that it waits for a video session, and which modules and pins hold it; the choice in force is recorded as D78 (0206 D9).

## [0.88.15] - 2026-12-05

Gate: local 1m11s · CI 2m0s (ci at 103b23d) · 0.88.14: local 1m11s · CI not read under mf-ship

- The image project drops ComfyUI's workflow templates, which a headless pod never serves, and declares the dependency groups `cuda-a`, `cuda-b`, `cuda-c` and `torch`, derived from the deriver's `GROUPS`; `image/uv.lock` and `config/image.json`'s `files` follow (0205 D2, D3).
- The image installs each dependency group in a layer of its own, then the rest, with no uv cache in any layer, so a cold host pulls the environment in parallel and a dropped pull costs one layer; the gate holds the layers to the deriver's groups (0205 D1, D4, D6).
- The image boots gpunit's `boot.py` under `python3`, at a gpunit tag pinned on its own, in place of a `boot.sh` gpunit no longer ships (0205 D5).

## [0.88.14] - 2026-11-22

Gate: local 1m11s · CI not read under mf-ship · 0.88.13: local 1m13s · CI not read under mf-ship

- The group of `interface/render.py` that parses a render's requests and builds its `generate` and `edit` argv moves to `interface/requests.py`, unchanged; `render.py` imports each name it reads and binds `without_flags` back for `ui/jobs.py` (0204 D1, D2).
- `render.py` leaves the long files, `_asked`'s wide row is re-keyed, the standing mutants `CL-4a` and `CL-4b` name the new path, and the *Imported by* tables list the module (0204 D5, D6).
- `_asked`'s `generate` and `Record.__init__`'s `planned`, `others` and `order` are keyword-only, so both wide rows leave `tests/test_ratchets.py`; `_session`'s two calls pass them by keyword (0204 D3).
- `docs/principles.md` names `_session` and `_rendered` under *Free work first* with the reason each keeps its row, and the interface README and `isekai/README.md` list `requests.py` (0204 D4).

## [0.88.13] - 2026-11-22

Gate: local 1m13s · CI not read under mf-ship · 0.88.12: local 1m13s · CI not read under mf-ship

- The import's browser test presses `⇧A` again when no file dialog opens, so a dropped press no longer fails it; its last wait is the one it had (0202 D1).

## [0.88.12] - 2026-11-22

Gate: local 1m13s · CI not read under mf-ship · 0.88.11: local 1m16s · CI not read under mf-ship

- `load_vocabulary` refuses a label index whose bytes differ from its pin, naming the file, both digests and the fetch, in `tagger_for`'s words, instead of ending the verb in a `DigestMismatch` traceback (0203 D1).
- `tests/test_vocabulary_manifest.py` holds it with a case that fails before the fix; the docstring's reason for the lazy import of `provision` is corrected (0203 D3).
- `docs/principles.md` names an altered vocabulary among `load_vocabulary`'s refusals in *Known breaks* of *Only a front end composes* (0203 D1).

## [0.88.11] - 2026-11-22

Gate: local 1m16s · CI not read under mf-ship · 0.88.10: local 1m18s · CI not read under mf-ship

- `tests/test_run_directory.py` holds the keys of `_KINDS`, `STAGES`, `_WRITES`, `PREPARE`, `REACHED` and `_BUILDERS` to the stage record by one guard, and its twin names a table with a key the record lacks (0201 D1).
- `_KINDS` of `isekai/interface/ui/library.py` reads its folders from the stage record through `_WORDS`, which keeps the written words, and a case holds each stage folder's word for Home's row (0201 D2, D6).
- `producers.py` holds `PREPARE`, Prepare's order, and `tagged_runs`, its tag rule; `plan` and `run_prepare` read both, held by cases written first, and no printed line moves (0201 D3, D4, D5, D6).
- `docs/decisions.md` D73 names `PREPARE`, `tagged_runs` and the guard, accepts the tables that stay written, and adds `0201`; the foundation README's `producers.py` row names both (0201 D8).

## [0.88.10] - 2026-11-21

Gate: local 1m18s · CI not read under mf-ship · 0.88.9: local 1m17s · CI not read under mf-ship

- `isekai/interface/ui/uploads.py` holds a copy of `Reader` and `Imports` that reads the stage as `importing.<name>`, and `importing.py` makes `refuse_name` and `CLAIM` public for it; the old classes stay until the delete (0200 D1, D2, D4).
- `create_app` builds `uploads.Imports`, `Surface` types it, the tests of the import file and the API read `Reader`, `Imports` and `tempfile` through `uploads`, and the standing mutants `PA-14` and `PA-15` replay on `uploads.py` (0200 D3, D4, D6).
- `importing.py` loses `Reader`, `Imports` and the imports only they read, so the stage holds the stage alone and its row leaves the ratchet's long files (0200 D4, D5).
- The pipeline, interface and app READMEs and `docs/modules.md` name `interface/ui/uploads.py` as the upload session's home (0200 D4, D7).

## [0.88.9] - 2026-11-21

Gate: local 1m17s · CI not read under mf-ship · 0.88.8: local 1m19s · CI not read under mf-ship

- `isekai/pipeline/review/approval.py` holds `approve` and its helpers, with the warning block in `_window_warnings`; `DISCARD` moves to `records.py` and the front door binds `approve` back (0199 D1, D2, D3, D5, D7).
- The front door's long-file row and `approve`'s long-function row leave the ratchets, and `PB-2` is found in `approval.py` (0199 D8, D9).
- `isekai/pipeline/review/drafts.py` holds `review`, `revise`, `draft_from` and the refusals they share, which the front door binds back; `PB-5` and the byte-writer key follow it (0199 D1, D2, D3, D7, D9).
- `draft_across` takes `seed` after a bare `*`, so its row leaves the wide functions of the ratchets (0199 D6).
- `isekai/pipeline/review/cancelling.py` holds `Cancelled`, `discard`, `cancellable`, `cancel` and their helpers, which the front door binds back; the front door defines `state` and `Status` alone, and `PB-14` is found in the new module (0199 D1, D2, D3, D7, D9).
- D77 names the front door, the three parts and what a part may import, and the pipeline README names each module of `review/`; every name D7 lists imports from the front door and the standing mutants replay with no survivor (0199 D10).

## [0.88.8] - 2026-11-21

Gate: local 1m19s · CI not read under mf-ship · 0.88.7: local 1m14s · CI not read under mf-ship

- `isekai/pipeline/review.py` is `isekai/pipeline/review/__init__.py`, the front door of the stage; the ratchet rows, the byte-writer row, the standing mutants and the READMEs name the package, and no moved line changes (0198 D1, D8).
- `isekai/pipeline/review/budget.py` holds `ENCODER_WINDOW`, `estimate_tokens`, `TokenBudget` and `token_budget`, which the front door binds back; `PB-1a` and `PB-1b` are found in it (0198 D3, D7, D8).
- `isekai/pipeline/review/records.py` holds the draft's reads and writes, `_publish` and the shared helpers; `_write_draft` takes `renders`, `version` and `image` by keyword, and the tests that patch `create` and `write` patch `records.py` (0198 D2, D4, D5, D7).
- Docs `D77` records the package, its front door and where a patch goes, and the pipeline README names `review/`'s modules and that a stage may be a package (0198 D9).

## [0.88.7] - 2026-11-21

Gate: local 1m14s · CI not read under mf-ship · 0.88.6: local 1m18s · CI not read under mf-ship

- `isekai/interface/plan.py` holds the timing, the estimate and the edit queue's reading; `render.py` binds each name back and keeps `HOLD_SECONDS`, and `RE-1` is found in `plan.py` (0197 D1, D2, D4, D5).
- `plan.py` also holds `Line`, `Short`, `short` and `Quote`, and the derived tables of the layer READMEs name it; `quote` and `Record` stay in `render.py`, which binds each name back (0197 D1, D2, D3).
- The interface and boundary READMEs, `isekai/README.md` and `docs/principles.md` name `plan.py` where they named `render.py` for the moved code (0197 D1).

## [0.88.6] - 2026-11-21

Gate: local 1m18s · CI not read under mf-ship · 0.88.5: local 1m19s · CI not read under mf-ship

- `isekai/interface/progress.py` declares the item, step and image lines, their names and `--progress json`, and holds `emit`, `progress_line`, `Steps` and `_Images`, bound back in `render.py`; every byte is equal, and cases hold two `Steps` branches a mutation run found unread (0196 D1, D2, D3).
- `Reporter.item` writes through `emit`; the verbs, the session's argv and the argument functions name their stages, states and `--progress json` from `progress.py`; every printed byte is equal (0196 D4, D5, D6).
- `jobs.py` takes `PREPARE` from `progress.py` and reads each line's state, step, image keys and `--progress json` by its declared names in `_Job.complete`, `_render_child` and both commands; every byte is equal (0196 D5, D6).
- Docs `D76` records the declaration, `isekai/interface/README.md`, `isekai/README.md` and `docs/modules.md` name `progress.py`, and a case holds `_Images.write`'s return (0196 D7).

## [0.88.5] - 2026-11-21

Gate: local 1m19s · CI not read under mf-ship · 0.88.4: local 1m18s · CI not read under mf-ship

- `tests/test_progress.py` holds the bytes of each line a child prints, key order and flush included: the sheet's, the item's, the render's and edit's, and the session's step and image lines; no code moves (0195 D1, D2, D3).
- `tests/test_progress.py` reads each line kind back through `progress_line` to the dict that built it, and a render line through `_Images` into the session's image line; no code moves (0195 D4, D5).

## [0.88.4] - 2026-11-21

Gate: local 1m18s · CI not read under mf-ship · 0.88.3: local 1m20s · CI not read under mf-ship

- `isekai/boundary/onnx.py` holds `silence_onnxruntime()` and `cpu_session(runtime, model, options=None)`; cases hold the call, the options before the providers, the return and the switch, and the evaluator's `log_severity_level`, which a mutation run found unread (0194 D1, D2, D5).
- `OnnxSession`, `OnnxPoseFinder`, `OnnxSegmenter` and the evaluator's `_session` open their sessions with `cpu_session`, and `silence_onnxruntime` is imported from `onnx.py`; every printed byte and recorded call is equal, and the mutation run over `onnx.py` finds no survivor (0194 D3, D4, D5).
- The boundary README's note on the telemetry switch names `onnx.py` and says "for every session", `docs/modules.md` names `onnx` where it named `wd14`'s switch, and the standing mutants replay with no survivor (0194 D6).

## [0.88.3] - 2026-11-21

Gate: local 1m20s · CI not read under mf-ship · 0.88.2: local 1m18s · CI not read under mf-ship

- `isekai/foundation/command.py` holds `ENTRY` and `command(verb, *words)`, which `run.py` re-exports; cases hold the join and `migrate_command`'s default-root text, which a mutation run found unread (0193 D1, D6).
- `stage_command`, `migrate_command`, `_draft_command`, `_named_a_flow` and the parser's `prog` build from `command` and `ENTRY`; every printed byte is equal, and the mutation run over each finds no survivor (0193 D2, D6).
- The refusals and messages that spelt the entry by hand call `command`, each keeping its quoting and any `uv run` prefix; every printed byte is equal (0193 D3).
- A guard in `tests/test_run_directory.py` fails on a string of `isekai/` outside `command.py` that spells the entry, and a twin on a small tree shows it can; docstrings, comments and `python -m isekai.boundary.…` pass (0193 D5).
- D75 names `command.py` as the one home of the entry, D62's siblings list gains it, and the standing mutants replay with no survivor (0193 D6, D7).

## [0.88.2] - 2026-11-21

Gate: local 1m18s · CI not read under mf-ship · 0.88.1: local 2m42s · CI not read under mf-ship

- The tagger, the vocabulary, the pose finder and the segmenter take `manifest=`, defaulting to the tracked path; no test patches a manifest path, and `BD-1` and `BD-10b` are re-pointed (0192 D1, D3, D6).
- `unpack.main` takes `fetcher=`, defaulting to `HuggingFaceFetcher`, and a case holds the default; no test patches `unpack`, so its row leaves `PATCHED_MODULES` and `PATCHED_ROWS` is 17 (0192 D2, D4, D7).
- The *Known breaks* of *A component is a contract* names each module `PATCHED_MODULES` still lists, with its reason (0192 D5).

## [0.88.1] - 2026-11-21

Gate: local 2m42s · CI not read under mf-ship · 0.88.0: local 1m59s · CI not read under mf-ship

- The proposer's cache is `Proposers`, with its two openers as keywords and one default, `PROPOSERS`; `proposer_for` reads it, the module global goes, and each proposer case passes a cache of its own (0191 D1, D5).
- `trackable`, `destination` and the evaluators' `main`s take `repository` and `data_root` keywords defaulting to the run roots; the two refusal cases pass tmp roots and patch nothing (0191 D2, D5).
- `tagger_for` takes `open_session`, `reader_for` and `hosted_tagger_for` take `config`; no test patches the wiring, so its row leaves `PATCHED_MODULES` and `PATCHED_ROWS` is 18 (0191 D3, D4).

## [0.88.0] - 2026-11-21

Gate: local 1m59s · CI not read under mf-ship · 0.87.45: local 1m19s · CI not read under mf-ship

- `render_running` of `isekai/foundation/library.py` asks the folder beside the run's runs root, a collection's or not, so `isekai discard` of a render and of an edit refuses beside any render session; cases of the rule, the render's discard and the edit's hold it (0190 D1, D5).
- `isekai approve --cancel` refuses a run whose runs root a render session holds, as the app's cancel does, and answers each run on its own; a case of `tests/test_pipeline_cli.py` holds it (0190 D2, D5).
- `delete_render` and `delete_edit` name each thumbnail with the new `named_thumbnail` before any file goes, drop them, delete the files, then unlink any named thumbnail a request rebuilt in between; a case holds both owners (0190 D3, D5; card 0181·S1).
- D74 records the terminal's guards; D72 names the second drop and the verbs' guards, D68 names `named_thumbnail`, and the foundation and interface READMEs, `README.md` and `docs/edit-tattoo.md` say a render session holds the runs root (0190 D6).

## [0.87.45] - 2026-11-21

Gate: local 1m19s · CI not read under mf-ship · 0.87.44: local 1m20s · CI not read under mf-ship

- The hub cell's track is held by vitest cases before it moves: `SEGMENTS`, `DONE`, `RUNNING`, `wordOf` and `segmentClass` give the words and classes they gave, a stage the table lacks and `toString` among them (0189 D3).
- `RUNNING` of `ui/src/cells.ts` is keyed by `PrepareVerb`, the union of `tag`, `caption` and `sheet`, and `wordOf` and `segmentClass` narrow the store's `string` by one guard, `isPrepareVerb`; the cases pass untouched and `Hub.vue` is unchanged (0189 D1, D2).

## [0.87.44] - 2026-11-21

Gate: local 1m20s · CI not read under mf-ship · 0.87.43: local 1m13s · CI not read under mf-ship

- The whole refusal of `caption`, `wd14`, `tags` and `sheet` is held by a case of its stage's test file, and the mutation runs over each stage's sequence and over `refusal_for` leave no survivor, so the shared function that follows can be proved byte-equal (0188 D6).
- `attempt` in `isekai/foundation/run.py` owns the budget's check, the optional open step, the work, the failure's record and the refusal, and `producer_for` of `producers.py` finds a stage's row by its key; cases hold both, and no stage calls them yet (0188 D1–D3).
- `caption`, `wd14`, `tags` and `sheet` call `attempt` in place of their own budget check, record and refusal, the open steps of `caption` and `wd14` going through `opening`; `VERB` of `tagging.py` goes, and every refusal stays byte-equal (0188 D1, D2, D7).
- `refusal_for` takes the stage's `key` and a keyword `noun`, and reads the folder, the verb and the budget from the row `producer_for` finds; its row leaves the wide-function ratchet and `WIDE_ROWS` is 12 (0188 D3, D4).
- The mutation runs over `attempt` and `refusal_for` leave no survivor and the replay of `tests/mutants.json` holds; D73 names `attempt` and `producer_for`, accepts the paid stages' own sequences, and the foundation README names both (0188 D6, D8).

## [0.87.43] - 2026-11-21

Gate: local 1m13s · CI not read under mf-ship · 0.87.42: local 1m27s · CI not read under mf-ship

- The lines the runner move carries are pinned before they move: the mutation run over `_existing_run` and over `_seam` to `_assign_one` leaves one survivor, the "not assigned" line of `_assign`, which a case in `tests/test_pipeline_cli.py` kills (0187 D6).
- The runner moves, text for text, from `cli.py` to `isekai/interface/verbs/runner.py`; `cli.py` reads `_per_item` through `isekai.interface.verbs`, `PB-2b` is re-pointed to the new file, and the *Imported by* tables are derived again (0187 D1, D2, D5–D7).
- `prepare` binds its own run: `run_prepare` reads `_per_item` from `verbs/runner.py`, drops its `per_item` parameter and `PerItem`, and is the run of `PREPARE_ROW`; `cli.py`'s `_prepare` goes and `run_prepare` leaves the front door (0187 D3).
- The mutation run over `verbs/runner.py` leaves no survivor and the replay of `tests/mutants.json` holds; D58 accepts the runs of `render` and `migrate` alone, and the READMEs and `cli.py`'s docstring name the runner (0187 D4, D6, D7).

## [0.87.42] - 2026-11-21

Gate: local 1m27s · CI not read under mf-ship · 0.87.41: local 1m40s · CI not read under mf-ship

- `_per_item` is pinned before it is cut: cases reach the table's miss and its place in the order, and each survivor of the mutation run over its lines is killed by a case that asserts the exact lines it prints (0186 D3, D8).
- `_per_item` is cut in `cli.py` into `_Item`, a builder for each stage verb, the table `_BUILDERS` and the runner `_run_item`; its two ratchet rows go, `FUNCTION_ROWS` is 6, and `PB-2b` finds `definition=flow,` (0186 D1–D8).
- The mutation run over the new code, from `_Item` to the line before `_assign`, leaves no survivor, and the replay of `tests/mutants.json` holds (0186 D8).

## [0.87.41] - 2026-11-21

Gate: local 1m40s · CI not read under mf-ship · 0.87.40: local 1m47s · CI not read under mf-ship

- `ensure_built` takes the binary and the timeout as keyword parameters defaulting to `BINARY` and `BUILD_TIMEOUT`; the build test passes its stand-in `npm` and ceiling, and the row of `isekai.interface.ui.bundle` leaves `PATCHED_MODULES`, so `PATCHED_ROWS` is 20 (0185 D1, D3).
- `serve` takes `root`, `ensure_built` and `run` as keyword parameters defaulting to what the product uses; the serve test passes its stand-ins, and the row of `isekai.interface.ui.app` leaves `PATCHED_MODULES`, so `PATCHED_ROWS` is 19 (0185 D2, D3).
- D61 says `serve` and the bundle's build take what a test replaces as parameters, its *Accepts* is closed, and `0185` joins its *Made by* (0185 D4, D3).

## [0.87.40] - 2026-11-21

Gate: local 1m47s · CI not read under mf-ship · 0.87.39: local 1m21s · CI not read under mf-ship

- `evaluation.__main__.main` takes the embedder as a keyword parameter defaulting to `_embedder`; the tests that patched it pass a fake, and the row of `evaluation.__main__` leaves `PATCHED_MODULES` (0184 D1, D3).
- `evaluation.recall.main` takes the reader as a keyword parameter defaulting to `_reader`; `_run` of the recall tests passes a fake, and the row of `evaluation.recall` leaves `PATCHED_MODULES` (0184 D1, D3).
- `evaluation.__main__._embedder` takes the manifest as a keyword parameter, read through `load_eval_manifest()` when `None`; the shared-pin tests pass it, and the row of `evaluation.eval_models` leaves `PATCHED_MODULES` (0184 D2, D3).

## [0.87.39] - 2026-11-21

Gate: local 1m21s · CI not read under mf-ship · 0.87.38: local 1m20s · CI not read under mf-ship

- `tests/test_run_directory.py` holds the stage tables by their literal values and order before they move, and `tools.mutate` ran over `_spent`, `exhausted` and `check_budget` with no survivor (0183 D4, D5).
- `isekai/foundation/producers.py` declares each stage as a frozen `Producer` in `PRODUCERS`, and `run.py` re-exports both. Two cases hold the rows and the tables read from them (0183 D1, D2, D4, D7).
- `BUDGETS`, `DESCRIPTION`, `PHOTOGRAPH_VERBS` and the stage folders' words are read from `PRODUCERS`, equal in value and order; `FN-1` is anchored on the wd14 row, and `tools.mutate` leaves no survivor (0183 D3, D5, D6).
- D73 records the stage record; D21 and D62 name it, and the foundation README, `docs/principles.md` and `ARCHITECTURE.md` say the foundation holds it (0183 D8).

## [0.87.38] - 2026-11-21

Gate: local 1m20s · CI not read under mf-ship · 0.87.37: local 1m28s · CI not read under mf-ship

- `collection_held` joins `isekai/foundation/library.py`: a collection is held while any of its session records' locks is held, a record that does not read included. `render_running` calls it, and a case holds the rule (0182 D1, D4).
- The page's delete, its cancel and the review payload's `cancel` now refuse while a session of any process holds the collection, not only this server's render slot: `Surface.rendering` asks `collection_held` too. Cases hold the delete, the sheet's reason and the cancel (0182 D2, D3, D4).
- D72's *Accepts* line, the foundation README's `library.py` row and the UI README's delete bullet say the app's guard asks the slot or the held collection; the stale *Known breaks* clause leaves the `0.87.37` notes (0182 D5).

## [0.87.37] - 2026-11-21

Gate: local 1m28s · CI not read under mf-ship · 0.87.36: local 1m15s · CI not read under mf-ship

- `tools.mutate` ran over `discard_render`, `discard_edit`, `_holds_render` and `withdraw` before they move; two cases in `tests/test_review.py` kill the survivors of `withdraw`, a failure-only group gone from disk and a nested folder under a flow's own folder (0181 D5).
- `discard_render`, `withdraw`, `_holds_render` and `discard_edit` move unchanged into `isekai/foundation/discard.py`, each bound back at the stage that held it, so no importer and no test changes (0181 D1).
- `delete_render` and `delete_edit` of `isekai/foundation/discard.py` drop each image's thumbnail, delete the files, then, for a render, the approval, and return `Deleted`; `_chain` serves `discard_edit`. Cases hold the order and the refusal (0181 D2, D3, D6).
- `isekai discard` calls the owner: a render's discard drops its edits' thumbnails, and an edit's drops its own and its chain's (0181 D4, D6).
- The page's render delete calls `delete_render` under the draft lock and drops its own loop; a case holds that the verb and the route leave one cache (0181 D4, D6).
- D72 records the delete's owner, D4 and D69 name it; the module, data-flow and README texts and the docstring of `ui/app.py` say so. The standing mutants replay clean (0181 D7).
- The *Known breaks* bullet of the state principle in `docs/principles.md` is back, naming `isekai/foundation/discard.py`'s `discard_render`, `discard_edit` and `withdraw`: the move did not end the delete's one break of "never changed" (0181 D7).

## [0.87.36] - 2026-11-21

Gate: local 1m15s · CI not read under mf-ship · 0.87.35: local 1m13s · CI not read under mf-ship

- `stat_key`, `file_digest` and `thumbnail_of` join `isekai/foundation/library.py`; `ui/library.py` re-binds the first two and `thumbnail` calls the third. Cases hold the path and the digest, and its long-file row goes (0180 D1, D2, D5, D6).
- `drop_thumbnails` joins `isekai/foundation/library.py` and takes its path from `thumbnail_of`; `ui/library.py` re-binds it, `ui/__init__.py` loses its wrapper, and the `discard` verb imports it from the foundation (0180 D3, D4).
- D68 names `stat_key`, `file_digest`, `thumbnail_of` and `drop_thumbnails`, `isekai/foundation/README.md` and `isekai/interface/README.md` follow (0180 D7).

## [0.87.35] - 2026-11-21

Gate: local 1m13s · CI not read under mf-ship · 0.87.34: local 1m14s · CI not read under mf-ship

- `EDIT_SUFFIXES` in `isekai/foundation/layout.py` lists an edit's suffixes in delete order; `is_edit_file`, `edit_numbers` and `delete_edits` read it, and `_ready` in `isekai/pipeline/edit.py` names the composite by `EDIT_COMPOSITE` (0179 D1, D2).
- `DRAFT` moves to `isekai/foundation/names.py`, and `current_draft` and `source_copy` to `isekai/foundation/layout.py`; `isekai/foundation/run.py` re-exports them and `isekai/pipeline/review.py` imports them from it. `tests/test_run_directory.py` holds a case for each (0179 D3, D5).
- `isekai/interface/render.py`, `isekai/interface/ui/surface.py`, `isekai/interface/ui/library.py` and `isekai/interface/ui/routes/reviewing.py` read `current_draft` and `source_copy` from `isekai.foundation.run`; `render.py` and `ui/surface.py` no longer import the review stage (0179 D4).
- D69 names `current_draft`, `source_copy` and `DRAFT` and their homes in the foundation, and `isekai/foundation/README.md`'s `layout.py` and `names.py` rows say so (0179 D6).

## [0.87.34] - 2026-11-21

Gate: local 1m14s · CI not read under mf-ship · 0.87.33: local 1m13s · CI not read under mf-ship

- `kinds_without_golden` in `tests/test_artifact_bytes.py` reads each golden's `schema.name`; `test_every_artifact_kind_has_a_golden` fails when a name of `VERSIONS` has none, and `test_the_check_catches_a_kind_with_no_golden` holds the check (0178 D1, D2).

## [0.87.33] - 2026-11-21

Gate: local 1m13s · CI not read under mf-ship · 0.87.32: local 1m16s · CI not read under mf-ship

- `is_rendered` in `isekai/foundation/layout.py` says a seed is rendered when its image is a file in its group, re-exported by `run.py`; a case in `tests/test_generate.py` holds it on each folder (0177 D1).
- `refuse_revision` and `_refuse_unchanged` in `isekai/pipeline/review.py` ask `is_rendered` in place of the record's path: a record with no image is refused, an image with no record is revised; cases in `tests/test_review.py` hold each (0177 D2).
- `drafting_approval` in `isekai/pipeline/review.py` asks `is_rendered`: a draft is written from an image with no record, and a record with no image stays refused; a case in `tests/test_review.py` holds it (0177 D3).
- `copied_renders` and `_first_image` list a group by `rendered_seeds`; `Surface.rendered` and `_revision` ask `is_rendered`; their answers and texts are as before (0177 D4).
- D71 in `docs/decisions.md` records the rule, D69's *Accepts* drops the sites it switched, and `isekai/foundation/README.md` and `layout.py` name it (0177 D7).

## [0.87.32] - 2026-11-21

Gate: local 1m16s · CI not read under mf-ship · 0.87.31: local 1m33s · CI not read under mf-ship

- `rendered_at` returns a `RenderRef` and `edit_at` an `EditRef`, `NamedTuple`s in `isekai/foundation/layout.py` that read by field name and unpack as the tuples did, re-exported by `run.py`; behaviour is as before (0176 D1).
- The sites that indexed, sliced or star-unpacked a ref read `seed`, `k`, `run`, `flow` and `version` by field name; review's `Revision` is `RenderRef`, and the drafts route builds one; behaviour is as before (0176 D2).
- `version_of` in `isekai/foundation/layout.py` reads the version an artifact's name spells, and the sites in `review.py`, `reviewing.py` and `refusal_for` that sliced a name call it; every answer is as before (0176 D3).
- D70 in `docs/decisions.md` records the refs and `version_of`; the `foundation` docstring and README name them (0176 D6).

## [0.87.31] - 2026-11-20

Gate: local 1m33s · CI not read under mf-ship · 0.87.30: local 1m19s · CI not read under mf-ship

- `render_image` and `render_record` in `isekai/foundation/layout.py` name a render's image and record, re-exported by `run.py`; cases in `tests/test_generate.py` hold each and their agreement with the listing; behaviour is as before (0175 D1, D4).
- The paid stage names a render's image and record by `render_image` and `render_record` in `image_of`, `discard_render` and `render`'s loop; `SIDECAR` leaves its imports; behaviour is as before (0175 D2).
- `draft_from` in `review.py`, `_renders` in `compare_view.py`, `evaluation/recall.py` and `evaluation/__main__.py` name a render's image by `render_image`, and the sites outside `review.py` build its group by `group_of`; `OUTPUTS` leaves their imports; behaviour is as before (0175 D2, D3).
- D69 names `render_image` and `render_record`, says the sites that test for a render still name its files by hand, and adds `0175` to *Made by*; the foundation README's row and `layout.py`'s docstring name the builders (0175 D5).

## [0.87.30] - 2026-11-20

Gate: local 1m19s · CI not read under mf-ship · 0.87.29: local 1m21s · CI not read under mf-ship

- `is_render`, `is_sidecar`, `rendered_seeds`, `sidecars` and `render_groups` move from the paid stage to `isekai/foundation/layout.py`, re-exported by `run.py` and still bound in `generate.py`; behaviour is as before (0174 D1, D3, D4).
- `rendered` moves from `interface/run_view.py` to `isekai/foundation/layout.py`; `run_view.py`, `compare_view.py`, `render.py`, `ui/library.py` and the evaluator read the listing from `isekai.foundation.run`, and `generate.py` drops its bind of `sidecars`; behaviour is as before (0174 D1, D4, D5).
- D69 records that a render group's files are listed in `foundation/layout.py` and read from `isekai.foundation.run`, and the foundation README's row and `layout.py`'s docstring say so (0174 D8).

## [0.87.29] - 2026-11-19

Gate: local 1m21s · CI not read under mf-ship · 0.87.28: local 1m21s · CI not read under mf-ship

- `isekai/foundation/library.py` holds the library's folder names and a collection's `root`, `is_collection`, `listed` and `collection`, re-bound in `ui/library.py`, `pipeline/importing.py` and `interface/compare_view.py`; behaviour is as before (0173 D1, D2, D3).
- `UNSUPPORTED`, `record_running`, `running`, `render_running` and `session` move to `isekai/foundation/library.py`, re-bound in `render.py` and `ui/library.py`, which imports no render verb; behaviour is as before (0173 D1, D2, D4).
- D68 records that the library's names and the session's read side are `foundation/library.py`'s, and the interface README and the foundation's role line in `ARCHITECTURE.md` and `docs/principles.md` say so (0173 D8).

## [0.87.28] - 2026-11-19

Gate: local 1m21s · CI not read under mf-ship · 0.87.27: local 1m36s · CI not read under mf-ship

- `listen` and `emit` of `ui/src/stores/live.ts` are typed by the wire's `Events`, so each handler's payload is its kind's type and the stream's casts go; the typecheck holds `KINDS` to `Events`' keys both ways; behaviour is as before (0172 D1, D2, D3).
- D66's *Accepts* says the typecheck holds the page's kinds to `Events`' keys, which a test holds to `EVENTS`', and its *Reopen* clause goes; no decision is added (0172 D6).

## [0.87.27] - 2026-11-19

Gate: local 1m36s · CI not read under mf-ship · 0.87.26: local 1m21s · CI not read under mf-ship

- `ui/src/types.ts` re-exports the library, hub, review and staging types from the derived `ui/src/wire.ts` under the page's names, so those types are the server's declaration and no longer a hand-written copy; behaviour is as before (0171 D1, D2).
- `ui/src/types.ts` re-exports the jobs, quotes, renders, tattoo limits and compare types from `ui/src/wire.ts` too, and `JobSlots` is an alias of the wire's `Job` and `JobsKind`; behaviour is as before (0171 D1, D2).
- `Tattoo`, `Outline`, `Stage1`, `Proposal` and `TattooList` in `ui/src/types.ts` are overlays of the wire's types that narrow a pair to the page's `Point` and `Pair`, and `TattooList`'s `stage1` is required; behaviour is as before (0171 D6).
- `Billing`, `CellEvent`, `SessionRecord` and `RunningSession` in `ui/src/types.ts` are the wire's, `QuoteSource` is `QuotedSource` without `images`, and the cell listener keeps a stage only when set; behaviour is as before (0171 D3, D4, D5, D7).
- `ui/src/types.ts` opens with a header for the page's names, two comments that state a rule of the page moved to `SourcePanel.vue` and `live.ts`, and D67 says the page reads `wire.ts` through `types.ts` (0171 D8, D10).

## [0.87.26] - 2026-11-19

Gate: local 1m21s · CI not read under mf-ship · 0.87.25: local 1m25s · CI not read under mf-ship

- The caption, ink and tattoo config tests each hold the whole unknown-key and missing-key refusal, so the config loaders' messages cannot drift unseen when their shared block moves (0170 D3).
- `read_keyed(path, keys)` in the new `isekai/foundation/config.py` holds the block the config loaders share: read the JSON, refuse a key not read and a key lacking, return the document; no loader calls it yet (0170 D1, D4, D5).
- `load_caption_config`, `load_ink_config` and `load_tattoo_config` call `read_keyed` in place of their own copy of the block, with every message as before; `shared/README.md` names `config` among `ink.py`'s imports (0170 D2, D5).

## [0.87.25] - 2026-11-19

Gate: local 1m25s · CI not read under mf-ship · 0.87.24: local 1m21s · CI not read under mf-ship

- `runs_in` in `isekai/foundation/rundir.py` takes a keyword-only name predicate, `named`, and leaves out a child it rejects before probing its frame, so a folder that is no run is never read; with `named` absent it lists as before (0169 D1, D5, D7).
- `isekai/interface/ui/library.py` passes the library's separator test to `runs_in` as `named`, so an unreadable folder that is no run no longer fails Home, the hub or the run lookup (0169 D2, D4, D5).
- `docs/decisions.md` amends D65's *Why* to say the library passes its separator filter to `runs_in` as `named`, and its *Made by* gains `0169` (0169 D6).

## [0.87.24] - 2026-11-19

Gate: local 1m21s · CI not read under mf-ship · 0.87.23: local 1m14s · CI not read under mf-ship

- `tools/derive_wire.py` reads `shapes.py` and the modules it imports by `ast`, imports no `isekai` module, and refuses a form outside its grammar naming the class and the field; `tests/test_derive_wire.py` holds each form over trees of its own (0168 D1–D5).
- `ui/src/wire.ts` is the file the tool writes from `shapes.py`, and `tests/test_derive_wire.py` holds it byte for byte and holds its `Events` keys equal to `EVENTS`'; no page file reads it yet (0168 D4, D5).
- `make derive` runs the tool, and decision D67 records that the page's wire is derived from `shapes.py` and re-derived by a test (0168 D6).

## [0.87.23] - 2026-11-19

Gate: local 1m14s · CI not read under mf-ship · 0.87.22: local 1m12s · CI not read under mf-ship

- `isekai/interface/ui/library.py` names a cell's stage `Stage` and `isekai/interface/ui/jobs.py` a job's state `State`; `shapes.py` reads both, and keys `Snapshot.jobs` by `jobs.Kind`, so `ty` holds each word written (0167 D1, D2, D5).
- `isekai/pipeline/importing.py` names every state a file is published in `Upload` and builds each record with `_record`; `Reader._set` takes the state apart from its fields, and `FileState.state` reads `Upload`, so `ty` holds each word written (0167 D1, D3).
- `docs/decisions.md` narrows D66's *Accepts* line to the billing volume's state, a session's outcome and a cell event's stage and state, and `isekai/interface/README.md` says each name is the `Literal` of the module that writes it (0167 D7).

## [0.87.22] - 2026-11-19

Gate: local 1m12s · CI not read under mf-ship · 0.87.21: local 1m10s · CI not read under mf-ship

- `isekai/interface/ui/shapes.py` declares `Refused`, `DraftRefused` and `RefusedImage`, with the catch-all's 404 as the `ANSWERS` row that holds `Refused`; cases hold each 403, each 409 and every recorded refusal to them (0166 D1, D2).
- `isekai/interface/ui/shapes.py` declares the stream's events, `FileState`, `FileEvent`, `Snapshot` and `CellEvent`, and `EVENTS`, keyed by event name; a case for each event holds it to what the server publishes (0166 D3, D4, D5).
- `tests/test_ui_shapes.py` holds that every route of `create_app` has a row in `ANSWERS` or `UNRECORDED`, a recorded media type, or is `GET /events`, with a twin (0166 D6).
- The tests read the key tuples, `RARE_BELOW`, `cell_event` and `Held` from their homes, and `ui/app.py` drops the re-bindings it never used; D66 records the refusals' classes and the events' table, and the interface README names them (0166 D7, D8).

## [0.87.21] - 2026-11-19

Gate: local 1m10s · CI not read under mf-ship · 0.87.20: local 1m8s · CI not read under mf-ship

- `isekai/foundation/rundir.py` gains `runs_in` and `run_at`, the one rule that a run is a folder holding its frame file, re-exported by `run.py`; cases in `tests/test_run_directory.py` hold it (0165 D1, D2).
- The front-end sites that tested a frame file call `runs_in` or `run_at`: `run_ids`, `_runs` of compare and of the library, `_migrate`, `run_or_photo` and `parse_cells`; what each lists or refuses is unchanged (0165 D3, D6).
- `docs/decisions.md` records D65, a run is a folder holding its frame file, with the sites that differ by design; the `rundir.py` row of `isekai/foundation/README.md` names `runs_in` and `run_at` (0165 D4, D7).

## [0.87.20] - 2026-11-19

Gate: local 1m8s · CI not read under mf-ship · 0.87.19: local 1m12s · CI not read under mf-ship

- `isekai/interface/ui/shapes.py` declares the tattoos' answers as `TypedDict`s with rows in `ANSWERS`, and `UNRECORDED`, a second table for answers the record lacks, holding propose's; a case asks the server and holds propose's answer to it (0164 D1, D3).
- The *Imported by* tables of `tattoos.py` and `proposal.py` list `interface/ui/shapes.py` (0164 D8).
- `isekai/interface/ui/shapes.py` declares the offer, quote, billing check, jobs, running sessions and a served session as `TypedDict`s; the record's rows join `ANSWERS` and prepare, stop, render and the sessions join `UNRECORDED`, each held by a case that asks the server (0164 D1, D3, D4, D5).
- The *Imported by* table of `artifacts.py` lists `interface/ui/shapes.py` (0164 D8).
- A case holds that every JSON route of the tattoo, place and render tables has a row in exactly one of `ANSWERS` and `UNRECORDED`; D64 records the second table, D63's *Accepts* names what remains, and the `shapes.py` row of `isekai/interface/README.md` names the new tables (0164 D9, D10).

## [0.87.19] - 2026-11-18

Gate: local 1m12s · CI not read under mf-ship · 0.87.18: local 1m9s · CI not read under mf-ship

- `tests/test_ui_shapes.py` holds `faults`, the walker that reads a recorded shape against a declared `TypedDict`, and cases that show it accepts a fit and refuses an undeclared key, a missing required key and a wrong leaf (0163 D4).
- `isekai/interface/ui/shapes.py` declares the hub, staging and vocabulary answers as `TypedDict`s and `ANSWERS`, keyed as `tests/record/routes.json` is; two cases hold each against its recorded shape and no handler reads one (0163 D1, D2, D5).
- `shapes.py` declares the images' and reviewing answers too, and the same two cases read the images and reviewing tables; what the record samples empty is declared from the builder (0163 D3, D5, D6).
- `isekai/interface/README.md` lists `ui/shapes.py`, and D63 records that the wire is declared there, held by tests and attached to no handler (0163 D8).

## [0.87.18] - 2026-11-18

Gate: local 1m9s · CI not read under mf-ship · 0.87.17: local 1m11s · CI not read under mf-ship

- `ui/src/panes.ts` holds `SELECTORS`, what each Review pane holds and where the focus enters it, and `paneOf`, which reads it; steps in the panes' test hold both before the view switches (0162 D1, D2, D4).
- `Review.vue` imports `paneOf` and `SELECTORS` from `ui/src/panes.ts`, loses its own `paneOf`, and `entry` reads the table; every class and key stays as it was (0162 D3).

## [0.87.17] - 2026-11-18

Gate: local 1m11s · CI not read under mf-ship · 0.87.16: local 1m10s · CI not read under mf-ship

- A case on `useSheet` holds the sheet's undo and redo, written first on the code as it stands, so the history can move into its own module with a pin under it; the key is `ui:save:an-edit-is-undone-and-redone` (0161 D5).
- The sheet's history becomes `held`, `reloaded`, `committed`, `removed`, `undone` and `redone` over one immutable state in `ui/src/edits.ts`, with a block in `ui/src/edits.test.ts` for each function and each edge; `useSheet` still holds its own stacks until the switch (0161 D1, D2, D3, D6).
- `useSheet` holds one `edits` state and calls the module through `take`, which marks the draft and schedules a save only when the state changed; `open` clears the history with `held` and lands the read with `reloaded`, and no assertion moves (0161 D4, D7).

## [0.87.16] - 2026-11-18

Gate: local 1m10s · CI not read under mf-ship · 0.87.15: local 1m13s · CI not read under mf-ship

- The large view's guard against a late Hub read moves into `useDeletion`, which the view calls; a case holds it with a read answered or refused after the view is left (0160 D1, D5, D7).
- A render's deletion opens the Hub from its own request, so a dismissed dialog no longer loses the report; a case answers or refuses the request with no dialog (0160 D2, D5).
- The picker's question about a removal moves into `useRemoval` and a cut card's ink loader into `useCutInk`, which `TattooPicker.vue` and `CutImage.vue` call; a case answers each after the dialog or the card is left (0160 D3, D4, D5).
- `tests/mutants.json` keeps a red run for each of the four guards, as `PG-1` to `PG-4`; each dies on its own case, and the replay leaves no survivor (0160 D6).

## [0.87.15] - 2026-11-18

Gate: local 1m13s · CI not read under mf-ship · 0.87.14: local 1m7s · CI not read under mf-ship

- The foreign-Host test reads an artifact as well as writes one, the upload test makes `Request.body` raise, and the CSS guard of `tests/test_css_files.py` drops comments before it counts imports, with a twin case for each comment form (0159 D1, D2, D3).
- The refused third format is a scenario of its own in the ui spec, taken from the AND of the scenario that serves a photograph as its bytes, and its test carries the key (0159 D4).
- `tests/mutants.json` keeps a red run for each guarded line of the foreign Host, the upload's length, the running-session reason, the third format, the draft with no sheet and the cancel of an import, as `PD-1` to `PD-6`; each dies on its named test (0159 D5).
- The cards `0135·S1`, `0143·R1`, `0144·R1` and `0156·R1` close on checked lines, with no edit: the scanner's binding in `tests/test_ratchets.py` and three words of archived changes (0159 D6).

## [0.87.14] - 2026-11-17

Gate: local 1m7s · CI not read under mf-ship · 0.87.13: local 1m11s · CI not read under mf-ship

- `ImageRoutes` of `routes/images.py` serves a render's and a bake's routes, and `create_app` loses their closures;
  `read_compare` takes keyword-only path parameters, so its row leaves `tests/test_ratchets.py`; URLs, statuses and bodies stay (0158 D1, D3, D5).
- `HubRoutes`, `StagingRoutes` and `SourceRoutes` of `routes/` serve the library's, staging's and sources' routes, and `create_app` loses their closures;
  a `Route` row may name a `status`, which the upload's `202` rides on, and `FD-1` records it; URLs, statuses and bodies stay (0158 D1, D6).
- `create_app` mounts each resource from the `MOUNTS` tuple, takes the guard from `_addressed_here` and the catch-alls from `_bundle`,
  and falls under the function ceiling, so its row leaves `tests/test_ratchets.py`; one step of an upload test holds the lifespan's shutdown (0158 D7, D9).
- D59's *Accepts* line and statement, the `app.py` docstring, the interface README, `docs/modules.md`, `docs/principles.md` and `ARCHITECTURE.md`
  say where the routes live and what `app.py` keeps; the replay of `tests/mutants.json` kills every entry (0158).
- The test of a read staged file carries the key of the staging cancel's scenario, since a mutant case added the folder's cancel to it (0158).

## [0.87.13] - 2026-11-17

Gate: local 1m11s · CI not read under mf-ship · 0.87.12: local 1m7s · CI not read under mf-ship

- `useReviewActions.ts` holds Review's read-again, approve, cancel-approve and discard, with the refusal they share and the
  render watchers, beside the view and unused; a vitest test binds the approval, refused-save and render-follow scenarios (0157 D1, D6).
- `Review.vue` calls `useReviewActions` and loses the moved code; the view falls under the page's ceiling and its row leaves `tests/test_ratchets.py` (0157 D2, D4, D5).

## [0.87.12] - 2026-11-17

Gate: local 1m7s · CI not read under mf-ship · 0.87.11: local 1m10s · CI not read under mf-ship

- `next_version` refuses a directory that holds version 999, naming the directory and the way out, so a write no longer
  lands on `1000.json` and overwrites it; unit tests at 998 and 999 bind the new scenario (0156 D1, D2, D3).
- The refusal's way out sends the whole run out of its runs root, not the directory alone, so a new approval 001 never
  takes an old prompt or counts an old render; a unit test at a full `review/` binds the scenario (0156 D2).

## [0.87.11] - 2026-11-17

Gate: local 1m10s · CI not read under mf-ship · 0.87.10: local 1m10s · CI not read under mf-ship

- `lens.ts` holds the viewer's rule, `viewedOf`, and `⌃P`'s step, `photographStep`, with a vitest test bound to the
  photograph, pair and conjure-from scenarios; `Review.vue` switches to it and keeps its one `useKeys` call (0155 D1, D3, D5).
- `kicker.ts` holds the status line's rule, `kickerOf`, and the time formats `clock` and `minute`, with a vitest test bound
  to the conjure-from scenario; `Review.vue` switches to it and its ratchet row falls to the view's new length (0155 D2, D3, D6).

## [0.87.10] - 2026-11-17

Gate: local 1m10s · CI not read under mf-ship · 0.87.9: local 1m13s · CI not read under mf-ship

- `ReviewRoutes` holds the review's reads in `routes/reviewing.py` with the helpers only they read. `routes/common.py`
  takes the helpers the images', staging's and sources' routes share, and `app.py` mounts the class (0154 D1, D3, D6).
- `ReviewRoutes` takes the review's writes, `put_draft`, `post_approve`, `post_cancel`, `post_discard` and
  `post_draft`, and `app.py` falls under the ceiling, so its row leaves the ratchet (0154 D3, D5, D9).
- The docs, the `app.py` docstring and the recorded mutants follow the move: D59 no longer lists the review among the
  routes left in `create_app`, `PB-2c` points at `routes/reviewing.py` and `UA-7` anchors on the pruned import (0154 D8).

## [0.87.9] - 2026-11-16

Gate: local 1m13s · CI not read under mf-ship · 0.87.8: local 1m10s · CI not read under mf-ship

- `useHubFocus` holds the hub's focus, its row selection and its restored spot, with `spotName` and `restoredSpot`
  as pure exports. Tests bind the hub's focus, sent-cell and edge-row scenarios; `Hub.vue` switches to it next
  (0153 D1, D2, D3, D4).
- `Hub.vue` takes its focus, selection and restored spot from `useHubFocus`, keeps its one `useKeys` call, and falls
  under the ceiling, so its row leaves the page's ratchet (0153 D1, D3, D5).

## [0.87.8] - 2026-11-16

Gate: local 1m10s · CI not read under mf-ship · 0.87.7: local 3m14s · CI not read under mf-ship

- A run's id and the names of its layout move from `run.py` to `names.py`, and `Run` with `assign` to `rundir.py`;
  `run.py` re-exports every name under `__all__`, so no importer changes. Tests kill the survivors of the move
  (0152 D1, D2, D4, D6, D10).
- A run's numbering and completion, its seeds and its edit files move from `run.py` to `layout.py`; the UI's artifact
  tripwire lists `artifact_name` under the layout too, with a twin, and `run.py` leaves the file ratchet. A test kills
  the survivor of the move (0152 D2, D5, D7, D8, D10).
- The failure shape the stages share, `Kind`, `BUDGETS`, the attempts a directory records, `across` and `StageFailure`,
  moves from `run.py` to `failures.py`, which `run.py` re-exports; the mutants FN-1, FN-2 and FN-6 point at it. Tests kill
  the two survivors of the move (0152 D2, D4, D10).
- D62 says `run.py`'s siblings are imported through it; D21, the module docs, the foundation README and `run.py`'s docstring say where the moved names live (0152 D9).

## [0.87.7] - 2026-11-16

Gate: local 3m14s · CI not read under mf-ship · 0.87.6: local 1m19s · CI not read under mf-ship

- The Prepare bar's line and button words, `toPrepare` and `prepareButton`, move from `Hub.vue`'s plain script block to
  `bars.ts`, with their test; the hub shows the same words and the plain block is gone (0151 D1).
- The hub's cell rules, `cellOf`, `changesOf`, `reviewable` and `hintOf`, move from `Hub.vue` to `cells.ts`; `changesOf` and
  `hintOf` have a test written first, and the view calls them with the page unchanged (0151 D2, D3).
- The stage track's `SEGMENTS`, `DONE` and `RUNNING`, `wordOf`, `segmentClass` and `stem` move from `Hub.vue` to `cells.ts`
  with no test, no scenario covering them; `word` and `segment` wrap them, and the `Hub.vue` ratchet row is lowered to
  the file's lines (0151 D3, D4, D5).

## [0.87.6] - 2026-11-16

Gate: local 1m19s · CI not read under mf-ship · 0.87.5: local 1m13s · CI not read under mf-ship

- `create_app` takes `make_jobs`, keyword-only and defaulting to `Jobs`; the two tests that patched `Jobs` pass it, so
  no test patches that name and `serve` is unchanged (0150 D1, D5).
- `create_app` takes `file_response`, defaulting to `FileResponse`, and the `Surface` holds it; the photograph and image
  routes answer through it, and the two tests that patched `FileResponse` pass it, so `serve` is unchanged
  (0150 D1, D2, D3, D5).
- `create_app` takes `save_draft`, `approve`, `precondition` and `draft_lock`, held by the `Surface`; each app builds
  its own lock, the tests that patched them pass them, and a new test holds the default lock (0150 D1, D2, D4, D5, D6).
- D61 says what a test replaces in the server is a parameter of `create_app`; D59's *Accepts*, the docstrings of `app.py`
  and `surface.py` and the interface's README name the seams (0150 D7).

## [0.87.5] - 2026-11-16

Gate: local 1m13s · CI not read under mf-ship · 0.87.4: local 1m51s · CI not read under mf-ship

- The page's one stylesheet, `ui/src/app.css`, becomes the files of `ui/src/css/`, cut at blank lines and imported by
  `main.ts` in the old order; their join equals the old sheet, so no rule changes (0149 D1, D2, D3, D5).
- A test holds that `main.ts` imports each file of `ui/src/css/` once, and its twin fails on a removed, repeated or
  missing import (0149 D4).
- D60 says where the page's CSS lives, and the README's tree names `css/` (0149 D6).

## [0.87.4] - 2026-11-16

Gate: local 1m51s · CI not read under mf-ship · 0.87.3: local 2m29s · CI not read under mf-ship

- The render and jobs routes (prepare, stop, the offer, quote and `POST`, the session reads, the billing check) move
  out of `create_app` into `RenderRoutes` in `isekai/interface/ui/routes/rendering.py`, registered from a table;
  no route, wire or answer changes (0148 D1, D3, D4, D6).
- The events stream moves out of `create_app` into `StreamRoutes` in `isekai/interface/ui/routes/stream.py`,
  mounted after the render routes; `/events` keeps its path, snapshot and headers (0148 D2, D3, D6).
- D59's *Accepts* line, the `app.py` docstring, the interface README and `docs/modules.md` name `RenderRoutes` and
  `StreamRoutes`, so the docs match where the routes now live; the ratchet rows and recorded mutants are unchanged.

## [0.87.3] - 2026-11-16

Gate: local 2m29s · CI not read under mf-ship · 0.87.2: local 3m21s · CI not read under mf-ship

- What the UI's routes share moves out of `create_app` into `Surface` in the new `isekai/interface/ui/surface.py`,
  which imports no web framework; `app.py` binds its methods under today's names, and no route, wire or answer
  changes (0147 D1, D2, D5, D6).
- The vocabulary and tattoo library routes move out of `create_app` into `VocabularyRoutes` and `TattooRoutes` in
  `isekai/interface/ui/routes/`, registered from tables on the app itself, so each stays one route of `app.routes`;
  no route, wire or answer changes (0147 D3, D4, D5, D6).
- The place routes (ink, preview, bake, propose) move out of `create_app` into `PlaceRoutes` in
  `isekai/interface/ui/routes/place.py`, their `*_KEYS` tuples into `routes/keys.py`; no route, wire or answer
  changes. Two tests close the move's mutation survivors (0147 D3, D5, D6, D7).
- `docs/decisions.md` gains D59, the shape of a resource over one `Surface`; the docstring of `ui/app.py`, the
  interface README, `docs/modules.md` and `ARCHITECTURE.md` now place the routes in `ui/routes/` (0147 D8).

## [0.87.2] - 2026-11-16

Gate: local 3m21s · CI not read under mf-ship · 0.87.1: local 1m8s · CI not read under mf-ship

- A gpunit ask that raises no longer ends the billing watch: the watch asks again at the next interval, and Check again
  still raises to its route (0146 D1, D2, D4).

## [0.87.1] - 2026-11-14

Gate: local 1m8s · CI not read under mf-ship · 0.87.0: local 3m57s · CI not read under mf-ship

- The verbs' argument types, reporter and run helpers move out of `isekai/interface/cli.py` into the new package
  `isekai/interface/verbs/`; no verb, flag or line changes (0145 D1, D4).
- The verbs `import`, `compare`, `ui`, `draft`, `discard`, `ink`, `edit` and `render` each become a `Verb` row of
  their family's module in `isekai/interface/verbs/`, which `cli.py` reads; no verb, flag or line
  changes (0145 D2, D3, D4).
- The verbs `prepare` and `generate` become `Verb` rows of `isekai/interface/verbs/`, and `cli.py` leaves the
  file-size ratchet; no verb, flag or line changes (0145 D2, D3, D4, D7).
- Every verb is a `Verb` row with its summary, `cli.py` builds the parser and dispatches from `ROWS`, and the
  `build_parser` ratchet row goes; D58 says a verb is declared once, and the documents it made false are amended
  (0145 D2, D6, D7, D8).

## [0.87.0] - 2026-11-14

Gate: local 3m57s · CI not read under mf-ship · 0.86.17: local 1m13s · CI not read under mf-ship

- *Remove* opens the shared confirmation dialog the render's deletion uses and the two-press arm goes; the picker shows
  the render and its photograph at its top and a cut's card shows its own crop; the head loses its thumbnail (0142 D1,
  D2, D3, D4).
- Step ②'s head reads *outlined* from the outline save's answer, the screen reads the tattoo once, step ④'s panels take
  the page's height, and the ask for pairs waits for the saved outline, sends no empty outline and shows a refusal as one
  plain line (0142 D5, D6, D7).
- The review drops the render above it and shows *before* and *after* side by side, fitted to their columns, with the
  summary to the right and *Back* and *Bake* in one row (0142 D8).
- A polygon's mask is filled at four times its size and box-reduced, so the ink's edge is antialiased in the preview and
  the bake, and an exclusion removes a partly covered pixel in part (0142 D9).

## [0.86.17] - 2026-11-14

Gate: local 1m13s · CI not read under mf-ship · 0.86.16: local 1m16s · CI not read under mf-ship

- `python -m tools.test_ui` takes arguments: `ui/src/<name>.test.ts` runs one browser test file in `ui/`, where vitest
  finds its config, and a leading `ui/` on an argument is dropped (0144 D1, D2).
- A root `vitest.config.mjs` refuses a vitest start at the repository root, naming `tools.test_ui`, so it writes no root
  `node_modules/`; a test starts vitest beside a copy of it and reads the refusal (0144 D4).
- `CONTRIBUTING.md` and `AGENTS.md` name the one-file command and say never to start vitest at the root, so a worker
  needs no invented command (0144 D6).

## [0.86.16] - 2026-11-14

Gate: local 1m16s · CI not read under mf-ship · 0.86.15: local 1m17s · CI not read under mf-ship

- The import test's faked snapshot carries `jobs` and `billing` beside `files`, and the render dialog test and the drawer
  test declare the session record's 409, so the browser guard sees no page error and no undeclared refusal (0143 D2, D3).
- After *Yes* on a render's large view, the hub is read again before the Hub opens, so the Hub draws without the deleted
  render and asks for no thumbnail of it; a reload that fails opens the Hub all the same (0143 D4).

## [0.86.15] - 2026-11-13

Gate: local 1m17s · CI not read under mf-ship · 0.86.14: local 1m17s · CI not read under mf-ship

- A browser test fails on a page error, a console error that is no failed load, a 5xx, an undeclared 4xx and a declared
  refusal nothing answered; `tests/test_e2e_guard.py` holds the rules without a browser (0141 D1, D2, D3).
- A browser journey presses the key list, a letter typed in a tag field, `Esc` and the pane keys on a collection of its
  own, `keys-hold` (0141 D4, D5, D6).
- Browser tests hold Approve over a save held at the network and send a refused save again on the next approval, on
  `save-holds`; `tests/e2e/held.py` holds `hold` and `sent`, moved from `test_import.py` (0141 D7).

## [0.86.14] - 2026-11-13

Gate: local 1m17s · CI not read under mf-ship · 0.86.13: local 1m19s · CI not read under mf-ship

- The mutant replay runs a vitest entry: it names `"runner": "vitest"` and the files of `ui/src` that kill it, and the
  copy links `ui/node_modules` for it alone, so a pytest entry never reaches the checkout's modules (0140 D1, D2).
- The sheet's saves are held by `useSheet.test.ts`: a lone failed save is sent again, a refused save and a sheet that
  cannot be read are shown, and a burst of edits is one save (0140 D3, D4).
- The key dispatch and the chooser are held: a screen's command runs before the same key offered everywhere, a textarea
  and an editable element take no command, and `chooses` is asserted where Review opens the chooser (0140 D3, D4).
- *Cancel approve* follows a render that moves while the sheet is being read: `rereads` remembers the move and reads an
  approved sheet once the read lands, and `readsAgain` answers `now`, `later` or `no` (0140 D5).
- `tests/mutants.json` gains the mutants of the sheet's saves, the key dispatch, the chooser, the cancel and
  `ui/src/api.ts`, each a vitest entry, and `make mutants` replays them with no survivor (0140 D6).

## [0.86.13] - 2026-11-13

Gate: local 1m19s · CI not read under mf-ship · 0.86.12: local 1m15s · CI not read under mf-ship

- A tagger file whose bytes disagree with its pin is a refusal naming the file and the fetch, so `tag` and `prepare`
  report it and the hosted tagger still runs; tests plant each half of the pin wrong and hold the vector-length
  refusal under a scenario of its own (0139 D2, D3).
- A photograph that will not decode is a refusal naming it, raised by `prepare`, so the tag stage records the local
  tagger's failure and the hosted list is still written; the stale note on what the gate installs is corrected
  (0139 D4).
- The tagger's runtime is held by value in `tests/test_wd14_runtime.py`: the preparation on small photographs, the
  opener over a stub runtime, and one hand-built graph through the real runtime (0139 D5).
- The provisioner's published digest is read offline from a redirect and from a response, Ollama's `post`, `ask` and
  `probe` are held over an answered status, and the pose crop is held by value inside and past the image
  (0139 D6, D7, D8).
- `tests/mutants.json` gains the boundary's mutants, each naming the test file that must kill it, and `make mutants`
  replays them with no survivor (0139 D10).

## [0.86.12] - 2026-11-13

Gate: local 1m15s · CI not read under mf-ship · 0.86.11: local 1m24s · CI not read under mf-ship

- Approving a sheet warns when the assembled prompt, not the tags alone, is past the encoder's window; the CLI and
  the server pass the flow, and the budget's total and shares are held by literals (0138 D2, D3).
- An approval is published by `create`, by the approve verb and by the copy alike, so a number another writer takes
  inside the publish is refused and its bytes stay (0138 D4).
- Tests hold the open reader's prompt, the briefing stripped with one newline, on the adapter's body and on the
  request the stage sends (0138 D5).
- A commit whose move fails puts the photographs back in the staging folder, and a name taken as the move lands is
  refused as a taken name; tests hold the seal while a file is unread, the unseal after a refusal and the empty
  name's message (0138 D6, D7).
- Tests hold a phone JPEG's gain map stripped, not refused, each of the CR2, DNG and ARW headers refused as a RAW
  photograph, and a TIFF with a cut header refused as not decoding (0138 D8).
- The change's mutants of the budget, the approval, the reader's prompt, the seal, the commit and the kinds join
  `tests/mutants.json`, and each dies on replay (0138 D10).

## [0.86.11] - 2026-11-13

Gate: local 1m24s · CI not read under mf-ship · 0.86.10: local 1m13s · CI not read under mf-ship

- Tests hold the alert a failed window close raises, a job of a kind starting once the one before it has ended, and the
  render slot's steps and images read from the verb's lines (0137 D1).
- Tests hold that a foreign `Host` or `Origin` on a draft update leaves the run unchanged, that each loopback spelling
  is answered by the middleware, each malformed body is refused naming what it lacks, and an upload past its declared
  length is refused before its body is read (0137 D2, D3).
- Tests post Prepare and Stop over HTTP against the real `prepare` verb, its reader held on a file: Prepare is refused
  while it runs, Stop interrupts it, an idle Stop and an unknown kind are refused, and `unprepared` takes the cells
  with no sheet and no other (0137 D4).
- Tests run the billing poll over its gpunit double, counting its consults, so gpunit is asked on start and while a
  session runs or an alert is open and not otherwise; a stream sends no cell of another collection and keeps alive
  until the surface stops (0137 D1, D5).
- `ui/src/test/wire.json` holds the body each Place and tattoo builder of `api.ts` sends; a vitest holds the builders to
  it and a pytest holds the server's `*_KEYS` tuples and routes to it, and a vitest holds the unwrapping of a refusal
  (0137 D6).
- The change's mutants of the guard, the stream's filter, the volume alert and the job slot join `tests/mutants.json`,
  and each dies on replay (0137 D8).

## [0.86.10] - 2026-11-13

Gate: local 1m13s · CI not read under mf-ship · 0.86.9: local 1m7s · CI not read under mf-ship

- A stage verb with no `--flow` is refused listing the flows this build tracks, and the missing verb, a count, a seed
  and a limit out of range are each read in process by the parser's message, not by an exit code (0136 D1, D2).
- The refusal of an empty runs root names `assign --flow`, which the build performs, not `tag --flow`, which it
  refuses; the remedy sweep drops its bare verbs, reads an unquoted command and reaches the session's refusals (0136 D3, D4).
- Tests hold that nothing rents before a free check passes, the limit's floor and a given limit, and the busy-port
  probe runs on a real socket in `tests/e2e/test_gpu.py` (0136 D5, D6).
- One CLI batch test, through `dispatch`, replaces the three that rebuilt the batch by hand; a failed sampling beside a
  good edit, a chain of pending edits and a replaced draft's content are read (0136 D7, D8).
- The change's mutants join `tests/mutants.json` and each dies on replay; the busy-port probe also has a unit test
  that binds no loopback (0136 D10).

## [0.86.9] - 2026-11-13

Gate: local 1m7s · CI not read under mf-ship · 0.86.8: local 1m8s · CI not read under mf-ship

- The mutation runner's copy is a git repository of the tracked files and links `models/` alone, and a run under a
  `--timeout` below the baseline reports a survivor, so tests that ask git pass in a copy and none writes through a
  link but `models/` (0135 D1, D2).
- `python -m tools.mutate --edits <json>` replays text edits in any tracked file, each against the tests its entry
  names, so the audit's mutants can be held as a file; an entry that cannot be replayed is refused by its finding
  (0135 D3).
- `tests/mutants.json` holds the audit's mutants of the findings the series closed, and `make mutants` replays them
  outside the gate, so each fix stays proven by the test that kills its mutant (0135 D4, D5).
- A discard beside another draft's source copy and a damaged sheet, tag list or approval read by the hub each have a
  test, and their mutants, `PB-14` and `UB-14`, join `tests/mutants.json` (0135 D6).
- The patch scanner of `tests/test_ratchets.py` binds each patched name by the imports of its own function, so a local
  alias another test reuses hides no patched module from the ratchet (0135 D7).
- The comment on the bake-digit limit says a longer spelling is refused unread, and the design spec's bake view lists
  *Place a tattoo* among the writes it offers none of (0135 D8).

## [0.86.8] - 2026-11-13

Gate: local 1m8s · CI not read under mf-ship · 0.86.7: local 1m9s · CI not read under mf-ship

- A tattoo's ink takes a point within a billionth of a pixel of its edge as on it, so a solver's rounding no longer
  flips a pixel row between a Mac and Linux (0134 D1).
- The edit golden and the run's record check each PNG digest against its file, then compare a placeholder, so two
  deflate encoders no longer turn the gate red (0134 D2, D3).
- `.python-version` pins `3.12.14`, and the verbs' record names an action by its kind, so a later argparse patch or a
  renamed private class does not move it (0134 D4, D5).

## [0.86.7] - 2026-11-13

Gate: local 1m9s · CI not read under mf-ship · 0.86.6: local 1m12s · CI not read under mf-ship

- The retry rule is held from below for `caption`, `wd14` and `tags`, and a stage reads one version's failure records at
  a time, so a refactor of the budget cannot turn a test green by accident (0133 D1).
- A run's names are held at their bounds: the slug's alphabet and its cut, the instruction record's file name
  outside the repository, and a runs root read with its folders, so a stray empty one fails a second pass (0133 D2).
- A session's record is read back at every end: a raised flow, a SIGTERM, the limit's note, a failed flow, a done bake,
  a lost create and a failed teardown, so a refactor of `Record` cannot change an outcome unseen (0133 D3).
- Each delete's returned list is held to what left the tree, in the order `delete_edits` fixes, and the app's delete
  leaves the tree the CLI's `discard` leaves, so a refactor cannot drop a path unseen (0133 D4).
- A group reads as rendered where every site agrees: a revision, an unchanged-draft check, a copy and a hub cell take
  an image with its sidecar as a render and a failure record alone, or no group, as none, so a refactor of the render
  group cannot move that line unseen (0133 D5).
- A refused `discard` leaves the whole tree as it was: the CLI's discard of a render and of an edit, under a running
  render session, is read with the tree before and after, so a refusal that deletes a file late fails (0133 D6).

## [0.86.6] - 2026-11-13

Gate: local 1m12s · CI not read under mf-ship · 0.86.5: local 1m11s · CI not read under mf-ship

- The ink's white point is the prototype's percentile, compared with nothing: `_MIN_SKIN`, `_SKIN_GAP` and
  `_skin_beside` go, so a blackwork sleeve is cut, not refused; an outline with no lit pixel is still refused
  (0132 D1, D57).
- An outline closes from 3 points, `outline_min` in `config/tattoo.json`, and below it the close line and the forward
  line name the floor: *add N more points to close · K of F*, *outline open · K of F points* (0132 D3, D4).

## [0.86.5] - 2026-11-13

Gate: local 1m11s · CI not read under mf-ship · 0.86.4: local 1m2s · CI not read under mf-ship

- A patch whose stand-in no test shows was reached gains its proof: a sentinel for the model records, twins that fire
  the tripwires, and records of calls the tests read; a ratchet holds each patch to a name its module reads, with a
  twin (0131 D1, D2, D3, D4).
- `tools/mutate.py` says which one-line mutants of a function body the named tests kill, in a copy of the tracked files;
  `CONTRIBUTING.md` asks for a run over the lines a move touches, and a test runs it over a small repository (0131 D5,
  D6, D7, D8, D9).

## [0.86.4] - 2026-11-13

Gate: local 1m2s · CI not read under mf-ship · 0.86.3: local 1m2s · CI not read under mf-ship

- `tests/record.py` runs one offline pass over every flow and writes `tests/record/graphs.json`, each flow's graph and the
  edit's whole; a test re-derives it, and `uv run python -m tests.record` writes it again (0130 D1, D2, D3, D9).
- `tests/record/run.json` holds every path of the pass under the runs root: a JSON file with its duration `0.0` and the
  pass's directory `<root>`, a PNG by its pixels, any other file by its bytes; a second pass over the same runs moves
  nothing (0130 D4).
- `tests/record/verbs.json` holds each verb's positionals, options and exclusive groups, walked from the parser with no
  help text; a default inside the repository is written relative, and one outside it is refused (0130 D5).
- `tests/record/routes.json` holds each route of the app that needs no running child: the status of one ordered call over
  a copy of the pass's library, and the shape of its answer, keys and types with no value; a test fails on a route
  no call covers and on a status of 500 or more (0130 D6, D7).
- `tests/record/wire.json` holds the sheet's and the render's done lines the CLI prints under `--progress json`; the
  session's `progress_line` and `_Images`, and the cell and the job, are fed those lines instead of a copy typed beside
  each reader (0130 D8).

## [0.86.3] - 2026-11-13

Gate: local 1m2s · CI not read under mf-ship · 0.86.2: local 0m59s · CI not read under mf-ship

- A pipeline stage may be a package: the stage guard flags an import between stages and lets a package's modules
  import each other, with twins; the rule is written in the component principle and recorded as D55 (0129 D1, D2).
- Ratchets hold the size of a file, of a function, of its positional parameters and of a `ui/src` file, and the
  patches of a module's own names: each offender is a listed row, an unlisted one or a stale row is red, and each rule
  has a twin; the rule is recorded as D56 (0129 D3, D4, D5, D6).
- The import graph moves to `tools/import_graph.py`, and `tools/derive_imported_by.py` writes each README's *Imported by*
  table from it, without the tests column; a test re-derives each table, `make derive` runs the tool, and the
  `ui/app.py` route list goes (0129 D7, D8, D9, D10).
- `AGENTS.md` names the files the pod image freezes, a test holds the list equal to the image record's, and a red
  record names its files and the recipe (0129 D11).
- The documents say what holds: *Known breaks* name what the audit found, and the layer roles, the lazy edge, the
  delete's sentence, the sibling paragraph and the model-manifest recipe are corrected (0129 D12, D13).

## [0.86.2] - 2026-11-12

Gate: local 0m59s · CI not read under mf-ship · 0.86.1: local 0m59s · CI not read under mf-ship

- The binding guard reads each scenario's key and layer, holds a key to a test on its own layer, and refuses a blank
  reason or a key whose tests are all skipped; a symlink test binds containment and the reachability test reads
  `FILED` (0128 D1, D2, D3).
- An exemption reason is `structural: <rule>` or `structural: twin of <test>`, and a guard checks it; four behaviour
  tests are bound to their scenarios, and the rest wait in a table that only shrinks (0128 D4, D5, D6).
- The guards that passed blind read what they missed, each with a twin that goes red without it: history, principles,
  anchors, writers, the surface's imports, schema order and ONNX telemetry. Goldens pin an edit, a placement and a
  session record (0128 D7, D8, D9, D10, D11, D12, D13, D14).

## [0.86.1] - 2026-11-12

Gate: local 0m59s · CI not read under mf-ship · 0.86.0: local 1m0s · CI not read under mf-ship

- `main`'s reds are fixed in tests and the workflow: the import test hands Playwright a lambda as the file chooser's
  handler, the chunked spline matches the whole within a tolerance, and CI runs the browser tests after a red gate
  (0127 D1, D2).
- The load-bound tests hold at any load: the lock pair is ordered so the unlocked twin commits both updates, the
  refusal is asserted by its sentence, the imports stream reads each import off one feed, each idle child waits on
  short sleeps, and the shutdown test settles in ten seconds (0127 D1).
- The imports stream test closes the broadcast once the stream has framed `converted`, so the body no longer ends at
  `converting` under load (0127 D1).

## [0.86.0] - 2026-11-12

Gate: local 1m0s · CI not read under mf-ship · 0.85.0: local 0m59s · CI not read under mf-ship

- A cut is kept at `.tattoos/.cuts/<digest>/<name>/` and every name call and tattoo route takes the render's digest, so
  a cut is listed and named on its photograph alone; a cut kept at `.tattoos/<name>/` moves there on the first read
  (0126 D1, D2, D3).
- A tattoo is removed by `remove` and `DELETE /api/tattoos/{name}`; D52 reads *kept whole until a tattoo is removed*
  and the threat model names the removal (0126 D4).
- The picker lists the uploads and the cuts of the render's photograph, offers *Remove* with a second click, and says
  what each form takes; the page sends the render's digest on every tattoo call (0126 D5, D6).

## [0.85.0] - 2026-11-12

Gate: local 0m59s · CI not read under mf-ship · 0.83.0: local 0m54s · CI not read under mf-ship

- The placement panel places with Shift under a crosshair, and a plain drag pans or moves a point; a near miss on
  the first point no longer stacks a hidden one (0125 D1, D2, D3).
- The pair editor places with Shift and selects with a plain click; the outline and the pairs keep a redo beside
  their undo (0125 D4, D5).
- The placement screen answers `⌘Z`, `⇧⌘Z` and `↵` (Ctrl off a Mac), listed with the app's keys. The outline step
  says once how to close and grows its first point to *close* under the pointer; the hint lines go, and returning
  to a tattoo proposes its pairs again (0125 D6, D7, D8, D9).

## [0.83.0] - 2026-11-12

Gate: local 0m54s · CI not read under mf-ship · 0.82.0: local 0m51s · CI not read under mf-ship

- The placement models are one manifest, `config/placement.json`, which `make setup` fetches and `make drift`
  re-derives; `isekai/boundary/unpack.py` unpacks a zip entry's declared members, each verified, and
  `provision.py` stays as the pod image holds it (0123 D3, D4, D5).
- The placement manifest carries its pins: the pose detector, byte for byte the pod's, the pose estimator, and
  the segmenter's archive with its encoder and decoder as members, each at a revision with its digest and size
  (0123 D3, D5).
- A person's pose is read by `isekai/boundary/pose.py`: the detector's highest-scoring box, the estimator's crop of
  it, and each keypoint the highest value on each axis, on the CPU after the digests verify (0123 D2, D3, D6).
- A silhouette is read by `isekai/boundary/sam2.py`: the encoder once an image, the decoder once a bone, and the mask
  is the candidate scored highest, its logits resized to the image and taken above 0 (0123 D2, D7).
- Stage 2's pairs are proposed: `isekai/shared/proposal.py` pairs the edges and the joints of the arm nearest the
  tattoo, and `POST /api/c/{collection}/place/propose` answers `{arm, pairs}`, kept nowhere (0123 D8, D9, D10).
- Stage 2 asks once for proposed pairs and draws them dashed; *Accept*, *Accept all* or a drag accepts them, and forward
  waits while one is proposed (0123 D11, D12).
- D54 records that automatic pairs run on the operator's machine and are kept nowhere; the README names the pose
  estimator's non-commercial training data, and the pins guide, the design spec, the edit guide and the modules say
  what they hold (0123 D13, D14).

## [0.82.0] - 2026-11-12

Gate: local 0m51s · CI not read under mf-ship · 0.81.0: local 0m47s · CI not read under mf-ship

- The placement screen has its stages: stage-1 pairs kept per photograph, a `no-store` JPEG preview of the warped ink
  on a crop, pairs clicked on two images, and the picker's *ready for this photograph* and *not on this photo*
  (0122 D1–D4, D7–D10).
- The render stage draws a limb that keeps the ink and exclusions that remove it, a colour token in each theme, and the
  preview refuses a region short of `region_min` points (0122 D2, D8, D10).
- A bake queues an edit request: the composite over the whole render and a `<seed>.edit-<k>.placement.json` go through
  the edit stage, placed on a render or a baked edit; the review step shows the placement and bakes it (0122 D5, D6, D8, D9).
- Leaving a stage that holds a point with no match asks first in a native dialog, naming the point and the pairs that
  stand; *Leave* drops that point alone (0122 D7, D8).
- The docs say what holds: D53, a placement recorded beside its edit; D4 names the edit request among the writes the
  owning stage makes; the design spec, the tattoo guide and the module maps carry the stages and the bake (0122 D12).

## [0.81.0] - 2026-11-12

Gate: local 0m47s · CI not read under mf-ship · 0.80.0: local 0m40s · CI not read under mf-ship

- A tattoo is kept whole in the library's `.tattoos/<name>/`, never listed as a collection: an upload is upright and
  bounded, a cut holds no image, an outline is saved atomically; none is deleted or renamed (0121 D1, D2, D3, D4).
- Ink is placed by thin-plate splines in `isekai/shared/chain.py`: a spline fitted backwards, the lookup, the clip, the
  Multiply and the crop box, over arrays; `extract_ink` takes a `white` scale on its automatic point and `white_grey`
  reads that point as one grey (0121 D5, D6).
- The app serves the tattoo library and its ink view: list, read, upload from staging, cut from a render's photograph
  and save an outline, and one `POST` answers a `no-store` JPEG of the ink on the outline's crop (0121 D2, D3, D4, D7).
- The browser has the placement panel's parts: the view and the outline as tested geometry, `ImagePanel.vue` to draw
  the image with its zoom, the picker's reads, the tattoo calls, and two outline tokens in each theme (0121 D8, D10).
- A render's large view offers *Place a tattoo*, a button and `⇧P`, opening the placement screen's route `…/place/<step>`:
  the picker and the outline step, kept mounted across steps, with no key of their own (0121 D9). `/api/tattoos` also
  carries each kind's start depth, for *Reset*.
- The docs say what holds: D52 keeps the library, D43 and D40 name a tattoo and `.tattoos/`, the design spec has the
  route, `⇧P` and journey J9, and `docs/edit-tattoo.md` has an app section (0121 D12).

## [0.80.0] - 2026-11-12

Gate: local 0m40s · CI not read under mf-ship · 0.79.0: local 0m37s · CI not read under mf-ship

- The app's server counts, quotes and serves a bake, the tattoo edit's queued request: the quote and the offer count
  bakes with images, a session of bakes alone starts, and `POST /api/render` carries `bakes` and is refused when the
  quote taken again has another number (0120 D1–D4).
- A bake has an address, `…/<seed>/edit/<k>`, serving its record, its image and its thumbnail; a render's detail lists
  its bakes, and deleting a render deletes their thumbnails too. D4 of the decisions names the bake total (0120 D6, D13).
- A render's large view shows its photograph's thumbnail and the chain of its bakes, each baked row opening that
  bake's view at `…/<seed>/edit/<k>`, which offers no draft, compare or delete; the chain's frame has the tokens
  `--chain-ground` and `--chain-ring` in every theme (0120 D5, D7–D10).
- The Render dialog lists each queued bake with a `×` and sends `bakes` with the confirmation; its title names what
  it does (*Bake 1*). The bar shows with bakes alone, and `⇧G` opens the dialog on them (0120 D11, D12).
- The design spec draws the Render dialog with its `×`, *all removed*, bake rows and titles, and the large view with the
  photograph, the chain and a bake's route, one-image drafting; the READMEs say the same, and the debts `0108·R3` and
  `0118·R3` are paid (0120 D5–D12).

## [0.79.0] - 2026-11-12

Gate: local 0m37s · CI not read under mf-ship · 0.78.1: local 0m32s · CI not read under mf-ship

- An edit is one flat directory, `edits/tattoo-wai/`, its `edit.json` and `graph.json` loaded by
  `isekai/foundation/edit.py` and pinned by digest in `EDIT_PINNED`; `tattoo-wai` is new, at digest
  `fcf0c974352632061e46e97e534ee83b0ca6cb21a25e7ff01857c7682b719348` (0119 D1, D2).
- `isekai ink <image> <out>` cuts a tattoo photograph or image into a Multiply layer, free and local: with `--outline`
  grey at depth 1.6, without it in colour at depth 1.0, `--neutral`/`--no-neutral` and `--depth` 1.0 to 2.0 overriding
  (0119 D3).
- `isekai edit <edit> <render> --composite <png>` requests an edit, free and local: it derives the ink, mask, control
  and crop from the composite, refuses what no Multiply could make, and writes the composite and a pending record
  beside the render (0119 D4, D5).
- `isekai render` runs every pending edit in its pod after the renders, quoted at `per_edit_s` and checked free before
  anything is rented; `isekai edit --pending <run-id>/<flow>…` samples them on `--server` (0119 D6, D7).
- `isekai discard` takes an edit's path, and a render's deletion takes its edits; `isekai show` reads an edit's files
  and no listing counts an edit as a render (0119 D8, D9).
- The pod image is re-pinned to `v0.79-rc1`, `sha256:79306642…26c6c2f`, which carries the promax ControlNet the edit
  loads; WAI is looked up on Civitai by its new file name, its digest unchanged, and a mirror that answers 401 is
  dropped (0119 D10).
- D51 records the edit's directory, and D50, D36, D29 and D14 are amended; `docs/edit-tattoo.md` is the Krita-first
  guide, and the data flow and the module READMEs name `ink`, `edit`, `tattoo.py` and `prompt.py` (0119 D11).
- `isekai ink` refuses a tight outline whose ink falls short of the bare skin beside it in any one colour channel, so
  a fill cannot become its own white point and wipe the tattoo out (0119 D15).

## [0.78.1] - 2026-11-12

Gate: local 0m32s · CI not read under mf-ship · 0.78.0: local 0m36s · CI not read under mf-ship

- A second `approve --from` after both flows rendered writes nothing: a copy is in step when the target holds the
  copy's seeds, listed or rendered (0124 D1).
- D49, D38 and the README say what a `T=S` render takes: the source's latest seeds, read when it runs, with no check
  of the copy against its source (0124 D2).
- A render line whose source request names another source request's flow is refused before the pod, naming the
  request that renders the same seeds; `_requested`'s docstring says what it plans (0124 D3).
- Review reads an approved sheet again when a render for its collection starts or ends, so *Cancel approve* follows
  the render (0124 D4).
- A save waiting behind another takes later edits instead of queueing a second request, and a failed save leaves
  the draft pending only when no later save of its input holds it (0124 D5).
- A cell modal's rows keep their height and the grid scrolls to a fourth row; a browser test over a cell of ten
  renders holds it (0124 D6).

## [0.78.0] - 2026-11-08

Gate: local 0m36s · CI not read under mf-ship · 0.77.0: local 0m55s · CI not read under mf-ship

- The cell modal sets a cell's renders as one grid, at most three to a row, its rows balanced, each tile badged with its
  version and scaled to fit up to three rows in the window; `l` and `h` go on across rows (0118 D1, D2, D3, D4).
- Renders is deleted, with its tab, `⇧I` and the list endpoint: the hub shows every image. Every large view goes back
  to the hub; the drawer's link is *View in Hub*, on `⇧H` (0118 D5, D6, D7, D8, D10).
- The design spec, the READMEs, the data flow and the comments describe the cell modal's grid and the hub in Renders'
  place (0118 D1, D2, D5, D7).

## [0.77.0] - 2026-11-08

Gate: local 0m55s · CI not read under mf-ship · 0.76.0: local 0m30s · CI not read under mf-ship

- `↵` or a thumbnail's click on a rendered Hub cell opens the cell modal: its renders a row per version at twice the
  thumbnail size, `↵` opening the large view. The viewer loses `⇧↵`; a Hub cell shows its ready tile
  (0117 D1, D2, D5, D6, D7).
- A large view's `h` `l` walk the photograph's whole row wherever it was opened, and its `Esc` and *Back to Hub* land
  on the Hub cell of the image it closed. The render detail drops `cell` (0117 D2, D3, D4).
- The design spec's J2, J5 and key list describe the cell modal, the Hub cell's ready tile, the row a large view
  walks and its way back to the Hub cell (0117 D1, D2, D4, D5).

## [0.76.0] - 2026-11-07

Gate: local 0m30s · CI not read under mf-ship · 0.75.2: local 0m33s · CI not read under mf-ship

- A new verb, `prepare <run-id>/<flow>…`, takes each photograph through `tag`, `caption`, then its cells' sheets
  before the next, opening the tagger once; a cell no longer assigned refuses its sheet rather than making its
  directory again (0116 D1, D2, D3, D4).
- Prepare runs one `prepare` child over the job's cells, so a photograph's cells reach *sheet* while later
  photographs wait; the bar keeps its totals from the plan (0116 D5).
- docs D1 and D4, the README, the data flow, the module map and the interface READMEs say Prepare runs `prepare` as
  one child, each photograph in turn (0116 D6).

## [0.75.2] - 2026-11-07

Gate: local 0m33s · CI not read under mf-ship · 0.75.1: local 0m30s · CI not read under mf-ship

- A tagged cell's tick and Discard take it back when its flow directory holds no work: the Hub offers the untick, as
  it does for an assigned cell, and the verb still refuses a directory holding files. The tick's accent fill marks a
  cell that can be unticked (0115 D1, D2, D3).
- The design spec, the UI README and `assign`'s comment say an untick is refused on a directory holding work, and a
  tagged cell ticks and unticks (0115 D1, D4).

## [0.75.1] - 2026-11-07

Gate: local 0m30s · CI not read under mf-ship · 0.75.0: local 0m50s · CI not read under mf-ship

- Deleting a render group's last image deletes the failure records left in it, and the group; an older approval whose
  group holds failure records alone goes with the delete, so a render that once failed no longer keeps its approval
  (0114 D1).
- A flow left with no approval also loses its own tags and caption from before the shared ones, each kind where the
  photograph holds it, so deleting its last render empties its folder (0114 D2).
- docs D4 and D50, the principles, the data flow, the threat model and the migrate and app docstrings now say the
  delete takes a group's failure records and a flow's own description (0114 D3).

## [0.75.0] - 2026-11-07

Gate: local 0m50s · CI not read under mf-ship · 0.74.0: local 0m30s · CI not read under mf-ship

- *Draft from this* into another flow copies the image into that flow's `sources/`, under the draft's number, and the
  draft records no image of another flow; Review reads the copy through its own route, so it outlives the source (0112
  D2, D3).
- Review shows a drafted draft's source copy beside the photograph, headed *the image it was drafted from*, with no
  reference to the flow it came from (0112 D3).
- Discarding a draft deletes it and its source copy alone: the flow and its sheet stay. A sheet a draft fills records
  no `tags_from`, so it is weighed against a newer tag list like any other (0112 D4, D5).
- `approve --from` fills a target with no sheet from the photograph's tags first, and the copy names the target's own
  newest sheet, so a revision of the copy compares against it (0112 D6).
- Deleting an approval's last render, from `discard` or the app, deletes that approval, older ones with no render and
  the newest's waiting draft; nothing goes back to a draft. A flow left with no approval keeps only its assignment, so
  the Hub reads *tagged* (0112 D1).
- docs D4 and D49 now say what the last render takes and that a copy sits on the target's own sheet, and D50 records
  the rule; data-flow, principles and both READMEs follow (0112 D7).

## [0.74.0] - 2026-11-07

Gate: local 0m30s · CI not read under mf-ship · 0.73.1: local 0m33s · CI not read under mf-ship

- Only an approval's own prompt, failure records and renders refuse its cancel: another flow's copy, drafted
  approval or waiting draft no longer holds it, so what another flow took can't pin its source (0111 D2).
- `refuse_out_of_step` and `generate --in-step-with` are deleted, and `render` runs no check before the pod for a
  source it renders first: a copy will carry its own seeds, so nothing is left to check (0111 D5).
- `approve --from` copies the source's fields and seeds once, marked `copied`, and names no source; a draft from
  another flow names none either, and Review shows its image only while that file exists (0111 D3, D4, D6).
- Deleting the newest approval's last render, from `discard` or the app, takes that approval back to its draft with
  its prompt and failure records, so the Hub reads *draft* again; `discard` refuses while a render session holds
  the collection, as the app's delete does (0111 D1).
- A delete drops the render's own thumbnail alone: another collection's thumbnail of the same seed stays (0111 D7).
- Review's kicker reads *draft* on a draft from another flow's image, in place of `from FLOW vN`: the draft names no
  source approval now (0111 D6).
- D49 supersedes D38: a control flow's approval is copied once, fields and seeds, naming no source; D4, the data
  flow, the principles, the module map and the README name `withdraw` and drop `--in-step-with` (0111 D8).

## [0.73.1] - 2026-11-06

Gate: local 0m33s · CI not read under mf-ship · 0.73.0: local 0m46s · CI not read under mf-ship

- The Review tab's count reads `--accent-ink`, so it meets 4.5:1 on Latte's app bar, and the themes test holds
  `--accent-ink` on `--ground-deep` in every theme (0110 D1).
- The *Open debt cards* measure reads the primary checkout's `.minions/debt.md`, the file MF keeps, so it reports a
  number again; its id and past records stay (0110 D2).

## [0.73.0] - 2026-11-06

Gate: local 0m46s · CI not read under mf-ship · 0.72.1: local 0m31s · CI not read under mf-ship

- `isekai render --without <runs>/<run-id>/<flow>`, repeatable, takes that run's flow out of a session with no
  request; a damaged approval it names is still refused, and the retry the limit names keeps each one (0108 D1, D2).
- The render quote and its confirmation take `without`, each source names its run, and the job passes each
  photograph taken out to the verb as `--without`; an entry its collection does not hold is refused (0108 D3, D4).
- The Render dialog's photographs are tiles: `×` or `⌫` takes one out and quotes the rest, `h j k l` move by flow, the
  first tile holds the first focus, and a row with none left reads *all removed*; the left-out lines are gone, as the
  dialog shows only what renders (0108 D5–D9).
- D3, D4 and D36, `README.md` and the interface READMEs name `--without` and the photographs the confirmation carries,
  so the docs say what the dialog and the verb do (0108 D10).

## [0.72.1] - 2026-11-06

Gate: local 0m31s · CI not read under mf-ship · 0.72.0: local 0m31s · CI not read under mf-ship

- The browser tests hold two guards no test held: `⇧A` opens no file dialog while Import commits, and Home scrolls the
  focused row into view, so the first row's edge shows the head (0109 D1).
- A copy refused for the target's schema now offers `review --new-version`, which writes a draft when the target
  already holds an approval (0109 D2).
- Latte's and Frappé's `--color-accent` take their theme's accent ink, so the resting accent as text meets AA in
  every Catppuccin theme; Latte's link rule goes, and the theme test checks the accent (0109 D3).
- The UI design spec's state table gains the deleted-render row, and D48's lead drops Latte's link exception, so each
  says what holds now (0109 D4).

## [0.72.0] - 2026-11-06

Gate: local 0m31s · CI not read under mf-ship · 0.71.0: local 0m27s · CI not read under mf-ship

- A render session's estimate takes each image at its recorded median or the configured time per image, whichever is
  higher, and the boot and per-image figures rise to what the slowest card takes: a fast card's medians no longer
  cut a slow card's session short (0107 D1, D2).
- Each render's `runtime` records the name of the first device the endpoint reports, so a later quote can be read
  per card; a report naming no device is read as before (0107 D3, D4, D5).
- D26, the data flow and the UI's design spec state the per-image figure and the recorded device, so the docs say
  what the estimate does (0107 D6).

## [0.71.0] - 2026-11-06

Gate: local 0m27s · CI not read under mf-ship · 0.70.0: local 0m32s · CI not read under mf-ship

- The render stage's `discard_render` deletes one render's image, then its record, then its group once empty, and
  the library's `drop_thumbnails` its cached thumbnails: a render is a likeness, so a failed one leaves (0106 D1, D2).
- `isekai discard <image>` deletes one render and its thumbnails, printing each path deleted, and refuses a path
  naming no render, deleting nothing (0106 D3).
- `DELETE /api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}` deletes that render and its thumbnails in
  the server's process, refused while a render session runs for the collection (0106 D4).
- `⇧⌫` or *Delete* on a render's large view asks *Delete this render?*, *No* first; *Yes* deletes it and opens the
  Hub on its cell; the import sheet's remove hint reads `⌫` (0106 D5, D6).
- D25 takes `⇧⌫` as the large view's Delete; principles' *Known breaks*, the data flow and the READMEs name the
  discard, and the interface README lists staging's per-file `GET` and `DELETE` (0106 D8).
- A deleted render's address says no render is there, not that its record is; the delete is refused while a session
  renders any of its collections; the Hub reads the deleted cell once, so Back keeps the last focus (0106 D4, D6).

## [0.70.0] - 2026-11-06

Gate: local 0m32s · CI not read under mf-ship · 0.69.1: local 0m33s · CI not read under mf-ship

- The Render dialog shows each photograph as a 96×128 thumbnail under its flow, `×N` above one image, 15 then `+n`,
  and the left out dimmed by reason and flow; a run not among the hub's sources falls back to its own photograph,
  and the collections scroll in a max height (0104 D1–D3).
- Review's tag list opens above its input, mirrored, when the room below to the sheet's foot cannot hold it and the
  room above can or is larger, so the last rows' matches stay in view; the keys are unchanged (0104 D4, D5).
- The design spec's J4·1 frame draws the Render dialog with thumbnails by flow, as it now shows (0104 D6).

## [0.69.1] - 2026-11-05

Gate: local 0m33s · CI not read under mf-ship · 0.69.0: local 0m27s · CI not read under mf-ship

- A key's move to the render drawer's first row scrolls it to its top, to its last row to its foot, so the timer
  and Stop show; a grid's first row brings its collection's name into view (0105 D1, D2).
- A key's move to the import sheet's first row of tiles scrolls its body to its top, so the sources' label shows, and
  to its last row to its foot (0105 D3).

## [0.69.0] - 2026-11-05

Gate: local 0m27s · CI not read under mf-ship · 0.68.0: local 0m26s · CI not read under mf-ship

- `isekai migrate` copies each run's per-flow caption and tag lists into `runs/<id>/photo/`, leaving the old files;
  `photo` is no flow, and a run not yet migrated is refused naming the verb (0103 D1–D5). The reader and both
  taggers resolve with no flow (0103 D7).
- BREAKING: `isekai tag` and `isekai caption` take no `--flow` and write `photo/` once for every flow; Prepare runs
  them once per photograph, and every reader takes `photo/`, so no flow borrows another's (0103 D6, D8–D10).
- Review's source pane drops its "· from" heading and `caption_from`: every flow shows the photograph's caption
  (0103 D11).
- D1, D17, D31 and D38 now record `photo/` as the photograph's description, read by every flow; the data flow,
  the module graph, the README and the group READMEs say so and name `isekai migrate` (0103 D12).

## [0.68.0] - 2026-11-05

Gate: local 0m26s · CI not read under mf-ship · 0.67.0: local 0m28s · CI not read under mf-ship

- `config/caption.json` names the reader's model and its briefing, `config/caption.briefing.md`, for every flow; the
  reader and the hosted tagger run that model, and a caption records the new path with the same digest (0102 D1–D3).
- BREAKING: manifest version 5. A flow is `flow.json`, `graph.json` and `schema.json`, and its manifest declares no
  `model`; a version 4 flow is refused naming both versions (0102 D4).
- `conjure-anime-wai` re-pinned in place, format only →
  `8123c38d701748d41e7dc6d9aea2af647c4fbcc24435c2a3c351860f36dc0180` (0102 D5).
- `control-anime-wai` re-pinned in place, format only →
  `a5e41ce47810b0c9d087bae51255ac3c31500e1fd90e97248d9a356241720bcf` (0102 D5).
- `summon-anime-wai` re-pinned in place, format only →
  `0b841d22d5d3e659541c1459d42fdf5281a7c6338a193a04189da199b8f83e47` (0102 D5).
- `summon-flat-anime-wai` re-pinned in place, format only →
  `fa87fed5ff33e169ca94f82740716535679ff0990f0a676bdca9fee33380eec1` (0102 D5).
- `summon-semireal-anime-wai` re-pinned in place, format only →
  `fbed851f8d9b049672cf73004457c5d4b7c4c1948a7935fc7fd9dbf9dc872b70` (0102 D5).
- `summon-vivid-anime-wai` re-pinned in place, format only →
  `f72aa506e5668be9982515654b659e3760ac9e05c71a0d28e533e281468d006e` (0102 D5).
- Docs D14 and D6 name `config/caption.json` for the model and no briefing in a flow; the README, the data flow and
  the pins table follow (0102 D6).

## [0.67.0] - 2026-11-05

Gate: local 0m28s · CI not read under mf-ship · 0.66.0: local 0m28s · CI not read under mf-ship

- The field map excludes every tattoo tag beside `photorealistic`, and no group routes or browses one: a tattoo is
  outside what `summon` preserves. The table is re-derived at revision 4 (0101 D1, D2).
- The tag search skips an excluded tag, and approval and sheet preparation refuse one, naming the tag, its field and
  the fix; a sheet routed by an earlier table can no longer carry one to a prompt (0101 D3–D6).
- Docs D2 names the excluded list's classes and why (0101 D7).

## [0.66.0] - 2026-11-05

Gate: local 0m28s · CI not read under mf-ship · 0.65.0: local 0m29s · CI not read under mf-ship

- Catppuccin's Latte, Frappé, Macchiato and Mocha are token sets beside Nocturne; the billing band, the session tile,
  the drawer's backdrop and the tag cheatsheet read tokens, and a vitest holds each flavour to WCAG AA (0098 D1, D2, D7).
- `⇧T` opens a theme dialog on every screen: each row is drawn in its own theme, a move previews, `↵` keeps and `Esc`
  restores; the browser keeps the choice and paints it before the app loads (0098 D4, D5, D6).
- Docs D48 records that a theme is a token set, chosen in the browser; the design spec names the new tokens, the
  themes and `⇧T` (0098 D8).

## [0.65.0] - 2026-11-05

Gate: local 0m29s · CI not read under mf-ship · 0.64.0: local 0m35s · CI not read under mf-ship

- gpunit moves to `v0.12.0`, whose `volume up` remakes a window volume the provider deleted; the image keeps
  `v0.7.0`'s boot script, its tag pinned on its own, so nothing is rebuilt (0097 D1, D2, D3).
- gpunit's lines reach the log as gpunit writes them, not once its verb exits, so a window being opened shows its
  progress and a server that dies mid-verb keeps what was said (0097 D4).
- A window or render refused for no card in stock or no card that fits leads the drawer's message with that kind,
  quotes gpunit's `refused:` line and names the log; `isekai render` exits gpunit's code, 4 or 5 (0097 D5–D9).

## [0.64.0] - 2026-11-05

Gate: local 0m35s · CI not read under mf-ship · 0.63.0: local 0m32s · CI not read under mf-ship

- A second `×` or `⌫` on a file whose removal is in flight does nothing, so it sends no second removal; the removed
  file's hand-off to its copy and a lost copy's reset are each held by a unit test (0099 D1, D2, D3).
- `⇧A` in the import sheet opens the file dialog, in New collection and Add sources alike, and *Add files…* shows
  its hint, so the sheet takes its files by key too (0099 D4).
- A key's move to the first or last row scrolls the hub or the library to its top or its foot, so *Add sources…*,
  the flow names and *New collection* come back into view (0099 D5, D6).

## [0.63.0] - 2026-11-04

Gate: local 0m32s · CI not read under mf-ship · 0.62.2: local 0m35s · CI not read under mf-ship

- The hub's focused cell grows no line: "prepared · the tick stays" is gone and its `↵` hint sits at the cell's top
  right; the library row draws no chip per flow, though the API keeps each flow's counts (0096 D1, D2).
- The viewer's frame keeps the window's size while an image loads, and its title, without the seed on the hub and in
  the drawer, is one line cut by an ellipsis; Compare's pick stays inside the window, its rows scrolling (0096 D3, D4).
- A flow drafted from a drafted flow follows `tags_from` to the flow that tagged: its sheet is filled and names, as
  `show` does, the list it read, and Review shows that flow's caption and lists, even beside a list of its own (0096 D5).
- Discarding a draft drafted from another flow's image, in a flow holding only it and the sheet drafting wrote, takes
  the sheet and the flow's directory too, so drafting again is one key; the UI's comments say what they decide rather
  than cite a past design's id (0096 D6, D7).

## [0.62.2] - 2026-11-03

Gate: local 0m35s · CI not read under mf-ship · 0.62.1: local 0m30s · CI not read under mf-ship

### Changed

- A test carries a `spec` key per behaviour it holds, or one `spec_exempt`, and vitest's `spec()` takes several
  keys, so a step that adds a behaviour binds it; a new case extends an existing test first (0093 D1, D2).
- The proxy and the shutdown tests run in-process and return to the gate, and the watchdog, bundle-timeout and
  overlap tests wait on events rather than the clock, so no gate test binds a socket or races a timer (0093 D3, D4).
- The browser tests reaching one page merge, each carrying both keys, so a run opens fewer contexts; the drawer's
  width and the pick's width return as steps, and the import holds a removal and a commit in flight (0093 D5).

## [0.62.1] - 2026-11-03

Gate: local 0m30s · CI not read under mf-ship · 0.62.0: local 0m33s · CI none

- Metric scripts under `scripts/metrics/` count the tests, backlog cards, trailers, references, reading set and
  pinned things, each stdlib alone and held by a test, so a change can be read as numbers (0092 D1, D2).
- `metrics/catalogue.toml` names what a change is measured by, and the docs say where it lives; the release commits
  a change's values, so the next version's effect is a number, not a recollection (0092 D3, D4).

## [0.62.0] - 2026-11-03

Gate: local 0m33s · CI none · 0.61.0: local 0m28s · CI none

### Changed

- One `progress` sizes the Prepare bar, the Render bar and the drawer's; Prepare counts each stage's cells against
  its own total, and its bar names the photographs it prepares, so no bar disagrees with another (0091 D1, D2).
- A chosen file leaves an import alone, by `×` or `⌫`, through the reader's `remove`, a copy of it still chosen
  keeping the photograph; the tiles are a grid the keys step, and `↵` opens a staged file full size, so a mistaken
  choice costs no restart (0091 D3).
- The viewer's `↵` toggles fit and full size as a click does, and `j` `k` scroll at full size; the hub's large view
  moves to `⇧↵`, so one key keeps one meaning (0091 D4).
- On macOS Review's panes move by `⌃H` `⌃L` alone, leaving `h` `l` to the pane; `⌃E` `⌃Y` go; ④ is one grid of
  `−` `+` and its slots, and `⇧J` `⇧K` keep the rail's sheet centred (0091 D5, D6).
- The key list is a modal dialog in columns by scope; Compare's pick and the drawer take their widest row's width,
  their long text cut rather than widening them, so neither jumps as the focus moves (0091 D7).

## [0.61.0] - 2026-11-02

Gate: local 0m28s · CI none · 0.60.2: local 0m47s · CI 1m29s

### Added

- `summon-semireal-anime-wai`, flat's face chain with summon's whole prompt, pinned at
  `b96c1df1c1006fbf1f4445d4d52e6d24b5eb34250460dddc977e6d9f7aa2e3f4` (0090 D1).
- `summon-vivid-anime-wai`, flat's face chain with summon's trailer and a negative that refuses muted colour,
  pinned at `76d16cf6ab1139f0985ce9e1f01db957f5817cb7fcd6114709969166edea6850` (0090 D1).
- One style table holds each styled flow to summon (0090 D2).
- The app offers summon, semireal, flat, vivid and conjure; `docs/decisions.md` records them as D46, amends D44, and
  `README.md` and `AGENTS.md` name the new flows (0090 D3, D4).

### Changed

- `summon-flat-anime-wai` is re-pinned at `fd8e9f08364172fa0effe13220134fffe76c5abae50c5cd1c68d31b23bdd81ab`:
  its trailer's `lineart` becomes `anime coloring, colorful`, for brighter colour. Its earlier renders keep the
  old digest (0090 D1).

## [0.60.2] - 2026-11-02

Gate: local 0m47s · CI 1m29s (ci at 8a88389) · 0.60.1: local 0m50s · CI 1m38s

### Fixed

- The stream test reads its first frame before the stream closes, publishing the close to a queue already
  subscribed, so a loaded machine no longer fails it (0089 D1).
- A run file that cannot be read is refused by name with its remedy, so recall and cohort score the other runs;
  evaluation's spec names a scored run by the digest prefix its frame records (0089 D2).
- `.env` is read as the shell reads it — `export`, a trailing comment, an empty value — so a blank line no longer
  overrides an exported key (0089 D3).
- A failed teardown names the refusal that ended the session first, and an unreachable endpoint says a session's
  tunnel may have dropped (0089 D4).
- An upload that fails to be held for any reason, or whose name holds a NUL byte, is refused alone and never
  left waiting, so the rest still commit; the pixel bound's comment says what it refuses (0089 D5).
- Cancel on a flow at its draft changes nothing and says so; with no draft either, it names `review`. A drafted
  approval's cancel names the discard that follows, and draft-from names the held approvals and a way that works (0089 D6).
- The printed-command guard provokes the draft, draft-from and cancel refusals, and checks a `draft` command by its
  images, so a remedy it never saw cannot break silently (0089 D7).
- A slot reads `0144` as the seed `144`, so a repeat is refused there instead of failing every save; a new count
  clears the slots' refusals. The docs say what the Review tab opens and why a repeated seed is refused (0089 D8).
- The bundle-timeout test starts its ceiling once its stand-in is up, and Review's browser tests share their pages,
  so a loaded machine no longer fails the gate and no step spends a page of its own (0089 D9).

## [0.60.1] - 2026-11-02

Gate: local 0m50s · CI 1m38s (ci at eb63832) · 0.60.0: local 0m47s · CI 1m35s

### Added

- `make setup` restores what a fresh worktree lacks, `AGENTS.md` declares it with the run's lines, and the browser
  tests' wait ignores a proxy, so an unattended run starts from tracked files alone (0088 D1, D2, D3).

### Changed

- The changelog's test follows the release: from `0.60.1` a heading's change id and a bullet's section are
  optional, and every earlier heading stays held (0088 D4).
- The rules move out of `AGENTS.md` into `CODING_STANDARDS.md` and `CONTRIBUTING.md`, rewritten for today's cut and
  release, and `ARCHITECTURE.md` maps `docs/`, so review reads real documents (0088 D5, D6).
- `THREAT_MODEL.md` names what is worth protecting, the trust boundaries, the entry points and what is out of scope,
  and `AGENTS.md` makes it mandatory reading, so security review reads a real model (0088 D7).

### Fixed

- The image-phase instructions drop the shell-script syntax check because no tracked shell scripts remain,
  keeping the Docker build check (0088 D5).
- The heading rule names its lower bound, `0.7.0`, in the preamble and test description, so it agrees with
  the formatter and early releases (0088 D4).

### Security

- A ruleset on `main` refuses a force-push and a deletion; a release still pushes to it directly (0088 D8).

## [0.60.0] - 2026-10-27 · 0087-the-fifth-walkthrough

Gate: local 0m47s · CI 1m35s (ci at 7301425) · 0.59.0: local 0m45s · CI 1m16s

### Changed

- A large view opened from the hub keeps the cell’s write order within each approval, so its step and
  position match the hub when seed order differs (0087 D6).

- While a session renders, the Render bar shows its totals and *Session*, naming the images short outside it
  as waiting for the next session; a restored focus on Renders and the hub scrolls to the centre (0087 D1, D2).
- Compare with… is `⇧C`, so a plain letter moves and a command is `⇧` + a letter; the pick captions each tile
  by its version alone and names the focused tile, seed and all, in its head (0087 D3, D4).
- Compare shows the pair alone, each under its flow, version and seed, centred and as tall as the window;
  the per-image lines and the changed fields go, so the images take the room (0087 D5).
- `h` `l` and the arrows on a large view step through the screen it came from — Renders' row across its flows,
  the hub's cell — its head naming the step, `2 of 5`; the design spec draws all of it (0087 D6, D7).

## [0.59.0] - 2026-10-27 · 0086-compare-any

Gate: local 0m45s · CI 1m16s (ci at 10c6078) · 0.58.0: local 0m44s · CI 1m34s

### Changed

- `c` on a large view picks any image of its source in a grid — any flow's, or the photograph — and Compare sets
  the image picked left of the one it started from; *Side by side* `⇧C` folds into the photograph's pick (0086 D1–D6).

## [0.58.0] - 2026-10-27 · 0085-draft-from

Gate: local 0m44s · CI 1m34s (ci at d71f5ab) · 0.57.0: local 0m44s · CI 1m16s

### Changed

- A revision replaces an unedited waiting draft at its number, refusing only one with edits of its own, and a
  draft from an image lists the image's seed, so both writers share one waiting-draft rule (0085 D1, D2).
- `isekai draft --flow FLOW <image>…` drafts any flow from rendered images — its own a revision, another from
  the image's approval — all or none; `revise` and `review --from`/`--version` go, as one act (0085 D3, D6, D7).
- *Draft from this* `⇧D` on the large view and a Renders selection lists every offered flow, the image's own
  first, and drafts through one route, `/draft`; `⇧E`, `⇧F` and Revise's confirm go (0085 D4, D5, D6, D7).

### Fixed

- The pipeline inventory names `draft` and its stage writers, matching the CLI (0085 D7).
- Draft batches check every target sheet and every first sheet's source tags and vocabulary before writing,
  so a later refusal leaves all selected runs unchanged in the CLI and the app (0085 D3, D4).

## [0.57.0] - 2026-10-27 · 0084-flat-summon

Gate: local 0m44s · CI 1m16s (ci at f35f347) · 0.56.0: local 0m47s · CI 1m16s

### Added

- Candidate `summon-flat-a-anime-wai`: summon with InstantID ending at 0.65, `ip_weight` 0.7 and a flat prompt,
  run from the CLI; digest `4be4cf3e72d83a4e98b045ac2e43bcfc725d7c01ecdc9fd87349bff74eab7728` (0084 D1, D3).
- Candidate `summon-flat-b-anime-wai`: A with its hires pass on the plain checkpoint, run from the CLI; digest
  `bf03405951ab62e9bc5e833dc406bc4b9cdad6b3653e7de01f0cd3c72a0e33a6` (0084 D2, D3).
- The flat prototype's photographs: five people, three each, kept under the ignored `.data/` (0084 D4).
- The prototype's sheets: summon's drafts corrected against each photograph, approved, and copied to both
  candidates so the three flows render one sheet (0084 D4).
- The prototype rendered summon and both candidates on summon's seeds in one session, then counted them
  over the cohort and laid them out side by side for the verdict (0084 D4, D5).
- The verdict picks candidate A by eye: flat and still the person, where the photo-trained face encoder
  cannot read flat faces; B's hires pass made no visible difference (0084 D5).
- `summon-flat-anime-wai`: summon in a flat, lined anime look, with InstantID ending at 0.65; candidate A under
  its own name, B deleted; digest `05d62409e518a9446ba046c691ed7e2ba194b609803b12a72e853c4ebd092940` (0084 D6).
- The app offers `summon-flat-anime-wai` as the hub's second column, beside summon and before conjure (0084 D6).

### Fixed

- The flat prototype design records the visual verdict's override, all edited test proofs, and the full
  experiment size so the release record matches the completed work (0084 D3, D5).

## [0.56.0] - 2026-10-27 · 0083-the-multi-batch-render

Gate: local 0m47s · CI 1m16s (ci at f35f347) · 0.55.0: local 0m47s · CI none

### Added

- `render <runs>…` renders every named collection's shortfall in one session on one pod, its limit one boot over
  every collection's images; each collection keeps a record of the shared id and the whole log (0083 D1–D3, D7).
- One quote and one Render dialog cover every collection short of images: a ticked row each, one estimate
  against the ceiling, and `+n in other collections` on the bar (0083 D4, D5).
- The drawer stacks a grid per collection the session renders, each headed by its name, `j` and `k` moving between
  grids and `⇧I` opening the focused image's collection's Renders (0083 D6).

### Fixed

- The records docstring describes the shared session id without citing the unrelated hand-path decision (0083 D3).
- Terminal renders keep their collection traversal in the drawer after disk discovery, even when it differs
  from the Library's name order; older records remain readable (0083 D3, D6).

## [0.55.0] - 2026-10-27 · 0082-the-collection

Gate: local 0m47s · CI none · 0.54.0: local 0m47s · CI 1m09s

### Changed

- A library folder is a collection: `import --collection` with no `--batch` alias, `compare <collection>`, and
  every refusal and help line say so, leaving *batch* free for what one GPU session renders (0082 D1, D2).
- The app calls a library folder a collection: its screens sit under `/c/<collection>/…`, its API under
  `/api/c/<collection>/…`, and Home offers New collection; an old `/b/` address is not redirected (0082 D3).
- The docs call a library folder a collection, and D40 says a batch is what one GPU session renders, so each
  word names one thing (0082 D4).
- The environment template calls the photograph-holding folder a collection, keeping the library placement
  instructions aligned with the app (0082 D4).

## [0.54.0] - 2026-10-27 · 0081-the-fourth-walkthrough

Gate: local 0m47s · CI 1m09s (ci at 3b61916) · 0.53.0: local 0m45s · CI 1m29s

### Changed

- A revision, and a draft *Conjure from this* writes, records the image it came from — flow, version and seed —
  and its approval keeps it, so an edited seed never loses the image (0081 D1, D2).
- Review shows the image a draft records beside the photograph — a revision's, whatever its seeds become, and
  a conjure draft's summon image, headed by its flow, version and seed (0081 D3, D4, D5).

## [0.53.0] - 2026-10-26 · 0080-conjure-without-prepare

Gate: local 0m45s · CI 1m29s (ci at 63d656d) · 0.52.0: local 0m45s · CI 1m29s

### Changed

- The sheet stage fills a flow's sheet from another flow's tag list when told to, recording that flow, so a
  target needs no tagging of its own (0080 D1).
- `review --from` assigns a target with no sheet and fills it from the source's tags before drafting, so a
  conjure draft needs no tick and no Prepare (0080 D2).
- *Conjure from this* is offered on every summon image, assigned or not, and opens an edited waiting draft
  rather than refusing it (0080 D3, D4).
- Review keeps a drafted approval's marks, and shows the source's caption, named as its, where the target
  has none (0080 D5, D6).

## [0.52.0] - 2026-10-26 · 0079-the-session-drawer

Gate: local 0m45s · CI 1m29s (ci at 63d656d) · 0.51.0: local 0m46s · CI 1m24s

### Changed

- The shortcut decision includes `⌃;` among the keys available in text fields, matching the drawer (0079 D3).

- Starting another render closes the previous session's photograph viewer, keeping the drawer usable
  while the replacement record loads (0079 D1, D2).

- The running render opens in a drawer over any screen — on `⌃;`, the app bar's `●` or the Render bar's
  *Session* — and confirming a render opens it over the hub, which keeps its URL (0079 D1–D3).

- The session pages, their routes, the Sessions tab, `⇧S` and the sessions list's endpoint are gone: the drawer
  holds the running render, and a finished one's images are on Renders (0079 D4, D5).

## [0.51.0] - 2026-10-26 · 0078-the-third-walkthrough

Gate: local 0m46s · CI 1m24s (ci at 7300efc) · 0.50.0: local 0m42s · CI 7m25s

### Changed

- The browser guide names Review's flow chooser and `⇧E` for Revise; the walkthrough names Compare's tile
  picker, keeping the instructions aligned with the controls (0078 D9–D11).

- Revisiting an image's waiting revision opens Review directly and preserves its edits, without asking to write
  another draft (0078 D8).

- The hub's row sets its photograph and its renders at the cells' foot, `↵ view photo` in the corner and the stem
  alone; Renders' source cell is its thumbnail; Home's row shows fifteen sources (0078 D1–D3).

- Review reaches its keys from a field: `⌃P` the photograph, or *Side by side* on a revision; `⌃J` `⌃K` the fields
  on macOS; `⌃/` the key list everywhere, replacing `?` (0078 D4–D6).

- An approved revision keeps its image and `was` marks on Review; Revise on an image whose flow holds a waiting
  draft opens that draft instead of refusing (0078 D7, D8).

- With two or more flows waiting, the Review tab is a chooser — a row per flow, its counts and photographs — and
  `Esc` on Review returns to it; `⇧F` is gone (0078 D9).

- The large view's writes take a shifted letter — `⇧E` Revise, `⇧F` Conjure from this, and `⇧E` on Renders;
  *Compare with…* picks in a dialog of tiles, or compares at once; its buttons are a grouped column (0078 D10–D12).

- The Render, Revise and import dialogs are modal: the focus opens on their first control — the Render dialog's
  on *Keep the volume open* — stays inside them, and returns where it was on close (0078 D13).

## [0.50.0] - 2026-10-25 · 0077-conjure-from-this

Gate: local 0m42s · CI 7m25s (build-image at 801ffec) · 0.49.0: local 0m41s · CI 7m25s

### Added

- The review stage drafts a flow from another flow's approval: the fields both hold come from the approval, the
  rest from the flow's own sheet, and the draft names where it came from (0077 D1, D2, D3).

- `isekai review --from FLOW [--version N]` drafts each `--flow` from that flow's approval, the newest unless
  `--version` names one (0077 D4).

- An image's large view offers *Conjure from this* `f`, drafting conjure from the image's approval and opening
  Review, which marks the draft against conjure's sheet, names the approval and offers *Discard draft* (0077 D5–D7).

## [0.49.0] - 2026-10-25 · 0076-the-second-walkthrough

Gate: local 0m41s · CI 7m25s (build-image at 801ffec) · 0.48.0: local 0m41s · CI 7m25s

### Changed

- A render session's record plans each photograph's images per flow, and its page is a grid of flows over the
  photographs, waiting tiles for what is to come, moved by `h j k l` with `↵` opening the row (0076 D7).

- `c` on any large view picks another image of its cell in the viewer, any version or seed; Compare sets the older
  before and names when the seeds differ or the sheets are the same. The Render dialog closes when its page is left
  (0076 D2, D4).

- On macOS, `⌃H` `⌃L` move between Review's panes from a field. On Renders, `h l` step images as the arrows do,
  crossing cells and reaching the source, whose `↵` opens its photograph; `j k` keep the column (0076 D1, D6).

- The hub's source cell is a column — name and file level with the tick line, the thumbnail below — and long
  source and batch names wrap inside their columns. No screen draws a key bar; the app bar's `?` opens the key
  list (0076 D3, D5).

## [0.48.0] - 2026-10-24 · 0075-the-walkthrough

Gate: local 0m41s · CI 7m25s (build-image at 801ffec) · 0.47.0: local 0m42s · CI 7m25s

### Changed

- Home's batch row reads as one header line — name, sources, flow chips and last activity — with its thumbnails
  below at the full width (0075 D1).

- The hub's source cell is its grid's first column: `h` reaches it and `↵` opens the batch's photographs in the
  viewer (0075 D3).

- A rendered hub cell shows every image it holds, each marked with its version; a click or `↵` opens the viewer on
  the newest, whose `↵` opens its large view. Each version's outputs are listed once (0075 D5).

- The hub and Renders keep their focus for the open batch: `Esc` from a large view, the Back button and a tab switch
  come back to the cell or image left, else the first (0075 D4).

- An image's large view offers *Side by side* on `⇧C`: the image beside its run's photograph at equal height (0075 D2).

- Review's rail names each other flow holding unapproved sheets, with how many, and `⇧F` opens the next one's first;
  the design spec draws the walkthrough's screens and one job-strip dot (0075 D6, D7).

## [0.47.0] - 2026-10-24 · 0074-two-job-slots

Gate: local 0m42s · CI 7m25s (build-image at 801ffec) · 0.46.0: local 0m40s · CI 7m25s

### Changed

- The app's job runner holds a Prepare and a render side by side, each refused, stopped and waited for in its own
  slot; stopping the app interrupts both, and each line in a batch's log names its job (0074 D1–D3).

- The event stream's snapshot carries both slots as `jobs`, Stop is `POST /api/jobs/{kind}/stop`, and a running
  Prepare no longer holds Render back (0074 D4).

- Every screen reads its own slot: a hub's Prepare bar its batch's Prepare, the Render bar and the session page the
  render; the hub no longer holds Prepare while a render runs, another batch's Prepare disables it with its reason,
  and the job strip shows each running job (0074 D5).

- The design spec's rule 6 and §8, the READMEs and `docs/data-flow.md` state two job slots; the session outcome's
  comment names its lifetime lock, and the `render.py` row names every importer (0074 D6).

## [0.46.0] - 2026-10-24 · 0073-sessions

Gate: local 0m40s · CI 7m25s (build-image at 801ffec) · 0.45.0: local 0m39s · CI 7m25s

### Added

- `isekai render` keeps its session's record beside the batch's log, `sessions/<id>.json`, from the pod's ask to its
  end: its steps, each image as it lands, and how it ended. `--session ID` names it (0073 D1, D2).

- The app serves a batch's sessions and each one from its records, the running one first; the render job names its
  session, and a window opening that raises marks its step failed rather than running (0073 D3, D7).

- Each batch has a Sessions tab: its sessions listed from their records and a page per session, so a finished one is
  found again. A running render shows on every screen, and the billing alert's way out is `/billing` (0073 D4, D5).

- A session's finished images and the batch's photographs open in the viewer, drawn at the Renders tile size; the
  viewer follows its list as a live session adds to it (0073 D6).

### Changed

- The README, the design spec, Review's comment and the cancel's docstring say what a cancel does: `--from` copies the
  source's newest approval again, and a copy's cancel leaves the sheet on what the flow holds (0073 D7).

### Fixed

- Session ids refuse collisions without losing history; terminal renders stay live across the app, list refreshes
  preserve progress, the viewer keeps image identity, and Billing distinguishes open and unknown states (0073 D8–D11).

- A damaged session record refuses only its own batch, a failed running read is shown as unconfirmed and never hides
  the billing alert, and a sessions folder without hard links or locks refuses before the pod ask (0073 D8–D10).

## [0.45.0] - 2026-10-24 · 0072-cancel-approve

Gate: local 0m39s · CI 7m25s (build-image at 801ffec) · 0.44.1: local 0m38s · CI 7m25s

### Added

- The review stage can cancel an approval nothing was made from, writing back its draft; a prompt, a render group,
  a failure record or a copy in another flow refuses it, naming the way on (0072 D1, D2, D3).

- `isekai approve --cancel` takes each named run's approval back, each run answered on its own; beside
  `--from` it is refused before any run is read (0072 D4).

- Review's approve bar offers *Cancel approve* on an approved sheet, which opens it again, editable; disabled, it
  says why — something made from it, or a render running. A refused discard no longer outlives a reload (0072 D5, D6).

- A copy's cancel deletes it, and its source's refusal names that cancel, so the two no longer send the operator to
  each other; a cancel refused for what derives names a waiting draft rather than its discard (0072 D2, D3).

- A copy cancelled over a flow's own approval leaves that approval standing, and the CLI line and Review's approve
  bar name it, so a sheet still approved after a cancel says which approval it shows (0072 D3, D5).

## [0.44.1] - 2026-10-24 · 0071-the-review-patch

Gate: local 0m38s · CI 7m25s (build-image at 801ffec) · 0.44.0: local 0m40s · CI 7m25s

### Fixed

- The README and Review's comments say what Review does: Approve stays on the sheet, Revise opens its first draft
  with the others of its flow in the rail, and refusals land in the approve bar (0071 D2).

- A test opens a batch's Review address: it lands on its head's sheet, and a batch with none waiting says so
  (0071 D3).

## [0.44.0] - 2026-10-23 · 0070-review

Gate: local 0m40s · CI 7m25s (build-image at 801ffec) · 0.43.0: local 0m39s · CI 7m25s

### Changed

- A batch's Review has its own address, `/b/<batch>/review`, which opens its head; the Review tab counts the
  unapproved sheets, and the hub's *Review next* is gone. Each hub cell carries what its approval lacks (0070 D1, D2).

- Approve stays on the sheet, read-only, and Discard stays too; Review's rail, headed by its flow, lists every
  sheet not yet rendered. Revise opens its first draft, the rest in the rail. An approval waits for a save in
  flight (0070 D3, D4, D9).

- Review's old header is gone: the save and approval times sit in ③'s kicker, every refusal in the approve bar,
  and no file name shows. A revision's photograph and render share one header row at one height; Discard asks
  from the approve bar (0070 D5, D6, D9).

- ④ is one slot per image, a seed or random, in a panel right of the sheet rows; a typed seed sets its slot at
  once, and a seed listed twice is refused, by the slot and by approval (0070 D7).

- Review's photograph opens in the viewer, `←` `→` stepping the rail's photographs, and a revision's render opens
  there too; *Side by side* `⇧C` shows the pair at one height. The photo overlay is gone (0070 D8).

## [0.43.0] - 2026-10-23 · 0069-the-keys

Gate: local 0m39s · CI 7m25s (build-image at 801ffec) · 0.42.0: local 0m36s · CI 7m25s

### Changed

- Every key is declared once in a key store with one listener; none fires in a text field, `Esc` leaves
  the field first, and `?` lists the keys. The shell's keys are `⇧L` `⇧H` `⇧R` `⇧I` `⇧S` (0069 D1–D3, D6, D8).

- Home, the hub, Renders, the large view, Compare and the session declare their keys, each with a key bar:
  `h j k l` move, `⇧N` `⇧A` `⇧G` act, and `e` revises; Renders' `h l` step cells, its arrows images (0069 D4, D6).

- Review moves between the rail, the photograph, the sheet and ④ with `h` `l`, walks each with `j` `k`,
  and steps sheets with `⇧J` `⇧K`; the tag cheatsheet opens on `Mod+K`, which Linux does not take (0069 D4, D5).

- The import sheet, the Render dialog, the Revise confirm and the viewer take the keys over their screen; a
  commit in flight holds the import sheet, its Cancel and `Esc` with it (0069 D4, D7).

## [0.42.0] - 2026-10-23 · 0068-the-store

Gate: local 0m36s · CI 7m25s (build-image at 801ffec) · 0.41.0: local 0m37s · CI 7m25s

### Changed

- The page's job slot, billing and clock live in one Pinia store, `pinia` and `@vue/devtools-api` pinned
  exactly; stopping a job and checking billing are its actions (0068 D1, D2).

- A page holds one event stream, naming its batch and its open import, and opens it again when either
  changes; the hub and the import sheet no longer open their own (0068 D3).

- The open batch's hub, running cells, renders and Render offer live in one store, so Review and Renders
  follow Prepare as the hub does; an offer answered after a newer one is dropped (0068 D4, D5, D7).

- Each upload keeps its own state under the id its upload answers, so two files of one name are two
  tiles; Import seals the reader, so an upload after it is refused rather than dropped (0068 D6, D7).

## [0.41.0] - 2026-10-23 · 0067-hub-and-renders

Gate: local 0m37s · CI 7m25s (build-image at 801ffec) · 0.40.1: local 0m35s · CI 7m25s

### Added

- The hub shows each source's thumbnail, upright, and its size read from its own file, run or none; the
  thumbnail opens the source in a viewer dialog, fitted, a click for 1:1 (0067 D1, D2, D3).

- Home's row shows its first sources' thumbnails, then `+n`, and *New batch* sits in the library's header
  row, or under the privacy line on a first start (0067 D3, D10).

- A Render bar on the hub and Renders counts the images ready to render, the render stage's own count, and
  replaces the header's Render button; a hub opened after a failed Prepare shows its message (0067 D6, D10).

- A running Prepare or Render bar draws a sliding accent line and its running segment pulses; reduced motion
  stops both and the import bar's fill (0067 D9).

### Changed

- A hub cell does its one thing on a click or `↵`: tick, open Review, or open its newest image's large view,
  whose `Esc` returns to the hub; the double-click is gone (0067 D4, D5).

- The Renders grid reads oldest to newest, a row per cell with `vN` badges and a ready tile counting what the
  newest approval lacks; each version's heading moves to its large view (0067 D7, D8).

- A source's thumbnail on the hub and on Renders is a render tile's size, declared once; Home's are three times
  larger, wrapping in a narrow window (0067 D3).

### Fixed

- A damaged version's images stay drawn beside its striped tile, as the grid's focus moves across them; a hub read
  survives an oddly named or vanished render; a photograph is served as its bytes' image type, `nosniff` (0067 D8).

- A click ticks its own hub cell, a discarded Prepare failure stays dismissed, a refused count keeps the Render bar
  with its reason, a damaged large view says so, and a padded render name is no render (0067 D4, D6, D8, D10).

- A checkbox click ticks its own cell alone; Discard dismisses only its own batch's failure, in that page; one
  seed predicate names a render for the stage, `revise` and the app alike (0067 D4, D10).

## [0.40.1] - 2026-10-23 · 0066-the-quick-patch

Gate: local 0m35s · CI 7m25s (build-image at 801ffec) · 0.40.0: local 0m34s · CI 1m12s

### Fixed

- End event streams before the server’s shutdown wait and return quietly on Ctrl-C after cleanup;
  print the volume recovery command when a close fails after its worker ends (0066 D4, D5).

- Prepare shows sheet-completed cells against its accepted total and a ticking elapsed time in the
  strip and bar; reconnects preserve the counts and original start (0066 D3).

- Use singular count labels at one and leave a consistent gap between hub header controls so
  small batches read correctly and the controls stay spaced (0066 D7).

- Correct the UI child-process and shared-work descriptions, and state the Render quote’s image-total
  and limit boundary so its confirmation claim matches the check (0066 D2, D6).

## [0.40.0] - 2026-10-21 · 0065-revise

Gate: local 0m34s · CI 1m12s (ci at abf4e5e) · 0.39.1: local 0m29s · CI 0m55s

### Added

- `review.revise` copies the approval an image was rendered under into the next draft, its seed listed, and
  `review.discard` deletes a waiting draft; approval refuses a draft that would only re-render its approval's
  images (0065 D1, D3, D4).
- `isekai revise <image.png> …` checks every image first, then writes a revision for each or none, and
  `isekai review --discard` deletes a flow's waiting draft (0065 D2, D3).
- The app's API revises a selection of images all or none, discards a waiting draft, heads each version a
  revision or a re-roll of the one it came from, and compares a seed with its newest older version; an
  unedited revision of an image already rendered is refused (0065 D4, D5, D6, D7).
- The app revises from an image's large view and over a selection in Renders, opens Review on each draft with
  the render beside the photograph and a `was` line on every changed field, and Compare shows a seed's two
  versions side by side (0065 D7).
- The stream test closes its helper's broadcast in a `finally`, re-raises the helper's failure and uploads
  only after the snapshot is read; the e2e render test no longer re-proves a disabled Render; the README and
  the data flow describe `isekai revise`, `review --discard` and Compare (0065 D8).
- A revision reads every image's approval before writing any draft, so an unreadable one writes nothing; the
  app refuses an image of a flow this build does not track, and its Discard deletes only the draft the page
  last read (0065 D2, D7).
- Revise knows a run by its directory's identity, refuses a version or seed no run can hold, and ends each
  refusal with a command; the app's Discard asks before it deletes and lands a pending save first, and Ctrl+C
  on a large view no longer opens Compare (0065 D2, D7).

## [0.39.1] - 2026-10-21 · 0064-the-import-sheet

Gate: local 0m29s · CI 0m55s (ci at f76c6dc) · 0.39.0: local 0m30s · CI 1m5s

### Changed

- An upload is answered `202` once its bytes land; the import's reader reads its files one at a time and
  reports each on `/events?staging=<id>`, so a tile shows uploading, waiting, converting, then its result
  and the staged file's preview (0064 D1, D2, D3).
- Home's first start reads as the design draws it: the heading, the privacy line, then *New batch*; with a
  batch, *New batch* stays above the list (0064 D4).
- An approval against a stale draft is proved by its own test, and `tests/test_ui_api.py`'s docstring names
  what it proves and the gate's `uv run pytest` rather than counting (0064 D5).

## [0.39.0] - 2026-10-21 · 0063-render

Gate: local 0m30s · CI 1m5s (ci at 7a9a698) · 0.38.0: local 0m29s · CI 1m0s

### Added

- A draft and its approval carry `renders`, a count and seeds, edited in Review's ④; approval refuses a count
  below its seeds or a seed out of range; `render` takes the listed seeds first, and `generate` with no
  `--count` renders the approval's count (0063 D1).
- `isekai render <runs>` with no request renders what each approval lacks of its count; a run without the flow
  is skipped, and an unapproved flow is left out and named, so a draft holds up nothing (0063 D2).
- A session's limit is `--limit` or an estimate from recorded durations, at least the hold plus five minutes;
  gpunit stops the pod at it, and a render records its `duration`. `gpunit.toml` gains a ceiling long enough
  for a large batch, and an hourly maximum that bounds the price (0063 D3, D4).
- `isekai render --progress json` prints a JSON line per step: the pod, each image of the total, the teardown;
  the prose goes to stderr (0063 D5).
- The render job: `POST /api/b/{batch}/render/quote` quotes what renders and its price at most, and
  `POST …/render` opens the volume, runs `render --limit … --progress json` and closes it unless kept (0063 D6, D8).
- Billing is read from gpunit's `.gpunit/` records: the pod alert, the window's item, the band; `POST
  /api/billing/check` asks gpunit again (0063 D7).
- The hub's Render opens a dialog quoting what renders, the limit and the price at most; its confirmation
  opens `/session`, and the shell shows the billing band and the window's item (0063 D8).
- The Renders view lists each source's approvals newest first with their images, and the large view shows an
  image beside its sheet; thumbnails are made once into the library's `.cache/` (0063 D9).
- Proved on a pod: two images rendered from the app inside their quoted limit, each recording its duration, and
  no pod or volume left after (0063 D11).

### Changed

- `CLAUDE.md`'s cost rule, D26 and D36 follow the quote: a session's limit and price, at most `gpunit.toml`'s
  `ceiling` and `max_hourly`; the README and data flow describe rendering from the app (0063 D10).

### Fixed

- From the proof: Render is disabled on the hub with its reason, the session's clock stops at its end and its
  tiles show the renders, Renders takes arrows and ↵, esc leaves the large view, and the log holds each line once (0063 D8, D9).
- From review: `render` logs `generate`'s lines again; a stopped app closes the window after the teardown, and
  Ctrl-C reaches no gpunit verb; a grown quote is refused; a thumbnail is named by its image (0063 D5, D8, D9).
- From the second review: a confirmation carries the images it quoted, a stopping app says it waits and names
  `gpunit volume down` if the wait runs out, a damaged approval costs Renders only its version, and a render job
  or session that fails mid-way reports it (0063 D5, D8, D9).

## [0.38.0] - 2026-10-21 · 0062-run-flow

Gate: local 0m29s · CI 1m0s (ci at ac379cf) · 0.37.0: local 0m22s · CI 0m35s

### Added

- `isekai import --batch <dir> <file…>` cleans photographs into a batch's `sources/`: no metadata but the
  orientation, colour in sRGB, HEIC and other formats converted; a RAW, multi-image or oversized file is refused
  by name, and each file is verified before it is committed (0062 D1, D2, D3).
- `isekai assign --flow F <source…> [--remove]` ticks a flow as its empty directory in the run, and the hub's
  `POST /api/b/{batch}/assign` runs the same function; an untick never deletes work (0062 D4).
- `tag`, `caption` and `sheet` take `--progress json`: a JSON line per item's start, end or refusal on stdout,
  the prose on stderr, so a job reads a format meant for it (0062 D6).
- Prepare runs as a job: `POST /api/b/{batch}/prepare` checks the model server answers, then runs `tag`,
  `caption` and `sheet` as CLI children per flow; Stop and a server stop interrupt it (0062 D7).
- `GET /events` streams a snapshot of the job slot and the batch's hub, then each change as a stage reports it;
  the server sweeps import's leftover staging at start (0062 D1, D8).
- New batch on Home and Add sources on the hub open the import sheet: files chosen in the dialog upload one
  request each with a bar each, show converted, refused or not cleaned, and Import waits for every file (0062 D9).
- The hub ticks: space or a click assigns a flow, ⇧↑↓ selects rows for a column, and the Prepare bar runs what
  changed, its cells moving live from `/events`; a prepared tick stays (0062 D10).
- The docs describe `import`, `assign`, `--progress json`, Prepare and `/events`; D4 now reads that the UI runs
  stages only as the CLI's children, and D43 records that a source holds pixels and orientation only (0062 D11).

### Changed

- The hub's columns and Home's counts are the flows `config/ui.json` offers, so `control-anime-wai` stays the
  CLI's; a source still carrying metadata is marked not cleaned (0062 D5, D10).
- A refusal that asks the operator to fix something and retry ends *"then try again"*, so the page can show it
  verbatim; D42 records that a new draft starts from the last approval (0062 D11).

## [0.37.0] - 2026-10-21 · 0061-ui-groundwork

Gate: local 0m22s · CI 0m35s (ci at 45babd9) · 0.36.0: none

### Added

- A browser test harness: vitest for the page's composables and Playwright from pytest for the page, both in
  the gate, with `make browsers` fetching Chromium; `ISEKAI_WIRING` serves the surface on the suite's doubles
  (0061 D6, D7).
- `isekai/interface/ui/library.py` reads the library: a folder holding `sources/` is a batch, each batch's row
  carries its counts per flow and its newest file, and each source × flow cell its stage, all from listings
  (0061 D1, D2, D4).

### Changed

- **BREAKING:** `isekai ui` takes no arguments and serves the library `ISEKAI_LIBRARY` names, `~/isekai` by
  default; the page is a shell with Home, each batch's hub and Review, every screen at a URL naming its batch
  and its run's digest, on `vue-router` (0061 D1, D3).
- The hub is a read-only grid of a batch's sources by its tracked flows: each cell's stage track and word, an
  unreadable cell's refusal, arrow-key focus, and ↵ to the cell's Review; ⌥0 and ⌥1 reach Home and the hub
  (0061 D4).
- Review is a queue: *Review next* opens the first flow's unapproved sheets in the hub's order, Approve moves to
  the next and to the hub after the last, and opening a sheet with no draft writes one through `review`
  (0061 D5).
- The design spec is `ui/design/spec.md`, replacing the imported design; D4, D18, D19 and D24 are restated
  for the library, D40 and D41 added, and the README, `CLAUDE.md`, `docs/` and `.env.example` moved onto
  `isekai ui` (0061 D10).

### Removed

- **BREAKING:** the `run-flows` and `compare-renders` skills, whose review step cannot follow the library; the
  verbs and `isekai ui` cover a batch (0061 D9).

### Fixed

- The review page's saving state holds a token per save, so an input switch can no longer silence it; the draft
  `PUT` is kept alive, so an edit pending as the tab closes is sent (0061 D8).
- A bundle build past its ceiling stops its whole process group; a request with no `Origin` is refused unless
  `Sec-Fetch-Site` says it came from the page; a missing caption's command names its runs root (0061 D8).
- A refusal reading the next state after an approval shows in the approve bar instead of being dropped
  (0061 D8).

## [0.36.0] - 2026-10-17 · 0060-the-working-window

### Changed

- gpunit is pinned at `v0.7.0`, and the image adds its `boot.sh` from that tag by checksum: `v0.7.0` makes the
  models volume a window and refuses an older boot script (0060 D1).
- `gpunit.toml` declares a working window's volume, 50 GB for up to 4 hours, in place of a kept one that no
  longer existed; a test holds the pair above the pod's floor, and README, D27 and the pins guide say so
  (0060 D2, D3).
- The pod reads `/dev/shm`'s type from the mount its memory directory's device is, says when it cannot read its
  swap table, and moves on at once from a source that answers 4xx; `provision()`'s stale citation goes (0060 D4).
- `run-flows` opens the window with `gpunit volume up` on the go, and asks *another batch?* before it runs
  `gpunit volume down`; `CLAUDE.md`'s GPU protocol names the volume, its teardown and its ceiling (0060 D5).
- The pod image is re-pinned to `v0.36-rc1`, `sha256:21b715d9…bd9a1d3f`, built from this branch with gpunit
  `v0.7.0`'s boot script and the pod's cards; its build record equals `config/image.json`'s `files` (0060 D6).
- A window on `v0.36-rc1` rendered both flows on a pod; the operator judged it by eye, with no evidence file kept
  and the volume left up for further work (0060 D7).

## [0.35.1] - 2026-10-11 · 0059-the-pod-in-python

### Changed

- `provision.py fetch` lands a manifest's files over `urllib`, walking each entry's sources under unit test; the
  vocabulary, reader and evaluator remedies name it in place of the shell driver (0059 D3).
- `isekai/boundary/pod_start.py` runs the pod's start as tested Python — the volume, the models link, `fetch`, the
  memory checks, then ComfyUI — and also holds on an unread `/dev/shm` type and reports swap (0059 D1, D2, D4, D6).
- The image runs `pod_start.py` beside `provision.py`, without `wget`; the build record refuses a `COPY` it cannot
  read; D35 names the host's swap, and the pins guide rebuilds before it re-records (0059 D1, D3, D7).
- The gate's browser typecheck is `tools/typecheck_ui.py`, its refusals unchanged and under test; no bash is
  tracked (0059 D5).
- The pod image is re-pinned to `v0.35.1-rc3`, `sha256:0f0a8e82…dbcf88ff`, carrying `fetch`'s retry; one
  `isekai render` session rendered both flows on it, the pod read showed memory-only ComfyUI with no metadata,
  and no pod was left (0059 D8, D9).

### Removed

- `start.sh`, `tools/download_models.sh`, `provision.py`'s `plan` and `land` verbs and the tests that read the
  scripts' text: `tests/test_pod_start.py` and `fetch`'s tests hold the same keys by behaviour (0059 D3, D6).
- `tools/typecheck_ui.sh`: `tools/typecheck_ui.py` replaces it (0059 D5).

### Fixed

- `fetch` moves to the next source on a transfer that fails at the HTTP layer, and verifies after the download
  when its pre-flight HEAD does; the build record reads a `COPY` in any case or indent and refuses an `ADD` that
  is not a checksummed URL (0059 D3, D7).
- `fetch` tries a broken transfer again from the same source before moving on: an entry with one source had
  nowhere to fall. Bytes that do not verify still move on at once (0059 D9).
- The build record refuses a `COPY` wrapped straight after its name, and reads one below a comment ending in a
  backslash as Docker does, rather than leaving its file out of the record unseen (0059 D7).

## [0.35.0] - 2026-10-10 · 0058-gpunit-integration

### Added

- `gpunit.toml` declares the render session's GPU — the pinned image, the cards, the floors, the ceiling and the
  volume — and `gpunit` joins the runtime dependencies; `.env` keeps the API key alone (0058 D6).
- `isekai render <runs> <flow>=<count|source> …` runs a whole render session over `gpunit.session()`, with its
  ordering, pre-pod pass, ceiling watchdog and batch log under unit test; a render records the session's image
  (0058 D1–D5).
- `config/image.json` records the SHA-256 of the `Dockerfile` and every file it copies; `tools/image_record.py`
  prints it into `build-image.yml`'s summary, and a test turns red when the tree drifts from it (0058 D10).

### Changed

- The image boots gpunit's `boot.sh -- /start.sh`, added by checksum at gpunit's pin; `start.sh` drops its own
  stop, key and sshd, reads `GPUNIT_VOLUME_*`, ends a hold by exiting, and `exec`s ComfyUI (0058 D7).
- D27, D28, D35 and D36, the README's render path, `CLAUDE.md`'s metered protocol, the pins guide's recipes and
  the run-flows skill describe a session as `isekai render` over gpunit (0058 D9).
- The pod image is re-pinned to `v0.35-rc1`, `sha256:85f4c1c7…ac441f`, built from this tree; one `isekai render`
  session rendered both flows on a real pod through gpunit and left no pod behind (0058 D11).

### Removed

- `tools/stop_pod.sh` and its tests: gpunit's boot script stops the pod (0058 D7, D8).
- `infra/up.sh`, `down.sh`, `pods.sh` and `render.sh` and the tests that read them: `isekai render` and gpunit own
  the session; the remedies, principles and pins guide name `isekai render` and `gpunit.toml` (0058 D8, D9).

## [0.34.2] - 2026-10-09 · 0057-the-removed-key

### Fixed

- A `spec` marker may name a key the living spec holds while an open delta removes it, so a cut that removes a
  requirement leaves the gate green until its build deletes the tests (0057 D1, D2).

## [0.34.1] - 2026-10-03 · 0056-the-evaluation-paydown

### Changed

- `evaluation.json` and `recall.json` name a scored run by its digest prefix, and each table prints the same: a
  run's slug is its photograph's filename, which can be a person's name (0056 D1).
- The evaluation spec gives an empty latest render group its own scenario, and the test proving it is bound to it,
  so the behaviour no longer rides on the latest-group scenario (0056 D2).

## [0.34.0] - 2026-10-02 · 0055-attribute-recall

### Added

- `evaluation/recall.py` counts, per scored field, the approved sheet's tags a render reads back, names each miss, and
  prints a per-flow table from its record alone (0055 D1).
- Recall reads each render with the pipeline's WD14 tagger at its own floor, in the sheet's spelling, and refuses an image
  that does not decode by name (0055 D2).
- `python -m evaluation.recall <runs> [<run>...]` reads every render of every group and seed against its group's approval,
  writes `<batch>/recall.json` and prints the table; the record is refused where git can reach it, and that refusal now
  names the move and the command to run again (0055 D3).

### Changed

- The cohort evaluator ranks the first seed of each flow's latest render group, not the lowest one (0055 D4).
- D39 records that recall uses the sheet's tagger; `evaluation/README.md`, the evaluation spec's header and the
  boundary README name recall and its importers, and the README says every tracked flow names the same model
  (0055 D2, D5).

## [0.33.0] - 2026-10-02 · 0054-the-control-arm

### Added

- A third flow, `control-anime-wai`, is `summon-anime-wai`'s directory with its face dials at 0, held equal to it by a
  test; digest `f44b0f40647d0c51fa0eecab5a501c8f0318992fe8aac631c7a6cd0d81b61f7d` (0054 D1).
- `approve --flow <flow> --from <source> <run>` copies the source flow's latest approval under the flow, validated
  against its schema, and records the source and its version so the two flows share one sheet (0054 D2).
- `generate --seeds-from <flow>` renders each run on its source flow's latest seeds, refuses a run with none before any
  pod, and records the source on each render; `render.sh` takes `<flow>=<source>` beside `<flow>=<count>` (0054 D3).
- D38 records the control flow and the named-source crossing; `evaluation/README.md` gives the control batch's four
  commands, and the README and CLAUDE.md name the third flow (0054 D4).
- `approve --from` copies again once the source is approved again; `generate --seeds-from` refuses an out-of-step copy
  before any pod, and `--in-step-with` does when `render.sh` takes a source and its dependent in one session, source
  first (0054 D5, D6).
- A source with no render, or rendered from an older approval, is fixed by one session naming the flow beside it; a
  damaged approval record under `--seeds-from` is refused by name rather than crashing (0054 D3, D5).

## [0.32.0] - 2026-10-02 · 0053-the-evaluation-mechanism

### Added

- The evaluator ranks a cohort's photographs for each render and counts two hits, its own photograph and its
  own person with the source set aside, beside the hits chance gives; every render is a row (0053 D1, D2, D4).
- The evaluator finds and aligns a face with OpenCV's YuNet and embeds it with SFace, both pinned in its own
  manifest, so the count is not the generator's recognizer grading itself (0053 D3).
- `python -m evaluation <runs> --cohort <dir>` scores a current batch, writes `evaluation.json` beside the runs
  and prints the table; D37 and the measurement principles say why the count is shaped so (0053 D5, D7).
- A render that does not decode is an `unreadable` row and a run whose frame or flows refuse is listed as
  unreadable, so neither ends the batch; a cohort file that is not an image refuses naming it (0053 D1, D5).
- `evaluation.json` names its models and cohort photographs by digest and counts, never names, the runs it did
  not score; it is refused where git can reach it, and a retired flow costs a run only its own renders (0053 D4, D5).

### Removed

- The old evaluator — the canvas, the regions, the guard, the axes, the labels, the baseline and the `[eval]`
  extra — is deleted; the cohort count replaces it and the evaluator adds no package (0053 D6, D8).

## [0.31.4] - 2026-09-30 · 0052-the-paydown

### Changed

- The accepted risks of D6, D27, D35 and D36 are written in their decisions, and the patched module globals and
  `_once`'s transience rule as known breaks, so a reader of a topic finds its risk there (0052 D1, D2).
- `show` lists every failure record under its stage or render group, names each file or directory below a flow
  it does not read, and says when a file declares no kind, so a run is never shown as other than it is
  (0052 D3, D4, D5).
- The image's clone guard refuses an `ADD` from an ssh or scp address, which BuildKit clones as it does a git one
  (0052 D6).
- The review rail's run button reads `in the manifest`, which is what it counts, and the tag-list and tab-close
  comments no longer promise more than the code does (0052 D7).

## [0.31.3] - 2026-09-30 · 0051-the-terse-comments

### Changed

- The run directory's and the shared modules' comments carry no version, change id or design citation; a
  decision in force is named by its id, so a reader follows the reason to `docs/decisions.md` (0051 D1, D2).
- The boundary modules' comments and a tagger refusal carry no version or design citation; the Ollama, reader
  and vocabulary pins name D6, D7 and D23 (0051 D1, D2).
- The stages' comments carry no version or design citation; the untagged sheet, the permanent sheet failure and
  the tag verb's paired lists name D31, D21 and D1 (0051 D1, D2).
- The CLI's, the review UI's and the wiring's comments carry no version or design citation; the runs root, the
  seed and the tagger's declaration name D18, D13 and D31 (0051 D1, D2).
- The render scripts', the image's and the derivers' comments carry no version or design citation; the render
  session, the volume and the image pin name D36, D27 and D28 (0051 D1, D2).
- The suite's comments, docstrings and exemption reasons carry no version or design citation; a test's
  docstring keeps only what it proves (0051 D1, D2).
- CLAUDE.md states the comment rule, and a guard fails on a version, a change id or a design citation in a
  comment, a docstring or an exemption reason; the package READMEs name every importer (0051 D3, D4, D5).

## [0.31.2] - 2026-09-30 · 0050-the-colour-profile

### Changed

- A photograph's upload no longer carries its colour profile or colour hints: they can name the device and hold
  free text, and the endpoint decodes the same pixels without them (0050 D1).

### Fixed

- Each way the upload's strip refuses a photograph it cannot walk is now reached by a test, so none can regress into
  a crash or a whole upload unnoticed (0050 D2).

## [0.31.1] - 2026-09-30 · 0049-pins-guarded

### Fixed

- The image's clone check counts every `git clone`, whatever its flags or host; a bumped source-only package
  fails until its build tools are recorded again, and pins.md names what a backend adds while it builds
  (0049 D1, D2).
- A runtime report in a shape this build does not read is refused, permanent, as the transport refuses any
  such answer, and is not asked again in the session; the caption and tags goldens hold a pinned producer
  (0049 D3, D4).
- The models root resolves from any working directory, anchored like every other root; `up.sh`'s missing-volume
  refusal no longer states a stale download size (0049 D5, D6).
- The clone check also counts a clone behind git's own options and refuses a git `ADD`; a render reads the
  runtime report before it uploads, so a refused report sends no photograph; CI keeps no checkout token
  (0049 D1, D4).

### Added

- `make drift` re-runs the fetching derivers and fails on a diff, and `drift.yml` runs it weekly, so a moved
  source turns something red; `make derive` fails on a diff too (0049 D7).

## [0.31.0] - 2026-09-29 · 0048-the-run-files

### Added

- `sheet` warns when it keeps a sheet filled from a tag list older than the flow's latest, naming both and the
  `--new-version` command: after `tag --new-version`, "already complete" alone hid it (0048 D5).

### Changed

- A run file whose schema names another kind is refused, naming both, before its version is checked: a file
  copied into the wrong place is no longer read as whatever its place implies. A damaged approval is restored by
  hand, never deleted, since no command rewrites it (0048 D1, D2).
- A render's record is `<seed>.render.json`, and a version listing reads only the `draft` and `approved` labels:
  a three-digit seed's record no longer reads as a version (0048 D3).
- `sheet` records a damaged tag list and a tag outside the vocabulary as permanent failures, so its budget
  binds and the refusal names the record and `tag --new-version`, as no sheet exists to edit; an absent tag list
  still records nothing (0048 D4).
- A stage's refusal for a failed later version names its rerun with `--new-version`: the bare command reported
  the version before it as already complete (0048 D4).

## [0.30.4] - 2026-09-29 · 0047-the-refusals

### Fixed

- One flow's refusal no longer drops an input's other flows; `tag` given only untagged flows names `sheet`; a
  render session refuses a batch with a named flow unapproved on any run; a test is demanded only of a living key,
  so a cut adding a scenario stays green (0047 D1, D2, D3, D8).
- `show` marks a frame it cannot read and lists the rest; the Ollama refusals name the pinned files' fetch before
  the build; an artifact the vocabulary manifest does not declare is a refusal, not a traceback (0047 D4, D5, D6).
- The host-key check reads the container log's last lines, keeping the last key line alone; a `since` read follows
  when downloads pushed it out, as reading by `since` first stalled on a live boot (0047 D7).

## [0.30.3] - 2026-09-29 · 0046-the-terse-specs

### Changed

- `CLAUDE.md` states how a spec reads. `agent-skills`, `comfy-transport` and `pod-image` read to it, and the pod
  listing's no-image failure names a live pod, as the listing already drops a terminated one (0046 D1, D2, D3, D4).
- `image-generation` reads to the rule: each requirement one SHALL and one *why*, with its decisions linked and
  diagrams for the render target and a flow's layout (0046 D2, D3).
- `cli` reads to the rule, its Purpose two sentences; a history of the per-flow seam and the render surface gives
  way to the reason each holds (0046 D2, D3).
- `sheet` and `tagging` read to the rule: measured figures and the story of the move from prose to a tag list go,
  and the sheet's fill gains a diagram (0046 D2, D3).
- `caption` and `review` read to the rule: measured scores and costs go, and the review's copy-then-approve layout
  gains a diagram (0046 D2, D3).
- `model-provisioning` reads to the rule, its stray closing tag gone; each rule's reason leaves its SHALL paragraph
  and its scenarios, and the provisioning hold gains a diagram (0046 D2, D3).
- `run-directory` and `field-map` read to the rule, and the gate holds it: a spec naming a version, a change id or a
  commit, or with a line past 120 characters but a title, fails the suite (0046 D2, D3, D5).

## [0.30.2] - 2026-09-29 · 0045-the-spec-bound

### Fixed

- The prefix-collision scenario has its test, and a scan no one answers has its own scenario and tests;
  the hold's test checks that the hold ends in the pod's stop (0045 D3, D4, D5).
- The gate checks every spec↔test binding: each scenario key has a test, each marker names a key, and each
  test carries one marker, counting an active change's deltas; `CLAUDE.md` names the check (0045 D1, D2, D6).

## [0.30.1] - 2026-09-29 · 0044-the-session-proved

### Fixed

- The pod listing fails on a repeated cursor or an `isekai` pod with no image, and lists only this image; a
  session `up.sh` refused leaves a listed pod, sweeping only after a lost create (0044 D1, D2).
- `README.md` names the pod check, the catalogue, the sweep and the stop timer. `0.30.0` gains its `### Security`
  heading, an exception to append-only, and a bullet outside a section is refused (0044 D3, D4).
- Image `v0.30-rc2` is proved on a pod: both flows render, and the pod stops itself with its own key, whose scope
  is its own pod. The live read of the pod's log and a refused key's endless retry are carded (0044 D5).

## [0.30.0] - 2026-09-29 · 0043-the-session

### Security

- `up.sh` places a pod only on a host that can render, and refuses beside a recorded or listed `isekai` pod;
  `down.sh` removes every `isekai` pod, so none bills unseen (0043 D1, D2, D3).
- A pod stops itself 45 minutes after it boots, and every hold ends in that stop, so a pod bills bounded with
  the laptop gone. ComfyUI starts without RunPod's key (0043 D4, D5, D6).
- `docs/decisions.md` records `render.sh` as the render session and the bounds that hold it; `CLAUDE.md`'s
  teardown rule names `down.sh`'s sweep and the pod's own stop (0043 D7).
- A pod boots image `v0.30-rc2`, built on request from this version's tree, so it carries the stop. It replaces
  `v0.30-rc1`, built before the boot's end and the stop's retry changed in `start.sh` and `tools/stop_pod.sh` (0043 D8).
- The live acceptance of `v0.30-rc1`, a render boot and a stop boot, is deferred to the next version: RunPod had
  no capacity. One boot placed a host within the floors but got no SSH address (0043 D9).
- A boot that ends, ComfyUI exiting included, stops the pod rather than restarting with a fresh ceiling; the stop
  retries until it succeeds; and a session whose create was lost still sweeps with `down.sh` (0043 D3, D4, D6).

## [0.29.1] - 2026-09-29 · 0042-the-rebuild

### Security

- An upload spools to memory, and a pod holds on a `/dev/shm` that is not a tmpfs or not read. The image, now on
  plain Ubuntu with CPU onnxruntime, carries the telemetry switches; its build tools are checked by hash
  (0042 D1, D2, D3, D4, D5).

### Changed

- `docs/pins.md` holds the build tools by hash, the privacy principle names its new tests, and 0.26.1 names its
  append-only exception (0042 D5, D6).
- A pod boots image `v0.29.1-rc1`, built on request from this version's tree, so it carries the rebuild (0042 D7).
- One session on `v0.29.1-rc1` rendered both flows from memory. DWPose's box detector now runs on OpenCV, not
  onnxruntime, as the CPU package lists no GPU provider; accepted until an evaluation on more photographs says
  otherwise (0042 D4, D8).

## [0.29.0] - 2026-09-28 · 0041-the-right-machine

### Security

- A pod is created only beside a models volume large enough for the manifest, and with its libraries' telemetry
  and update checks off, so the machine rendering a likeness reports to no one (0041 D3, D4).
- `up.sh` checks a pod's host key against the fingerprint the pod printed, and keeps it for the strict tunnel; a
  mismatch, or no fingerprint in time, refuses and tears the pod down, so only the pod gets a photograph
  (0041 D1, D2).
- The privacy principles enter `docs/principles.md`, and `docs/decisions.md` records that renders stay on a pod
  and that the pod's operator is a trust boundary, accepted knowingly (0041 D5).
- One session rendered both flows through the checked host key and the strict tunnel, on a pod created with
  its telemetry switches set (0041 D6).

## [0.28.0] - 2026-09-28 · 0040-the-pod-image

### Security

- The image ships no SSH host key: each boot makes an Ed25519 key, serves with it alone and prints its fingerprint.
  ComfyUI writes only to memory and saves no metadata, and holds on too little memory; the environment now installs
  before the node clones (0040 D1, D2, D3, D4).

### Changed

- A pod boots image `v0.28-rc1`, built on request from this version's tree, so it carries the key and memory
  changes (0040 D5).
- One session on `v0.28-rc1` rendered both flows, a rotated photograph upright among them: the pod made its own
  host key, ComfyUI wrote to memory, and no render carried a text chunk (0040 D6).

## [0.27.0] - 2026-09-28 · 0039-the-photo-metadata

### Security

- A photograph can be stripped to the blocks that decode its pixels, colour profile and orientation, by a byte
  walk that never re-encodes; one it cannot walk to its end is refused (0039 D1, D2, D5).
- The render uploads the stripped photograph under its name, and the run's copy keeps its bytes; the transport
  takes a name and bytes (0039 D3, D4).
- A JFIF or Adobe header is cut to its fixed fields, so a thumbnail never leaves, and assembly walks the photograph,
  even under a prompt already on disk, so one the strip refuses is refused before any pod boots (0039 D1, D5).

## [0.26.1] - 2026-09-28 · 0038-the-changelog

### Changed

- Every version rewritten terse, the one stated exception to append-only: Keep a Changelog sections only, each
  heading from `0.7.0` naming its change, and the preamble holding the rules only (0038 D1, D2, D3, D5, D6).
- `CLAUDE.md` states the changelog's rules, no code, doc or README cites it, and `tests/test_changelog.py` holds
  both (0038 D6, D7, D8).

## [0.26.0] - 2026-09-28 · 0037-the-boundaries

### Security

- The ComfyUI transport ignores an exported proxy and bounds every wait; a malformed prompt id is refused
  (0037 D1, D2, D3).
- An upload's boundary is random and its names escaped, and an endpoint's error text keeps printable characters
  only (0037 D4, D5).
- The review surface refuses a damaged draft, sheet, caption or tag list by name, with a shell-quoted fix that
  works under any runs root, and refuses a malformed draft update (0037 D6).
- A run's frame names its photograph by one plain filename and carries its digest, and the photograph may not be
  a symbolic link (0037 D7).
- A render session's watchdog ends with it, its tunnel keeps its own host keys, and its checks bypass any proxy
  (0037 D8, D9, D11).

## [0.25.1] - 2026-09-27 · 0036-the-prose

### Changed

- No intimate tag, rating term or per-tag count from the operator's sheets stays in tracked prose; the archive and
  this file are edited, a stated exception (0036 D1).
- `docs/decisions.md` D33 records that isekai restricts no content; the operator answers for what renders
  (0036 D4).
- `docs/pins.md` stops overstating the reader's and the image's pins (0036 D5).
- The teardown and port messages name the right fix (0036 D6).
- `summon-anime-wai`'s graph placeholder is `photo.jpeg`, re-pinned in place; no submitted graph moves.
  `summon-anime-wai` → `96c605821e68a8ac2f1c7a60807cfcfb4c3658ae4112cc84d21a00bf39f3e698` (0036 D7).

## [0.25.0] - 2026-09-27 · 0035-the-flow-skills

### Added

- `compare` verb: writes `compare.html`, each photograph beside its flows' renders, and prints its path (0035 D2).
- `infra/render.sh`: one render session that assembles first, rents, renders each flow, halts at the pod ceiling,
  and tears down on every exit (0035 D3).
- The `run-flows` and `compare-renders` skills: an agent runs a batch to the comparison page, stopping for the
  approval and the go, and never reports a pod id (0035 D1, D4, D6).

### Fixed

- onnxruntime's telemetry is disabled, so `tag` no longer connects out or aborts at exit (0035 D5).

## [0.24.1] - 2026-09-27 · 0034-runpod-rest-v2

### Changed

- `up.sh` creates and `down.sh` deletes on RunPod's REST v2, trying each GPU type in order (0034 D1, D2, D3).
- Only a 204 tears down; a 404 keeps the record files and asks for the RunPod MCP's confirmation (0034 D5).
- Every RunPod call is bounded and reads its key from a file descriptor, never `argv` (0034).
- A create whose outcome is unknown says a pod may exist, and names the check (0034 D4).

## [0.24.0] - 2026-09-27 · 0033-pin-and-record

### Added

- `docs/pins.md`: what each pin buys, where it is declared and checked, and how it moves (0033 D10).

### Changed

- CI and the toolchain are pinned: actions by commit, the runner, Node and uv (0033 D1).
- The image is built on request from pinned inputs into a locked environment, and reports its digest (0033 D2).
- BREAKING: a pod boots only the digest `config/image.json` pins; `RUNPOD_IMAGE` goes (0033 D3).
- `caption` and `tag` refuse a reader model that no entry in `config/reader.json` pins (0033 D4).
- Every artifact records what shaped it: sampling options, floor, flow digest, sheet, image and runtime
  (0033 D5, D6).
- A boot prints when each step begins (0033).

## [0.23.0] - 2026-09-26 · 0032-the-tag-verb

### Changed

- BREAKING: a flow's manifest declares `"tagger": true | false`, and `MANIFEST_VERSION` moves to 4 (0032 D1).
- Both flows re-pinned in place, format only. `conjure-anime-wai` →
  `f2bd3202079b1288068aed7ccf57e2b6b0e3b9a1db037973b4be99f83bf22a1f` (0032 D1).
- BREAKING: `caption` writes the prose only, and a new `tag` verb writes both tag lists (0032 D2).
- A flow that declares no tagger gets a sheet with every field empty (0032 D3).
- The review surface shows a missing caption with the command that writes it (0032 D4).

## [0.22.9] - 2026-09-26 · 0031-the-backlog

### Changed

- The retry rule is stated once, in `run._spent`, and the drifted documentation is corrected (0031 D2, D3).

### Fixed

- An endpoint answer in the wrong shape is refused permanent, and a history that is not an object no longer polls
  forever (0031 D1).
- A key the `review`, `approve` or `sheet` stage reads from a run file is refused by name when missing or mistyped
  (0031 D1).
- Approval takes the draft lock, and never guesses a draft unedited from a missing or damaged source (0031 D1).
- A damaged `run.json` names a remedy that works (0031 D1).

## [0.22.8] - 2026-09-26 · 0030-the-defects

### Fixed

- An unreadable run file is refused by name, with a remedy that deletes it, and `show` marks it (0030 D1, D5).
- A failure record's attempt is the highest recorded plus one, so a deleted record is never overwritten (0030 D2).
- One definition of the current draft: a stale draft neither re-opens an input nor is approved (0030 D1, D4).
- The transport's failure carries its kind: a 4xx is permanent, a 5xx or a closed tunnel transient (0030 D3, D6).
- Every printed stage command names its run, so a pasted remedy acts (0030 D1, D2).

## [0.22.7] - 2026-09-26 · 0029-the-tree

### Changed

- The files the pipeline reads move to `config/`, and the derivers and operator scripts to `tools/`
  (0029 D1, D3, D4).
- The evaluator is a top-level `evaluation/`, run as `python -m evaluation` (0029 D1, D2).
- `make derive` re-runs every deriver in dependency order (0029 D6).
- The image's paths are checked statically (0029 D5).

### Removed

- The licence record `scripts/eval_licences.md` and its requirement; the AGPL guards stay (0029 D10).
- `probe/`, the loader probe (0029 D9).

## [0.22.6] - 2026-09-26 · 0028-the-file-shapes

### Changed

- `isekai/foundation/artifacts.py` is the run directory's contract: each file kind's shape, name and version, with
  one typed `read` and `write` (0028 D1, D2, D3, D4).
- Every run file is read and written through the contract, and golden files pin each kind's bytes
  (0028 D5, D8, D9).

### Removed

- `SCHEMA_VERSION`, `envelope` and `read_artifact` (0028 D7).

## [0.22.5] - 2026-09-25 · 0027-the-seams

### Changed

- The `Makefile` is the gate's one declaration; `.minions/minions.toml` goes (0027 D1).
- The review UI reads the encoder window from the server's token budget (0027 D2).
- `tests/test_layers.py` holds that imports point down, and `foundation` imports nothing above it (0027 D3, D6).
- Pin verification belongs to `boundary/provision.py`, and the ComfyUI transport is `boundary/comfy/`
  (0027 D7, D9).
- The approval state moves from the review UI into `pipeline/review.py` (0027 D11).

## [0.22.4] - 2026-09-25 · 0026-architecture-in-the-repo

### Changed

- Code, tests and spec preambles say what the code does; no behaviour changes (0026 D1).
- `docs/` holds the architecture: `principles.md`, `decisions.md` and `modules.md`, with `docs/arc/` flattened in
  (0026).
- `CLAUDE.md` keeps only process, and imports `docs/principles.md` (0026 D8).
- `README.md` stops restating the architecture and links `docs/` (0026 D10).

## [0.22.3] - 2026-09-23 · 0025-running-the-flow

### Changed

- The negative prompt is quality-only and lives in the flow alone; each graph's negative node is emptied, and both
  flows are re-pinned (0025 D1, D2).
- `dependencies = []` retires: the tagger's and the UI's stacks are declared, so the gate stops removing them
  (0025 D3).
- The `-S` guard is narrowed, and falsified against a declared dependency (0025 D4).
- `## Quickstart` is rewritten as `## Running a flow` (0025 D5).

### Fixed

- The re-pin record test can fail for a re-pin (0025 D2).
- The tagger's refusal names `uv sync`, not a removed extra (0025 D3).

## [0.22.2] - 2026-09-22 · 0024-the-documents

### Added

- `docs/arc/`, where the architecture is drawn: the module graph and the data flow (0024 D3, D4).
- Scenarios for the behaviour `0.22.1` shipped unbound, repaying its `spec_exempt` markers (0024 D7).

### Changed

- Every claim the repository makes about itself is checked against the tree, and quantities leave the docs
  (0024 D1, D2, D6).
- `CLAUDE.md` holds agent instructions only; how the system works moves to `docs/arc/` (0024 D3).
- An input re-opened with `review --new-version` is editable on the surface again (0024 D5).

### Removed

- `isekai/README.md`'s edge table: `docs/arc/` owns the module graph (0024 D4).

## [0.22.1] - 2026-09-22 · 0023-backlog-paydown

### Changed

- `num_ctx` is pinned in both hosted option maps (0023 D8).

### Removed

- The `vite` dev-server proxy, which the `Host` guard turned into a trap (0023 D3).

### Fixed

- A manifest missing a dial its roles read, or naming a node its graph lacks, is refused at load (0023 D4).
- An unreachable endpoint is recorded `transient`; rendering's budget stays one (0023 D11).
- One flow's malformed sheet, or one unreadable photograph, no longer costs the rest of the batch (0023 D1).
- An overlapping draft `PUT` answers `409`, and approve stops when the write it waits for was refused (0023 D6).
- Every command a refusal prints is one the parser accepts (0023 D1).
- The UI bundle is rebuilt when anything it is built from changes, and the build is bounded in time (0023 D1).
- The hosted tag panel shows each tag once (0023 D7).

### Security

- The review surface validates `Host` and `Origin` on every request (0023 D3).

## [0.22.0] - 2026-09-22 · 0022-one-arm

### Changed

- BREAKING: `summon-anime-wai` and `conjure-anime-wai` replace the three flows; a flow's name carries its base
  (0022 D5, D6).
- BREAKING: the `hosted` block goes; a required top-level `model` replaces it, and `MANIFEST_VERSION` moves to 3
  (0022 D1, D2, D4).
- `CliFailure` becomes `StageFailure`, and the shared run names move to `foundation/run.py` (0022 D12, D13).

### Removed

- The `claude` arm: `isekai/boundary/claude_cli.py`, both reader registries and `tests/test_isolation.py`
  (0022 D16, D18).
- `sheet.briefing.md`, from every flow (0022 D9).

## [0.21.0] - 2026-09-21 · 0021-sheet-from-the-tagger

### Added

- `field-map`: one authored table giving each tag one primary field, checked at load (0021 D4, D9, D19).
- `scripts/derive_field_map.py`, an offline authoring aid for the table (0021 D15).
- A read-only field cheatsheet on `Option+Space`, served by `GET /api/fields`, and `Option+F` for the photograph
  (0021 D11, D13, D14).

### Changed

- The sheet comes from the local tagger's list through the field map; an absent `wd14/` refuses naming `caption`
  (0021 D5, D21, D24).

### Removed

- Both sorters, the free-text mapping cascade and their scenarios (0021 D20, D23).

## [0.20.0] - 2026-09-21 · 0020-readable-caption

### Added

- `caption` also writes a local WD14 tag list and a hosted JoyCaption one, beside the prose (0020 D1, D7, D8).
- `isekai/boundary/wd14.py`, the local tagger behind a `tagging` extra, verifying its pinned digests first
  (0020 D9, D17, D19).
- The review surface shows the caption a sentence to a block, with both tag lists beneath (0020 D2, D10, D13).
- The gate type-checks the browser half, and CI restores its toolchain (0020 D22).

### Changed

- The hosted tag list is filtered to the vocabulary before it reaches the page (0020 D29).

### Fixed

- `isekai ui` rebuilds a stale bundle (0020 D28).

## [0.19.0] - 2026-09-20 · 0019-open-models

### Added

- `isekai/boundary/ollama.py`: open models behind a local Ollama read and sort, with no `claude` needed and no
  proxy in between (0019 D1, D4, D5).
- A flow may declare the models its first two stages call, and `flows/summon-open-v1/` does (0019 D2, D3).
- An unreachable host or an absent model refuses without spending an attempt (0019 D9).
- A manifest key this build does not read is refused by name (0019 D12).

## [0.18.0] - 2026-09-19 · 0018-review-ui

### Added

- `isekai ui <ids…> --flow F`: stage ③ in a browser, a Vue app served by FastAPI beside the CLI (0018 D1, D2, D8).
- Editing with autosave, undo, a keyboard model, tag autocomplete and a token budget per field (0018 D4).
- Approval is terminal in the browser, and a run manifest sums up the batch (0018 D5).
- The bundle is built on demand, and a `ui` extra pins the server stack (0018 D12).

### Changed

- Each living spec gains `## Purpose` (0018 D9).

### Fixed

- The run-root containment guard compares directories, not path text (0018 D10).

## [0.17.0] - 2026-09-18 · 0017-conjure

### Added

- `flows/conjure-v1/`: a render from the sheet alone, no photograph, added without code (0017 D1, D2, D3).
- Its schema is chosen by vocabulary depth, and its dials are `summon`'s less the identity ones (0017 D4, D6).

## [0.16.0] - 2026-09-17 · 0016-flow-registry

### Added

- `--flow` is required and repeatable on every stage verb, resolved against `flows/` before a run opens (0016 D6).

### Changed

- BREAKING: a flow is flat files with an eight-key `flow.json` that pins its models by digest (0016 D1, D3, D4).
- BREAKING: the run layout is input above flow, and the sheet stage writes one sheet per flow (0016 D5, D6).
- BREAKING: the run id's separator is an underscore (0016 D10).
- `validate` moves to `shared/fields.py`, and no stage imports another (0016 D8).

### Fixed

- A manifest declaring the photograph on one side only is refused at load (0016 D9).
- Resume no longer assumes a render is a PNG (0016 D11).

## [0.15.0] - 2026-09-17 · 0015-arc-alignment

### Changed

- The package becomes group directories, each with a `README.md`; the CLI moves to `interface/cli.py`, and
  `provision.py`, which the image follows, to `boundary/` (0015 D2, D3, D11).
- `show.py` becomes `run_view.py`, `photo.py` becomes `image.py`, and `write_atomically` is its own module
  (0015 D4, D6).
- The repository-root anchors are pinned by a test before anything moves (0015 D7).

## [0.14.0] - 2026-09-15 · 0014-delete-the-old-path

### Added

- The target ceiling is restored to the surviving render path (0014 D4).
- `--runs` refuses a root inside the working tree (0014 D7).
- `infra/up.sh`'s readiness wait is bounded, and tears the pod down on timeout (0014 D10).

### Changed

- `.data/` is the one root anything is generated into; `outputs/` is gone (0014 D7).
- `isekai/workflow.py` becomes `isekai/photo.py`, without injection (0014 D3).

### Removed

- BREAKING: the old render path, `convert.py` and its CLI; `python -m isekai` is the one entry point (0014 D1).
- The model artifacts only the old graph used, from the manifest (0014).

## [0.13.0] - 2026-09-15 · 0013-walking-skeleton

### Added

- `python -m isekai`, a second entry point with the verbs `caption`, `sheet`, `review`, `approve`, `generate` and
  `show`; `convert.py` is untouched (0013 D1, D2).
- The run directory, `.data/runs/<photo-id>/`: the photograph copied in, artifacts numbered and never overwritten,
  and a failure recorded beside its artifact with its kind (0013 D4, D5, D14).
- `caption` reads a photograph into prose, and `sheet` sorts the prose into a versioned schema mapped onto the tag
  vocabulary, both through a locked-down `claude -p` (0013 D6, D8).
- `review` copies a sheet into a draft, and `approve` validates the draft and renames it, recording whether a human
  edited it (0013 D3).
- `generate` renders an approved sheet through a flow under `flows/`, declared and pinned by equality; the prompt is
  assembled locally before any endpoint (0013 D12, D13).
- The tag vocabulary is provisioned from its own pinned manifest, and one module derives every manifest (0013 D9,
  D10).

### Removed

- The absent-models preflight: no endpoint lists a volume, so it could only give a false guarantee (0013 D15).

### Fixed

- `outputs/` and `.inputs/` are gitignored again, held by a test (0013 D14).
- `generate` assembles the whole batch before renting, renders only with `--server`, and refuses a run approved for
  nothing (0013).
- The sorting briefing's examples use the vocabulary's spellings, so `count` and `gaze` map to tags (0013).
- `infra/up.sh` sends the GPU preference as a list, not one enum value (0013).

## [0.12.0] - 2026-09-07 · 0012-identity-evaluator

### Added

- `evaluate.py`, a second entry point off `convert.py`'s import graph: face, pose and hair-colour axes and a
  face-location guard, which rank and never grade (0012 D1, D5, D12).
- `run.json` records the photograph's digest, the base, the working resolution, the pod image, the ComfyUI
  commit, and each variation's seed, graph digest and dials (0012 D4, D14).
- `--fixed-dials` renders at the graph's own dials, and `--cn-strength` sets the identity node's keypoint dial
  (0012 D3, D6).
- The evaluator's models are pinned in `scripts/eval_models.json`, a sibling of the graph's manifest, with every
  licence recorded (0012 D16, D18).
- The guard ships box IoU as its authoritative method, chosen by measuring both (0012 D9).

### Changed

- The anime-face detector is `deepghs/anime_face_detection`, MIT: the AGPL one named publishes no ONNX (0012 D19).

## [0.11.0] - 2026-09-06 · 0011-converge-paydown

### Added

- `infra/up.sh` refuses a pod with no network volume named, and the pod checks its volume's capacity (0011 D5).
- A provisioning abort holds the pod for a bounded time and leaves a failure marker on container disk (0011 D6).
- Measuring a photo refuses past stated ceilings on the target, a header dimension and the header walk (0011 D8).
- `provision.py` refuses an escaping destination, an unpinned source and an empty entry before any byte moves
  (0011 D7).
- The base checkpoint's digest is derived from Civitai's record, not transcribed (0011 D13).
- CI refuses a manual image tag that is `latest` or malformed (0011).

### Changed

- ComfyUI's core is pinned to the commit the release-candidate image ran (0011 D3, D4).
- The graph↔manifest binding keys on a census of node classes, not a name suffix (0011).

### Fixed

- A rotated PNG is measured as the loader transposes it, as a JPEG already was (0011 D11, D12).
- The pose-grid sentence is corrected: `DWPreprocessor` works at its own resolution (0011 D9).

## [0.10.0] - 2026-09-05 · 0010-illustrious-base

### Added

- An `ImageScale` node sizes the photo to a working resolution derived from its own header (0010 D2).
- A release-candidate image tag for metered phases; `:latest` stays the released one (0010 D8).

### Changed

- BREAKING: the base is WAI-illustrious-SDXL v17.0, fetched from mirrors and trusted by the digest Civitai
  publishes, with its publisher's prompts (0010 D1, D4).
- The graph stops CLIP at the second-to-last layer, as the publisher's samples do (0010 D6).
- The probe's dials and every ControlNet are kept, and the dials are pinned by the suite (0010 D7, D9).

### Removed

- `1girl` leaves the positive prompt; gender comes from the identity node's face embedding (0010 D5).
- Animagine XL 4.0 leaves the manifest once the swap is proven (0010 D3).

### Fixed

- A rotated JPEG is measured as the loader transposes it, and a deep frame header is read, not refused (0010 D2).

## [0.9.0] - 2026-09-05 · 0009-pinned-provisioning

### Added

- `scripts/models.json`, a pinned and checksummed manifest of every model the graph needs, derived by
  `scripts/derive_manifest.py` (0009 D5, D15).
- `isekai/provision.py` decides skip, fetch or abort per entry, hashes a file already present, and lands a transfer
  only once verified (0009 D4, D14).
- A test binds the graph to the manifest, including the files preprocessors fetch for themselves (0009 D6).

### Changed

- `scripts/download_models.sh` is a `wget` driver over the manifest, walking its fallback sources; the `hf` CLI goes
  (0009 D2, D3, D16).
- The volume mounts at `/runpod-volume`, and the models directory is one symlink into this project's namespace
  (0009 D8, D9).
- The annotator checkpoints move onto the volume, and a provisioning abort holds the pod open (0009 D7, D17).

## [0.8.0] - 2026-09-04 · 0008-one-path

### Changed

- BREAKING: one path, renamed to nothing: `workflows/pipeline.json`; `--model`, `--workflow` and `--prompt` go
  (0008 D1).
- BREAKING: `-o` names a directory; each run writes a timestamped one with its renders and a `run.json` (0008 D4).
- BREAKING: every variation's seed is derived from `--seed`, variation 0 included (0008 D5).
- The positive prompt is pinned by equality in the suite, and `arms crossed` leaves it (0008 D6, D7).
- `CLAUDE.md`'s metered-work rule names who creates, tears down and confirms, and when a human go is back (0008 D10).

### Removed

- The `qwen`, `animagine` and `animagine-i2i` paths, the registry, the fixtures and every idle seam (0008 D2, D3, D9).

## [0.7.0] - 2026-09-01 · 0001-mf-standard

### Added

- The OpenSpec tree, and `spec` and `spec_exempt` markers binding every test to a scenario (0001).
- A root `Makefile` with a `gate` target that CI runs, `.python-version`, and this file (0001).

### Changed

- The gate config moves to `.minions/minions.toml`, and `CLAUDE.md` and `README.md` are rewritten (0001).

### Fixed

- `--variations` no longer bills identical renders on a model with no mutation, and zero is refused (0001).
- `--seed` and `--denoise 0.0` are no longer discarded, and `mutate` refuses a linked dial by name (0001).

## [0.6.0] - 2026-08-15

### Added

- `--denoise`, `--cfg` and `--ip-weight`, range-checked and applied before the jitter.

### Changed

- The jitter is relative to each dial's base value.

## [0.4.0] - 2026-08-04

### Added

- `--seed` and `--variations`, through a mutation seam with an injected `random.Random`.
- The `animagine-i2i-cn` model: `animagine-i2i` with a tile, OpenPose and lineart ControlNet stack.

## [0.3.0] - 2026-07-31

### Added

- The `animagine-i2i` model: img2img from the photo, with `denoise` as the identity-versus-style dial.

## [0.2.0] - 2026-07-31

### Added

- `--model {qwen,animagine}`, the `animagine` model with InstantID, and a fake transport for an offline suite.

## [0.1.0] - 2026-07-28

### Added

- `convert.py`, a stdlib-only CLI that drives a ComfyUI workflow, and the container image CI publishes.
- Pods created and deleted by `infra/up.sh` and `infra/down.sh`, with models downloaded on boot.

### Fixed

- Blackwell GPUs run the image: PyTorch is pinned to a cu128 build.
