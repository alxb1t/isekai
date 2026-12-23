# Decisions

The choices in force today, each with its reason and the change that made it. A decision states a
choice and why; it never repeats a value a file already declares — it names the file instead. When a
change overturns a decision, it edits this page; the change's own `design.md` keeps the history.

## The product

### D0 · Self-hosted, open-source, open models

**The product is self-hosted, open-source, and runs on open models only.** No SaaS and no closed
provider API: every model it runs is open-weight, on hardware the operator controls — a local model
server, a rented GPU. The repository is public, under Apache-2.0.

- **Why:** learning to run the whole stack is the point, and a closed API would hide exactly the part
  worth learning.
- **Made by:** the project's founding decision.

### D29 · What `summon` preserves

**Identity is face, hair, clothes and pose, held together. A tattoo is outside it.**

- **Why:** these are what a viewer checks first. The graph carries the face and the pose, and the
  approved sheet's tags carry hair and clothes
  ([D10](#d10--the-face-and-the-pose-are-carried-by-the-graph)). A tattoo is local and arbitrary;
  neither holds it, and bundling it would make every version a research version. A tattoo is added by an edit
after the flow ([D51](#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)); the flows carry no ink.
- **A look may dress the person:** the gothic flow's draft rules set its clothes on the draft, where Review
  shows them and the operator changes them
  ([D79](#d79--a-flow-offers-models-and-the-approval-picks-one)). The approved sheet's tags still carry what is
  rendered.
- **Made by:** the project's founding decision; `0119`, `0213`.

### D30 · A public repository, for learning

**The deliverable is a public repository, not a hosted service. Its payoff is learning and a
portfolio piece, not product polish.**

- **Why:** a portfolio piece is read, not signed up for, and tuning comes after the stack runs
  end to end.
- **Made by:** the project's founding decision.

### D33 · The operator decides what is rendered

**isekai places no restriction on content: no filter, no rating tag, no safety terms in the negative.** The operator
writes the positive prompt by approving the sheet, and answers for what renders — as JoyCaption reads without
restriction.

- **Why:** self-hosted, private by default, open models on the operator's own machine and pod
  ([D0](#d0--self-hosted-open-source-open-models)).
- **Made by:** `0036`.

## Stages and verbs

### D1 · Stage ① is two independent verbs

**`tag` writes the WD14 tags, then the JoyCaption tags; `caption` writes the prose. Each writes only its
own artifacts, and each tagger's refusal is collected on its own. Both write the photograph's, under
`photo/`, once for every flow.**

- **Why:** the sheet reads WD14's tags, so its input must not wait on Ollama. `tag` is the sheet's input
  and `caption` is the reviewer's aid, and neither needs the other.
- **`--new-version`** re-produces only what its own verb writes.
- **`prepare`** runs `tag`, then `caption`, per photograph, then its sheets; each refusal costs only its own
  step, so a caption's never holds back a sheet.
- **Made by:** `0020`, `0032`, `0103`, `0116`.

### D2 · A table fills the sheet

**The sheet is filled from WD14's tags by one authored table, `config/field_map.json`, read from tag to
field. No model decides a sheet.** No tag on its excluded list — `photorealistic` and every tag containing
`tattoo` — reaches a field: no group holds one, the tag search skips one, and approval and sheet preparation
refuse one.

- **Why:** WD14's tags are all in the vocabulary, because its label file *is* the vocabulary, and a table
  cannot invent a tag. The router placed 73% of the tags offered, and 90% of those survived review.
- **Why those excluded:** neither describes the person: `photorealistic` is how a picture was rendered, and a
  tattoo is outside what `summon` preserves ([D29](#d29--what-summon-preserves)). A sheet routed by an earlier
  table may still hold one, so approval refuses it rather than routing alone.
- **Made by:** `0021`, `0101`.

### D3 · The hand path stays

**`review` and `approve` stay working verbs.** The review UI is the guided path; the hand path stays. The Render
dialog's removal is `render --without`, so a session the page starts is one the terminal can run.

- **Why:** deleting it would make stage ③ a single point of failure for the whole pipeline.
- **Made by:** `0018`, `0108`.

### D4 · The UI runs stages only as the CLI's children

**The browser runs a stage only as the CLI's own verb, a child of the server, save the sheet a draft from
another flow fills; the acts in it that spend are Render's confirmation, after its quote of image total, bake total
and limit, and the video dialog's confirmation, after its quote of video count and limit.**
Prepare is `prepare` run as one child, each photograph through `tag`, `caption` and its sheets in turn,
Render is `render` between gpunit's `volume up` and `volume down`, and a video session is `render --videos` between
the video project's. Every other write goes through the function that owns it: a draft, its edits and an
approval through `review`'s, a tick through the run's `assign`, a source through import, a deleted render, its edits and their
thumbnails, and the approvals, drafts, sheets, source copies and own copies of the photograph's description its last
render leaves, through the foundation's `delete_render` and `delete_edit`, and a target's first sheet, when it is drafted from another flow, through `sheet()`,
which `interface/drafting.py`'s `draft_across` runs in the server's process before the draft, and an edit request through the edit stage's own function.
A video is queued by `video`, a failed one queued again by `video --again`, and a queued one taken back or a finished
one deleted by `discard`, each a short child the server waits for, apart from the jobs.

- **Why:** the CLI is the one path, so a stage the page starts is exactly the stage the terminal runs,
  and a write no stage owns would give a run file a second author. `draft_across` is the sequence
  `draft --flow` runs too, so the in-process fill is still the terminal's path; it is free, and it
  refuses before it writes. Spend behind a web page is bounded by what the operator read: the
  confirmation carries the quote it showed and the photographs taken out of it, and a quote grown since is
  refused. The quote compares
  image total, bake total and limit, not source or approval identity; the video quote compares video count and limit,
  not which videos.
- **Made by:** `0018`, `0061`, `0062`, `0063`, `0080`, `0106`, `0108`, `0111`, `0112`, `0114`, `0116`, `0120`, `0122`, `0181`,
  `0208`, `0209`, `0210`.

### D42 · A new draft starts from the last approval

**Where a flow has an approved sheet, a new draft is copied from that approval, never from the sheet the
machine wrote.** The approval is left as it was. A revision of an image is copied from the approval the
image was rendered under, newest or not.

- **Why:** a correction starts from the last thing a person agreed with. Starting again from the machine's
  sheet would throw away every edit the operator made before.
- **Made by:** `0013`, `0065`.

### D78 · A video is requested free, and lives and dies with its render

**A video is requested with `isekai video`, free and local, from a render or a baked edit's image. It is kept beside its
render, in the render's group, as `<seed>.video-<k>.*`, and it is deleted with the image it was made from. What shapes
its clip is a flat directory under `videos/`, pinned by its digest as an edit's is, save `motions.json`, which the digest
leaves out. The app queues one by running `video`, queues a failed one again by `video --again`, and takes a queued one
back or deletes a finished one by `discard` ([D4](#d4--the-ui-runs-stages-only-as-the-clis-children)). It serves a made
one's clip from that file, whole or by byte range, for its player.**

**The motion picks the recipe, `loop-wan` by default, and `--recipe` names one for a prompt of one's own. A loop's
finish fades its end into its start, and `oneway-wan`'s fades nothing.**

**`isekai render --videos` makes it, in a session of its own
([D36](#d36--a-render-session-is-isekai-render)). A video has a length in whole seconds, 2 to 10, and a loop's 2 to 5;
a record without one reads as 5. A clip of 5 s or less is one pass, kept as `<seed>.video-<k>.raw.mp4`; a longer one is
a chain of equal segments, each kept as `<seed>.video-<k>.raw-<n>.mp4` before anything reads it, the next started from
the last frame of the one before. The clip is finished on this machine, a chain joined first, and every raw is deleted
once the video is written. A video the endpoint fails is recorded `failed`, and waits; a session resumes a chain at the
first segment not kept.**

- **Why:** a paid clip needs a request that costs nothing and cannot be wasted, so a request that would repeat one is
  refused and a failed one waits for a person to queue it again ([D21](#d21--retries-follow-what-can-fail)). A video
  holds a likeness, as a render does, so a delete that left it behind would leave that likeness
  ([D50](#d50--the-last-render-takes-its-approval-and-a-flow-holds-only-its-own-files)). A clip is paid for when it
  lands: kept first, it survives a fault on this machine, and the next session finishes it free. A motion only words
  the prompt, and a record keeps the whole prompt, so retuning one leaves a queued video current. A motion is written
  for one shape of clip, a loop or a one-way move, so choosing it leaves nothing else to get wrong. The model is trained
  on 5 s, so a longer clip is a chain, and each segment is paid for when it lands, so each is kept on its own.
- **Made by:** `0206`, `0207`, `0208`, `0209`, `0211`, `0212`.

## Models

### D5 · One arm

**JoyCaption reads the photograph and WD14 tags it, both on this machine. No hosted provider.**

- **Why:** [D0](#d0--self-hosted-open-source-open-models) — and the sheet needs nothing a closed
  model offered: the router places 73–77% of the tags with the local tagger and the table alone.
- **Made by:** `0022`.

### D6 · Ollama at a fixed local address, on a checked model

**Ollama is reached over plain HTTP at a fixed local address, never through a proxy, and the model
`config/caption.json` names is checked against `config/reader.json` before its first call.** The address is a constant, with no
flag and no environment variable. The call uses Ollama's own `/api/generate`, which carries the sampling
options the OpenAI-compatible endpoint cannot. Ollama's own record of the model must name the model and
projector files the manifest pins, or the call is refused and spends no attempt.
The ComfyUI transport ignores the environment's proxy the same way.

- **Why:** a photograph's destination must not be changeable by accident — an exported `http_proxy`
  once sent every photograph off the machine. An alias is a name the runtime resolves, and the files
  behind it shape the prose, so a caption can claim a pin only once those files are checked.
- **Accepts:** whatever holds port 11434 receives the photograph; nothing probes that it is Ollama.
  Reopen when a listener that is not Ollama is seen there, or the address stops being loopback-only.
- **Made by:** `0019`, `0033`, `0037`, `0052`, `0102`.

### D7 · WD14 is one artifact in two files

**WD14's model and its label file are pinned to one revision and verified together before the first
inference** — `config/vocabulary.json`.

- **Why:** row N of the label file names output N of the model. A pair from two revisions mislabels
  every tag, silently.
- **Made by:** `0020`.

### D8 · The base

**Every flow draws on the Illustrious family, and WAI-illustrious-SDXL is the shipped flows' base.** A flow on
another family is a new flow, named for that base ([D15](#d15--a-flow-is-named-for-what-it-is)). The checkpoint
and its digest belong to each choice a flow offers, so a flow may offer another Illustrious checkpoint
([D79](#d79--a-flow-offers-models-and-the-approval-picks-one)).

- **Why:** the sheet's tags are how a render is steered, so the base's grasp of tags is the ceiling. Its
  LoRA ecosystem is what keeps the style library and a character LoRA within reach.
- **Made by:** `0010`, `0213`.

### D37 · The evaluator's encoder shares no pin with the generator

**The evaluator finds, aligns and embeds a face with models only its own manifest pins,
`evaluation/eval_models.json`, and refuses to score when a destination or a digest there is one
`config/models.json` carries too.**

- **Why:** the identity adapter is trained to satisfy the generator's own recognizer, so a count on that
  recognizer is the adapter grading itself. A different encoder has different blind spots.
- **Made by:** `0053`.

### D39 · Attribute recall uses the sheet's tagger

**Attribute recall reads each render with WD14, the tagger whose tags fill the sheet, at the same floor, and
counts the approved sheet's scored tags it reads back.**

- **Why:** the sheet's vocabulary is that tagger's label set, so only it answers in the sheet's own words, and
  the same floor asks whether the render would put the tag on its own sheet. The generator is not trained to
  satisfy it, so this is not the case D37 guards against.
- **Accepts:** its blind spots are on both sides: a tag it cannot see is neither asked well nor read well.
  Reopen when a tag set a second tagger shares with the vocabulary exists.
- **Made by:** `0055`.

## The render

### D9 · Composition comes from noise

**The photograph never enters the latent: the render starts from an empty latent at full denoise.**

- **Why:** seeding the latent with the photograph blurred every render — linework came out about ten
  times weaker than the photograph's own. Starting from noise clears the style bar three times over.
- **Made by:** `0013`; `0014` deleted img2img.

### D10 · The face and the pose are carried by the graph

**The face and the pose are carried by the graph — InstantID's face embedding, OpenPose's pose — never
by words in a prompt. Hair and clothes are carried by the approved sheet's tags. A flow that takes no
photograph makes no identity claim.**

- **Why:** a face cannot be described into a render, so the embedding carries it and the pose leg carries
  the body. Hair and clothes are what tags name well, and a person corrects them at review.
- **Made by:** `0013`, `0017`.

### D11 · The photograph is scaled once

**The photograph is scaled once, before any node reads it, from its own header. It is refused past the
aspect limit, never clamped.** The numbers are `shared/image.py`'s.

- **Why:** every node must see one pixel grid, and no node can work out the size itself. A clamp would
  distort the aspect ratio.
- **Made by:** `0010`, `0011`.

### D12 · The flow owns the prompt's fixed words

**The quality words and the negative prompt belong to the flow, and a model the flow offers may replace
them; the subject's tags come from the approved sheet.**

- **Why:** the prompt's fixed words are part of the flow's pinned configuration, changed only by a new
  flow or a recorded re-pin. A choice's words are in the same manifest, so they are pinned with it, and the
  first choice's equal the flow's own
  ([D79](#d79--a-flow-offers-models-and-the-approval-picks-one)). The subject is the person's, corrected at
  review.
- **Made by:** `0016`, `0025`, `0213`.

### D13 · The seed reproduces the graph, not the pixels

**The seed is recorded, and `--seed` reproduces the submitted graph, not the pixels.**

- **Why:** GPU computation does not promise bit-identical output, and identity does not need it to. One
  integer is the whole reproducibility contract.
- **Made by:** `0013`.

### D45 · A repeated seed is refused on every read

**An approval listing a seed twice is refused wherever `renders_of` reads it: render, the library and the review
UI.** One written before `v0.44`, when a slot could hold `0144` beside `144`, reads as damaged; the way on is a new
draft, approved without the repeat.

- **Why:** a seed listed twice renders one image twice. Reading an old repeat leniently would be a second rule for
  one file, and a change to what is rendered.
- **Made by:** `0089`.

## Flows

### D14 · A flow is one flat directory

**A flow is one flat directory of named files — `flow.json`, `graph.json`, `schema.json` — and it
shares nothing with another flow.** An edit is not a flow: it lives under `edits/`
([D51](#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)). A model added to a flow is a re-pin of that
flow, named in the changelog; another look is a new flow.

- **Why:** the pin covers only the files directly in the directory, so a nested file would escape the
  freeze. Sharing nothing means a change to one flow can never change another. The models a flow offers are
  in its manifest, so one added moves its digest
  ([D79](#d79--a-flow-offers-models-and-the-approval-picks-one)).
- **Made by:** `0016`, `0022`, `0102`, `0119`, `0213`.

### D15 · A flow is named for what it is

**A flow's identifier is `<verb>-<style>-<base>`, with `-v2` added only for a second generation of the
same combination. The base is the model family: `wai` for the WAI checkpoint, `ill` for the Illustrious
family, where a choice may name its own checkpoint or LoRA.**

- **Why:** the base is in the name because other bases are candidates. A name describing the
  implementation behind a flow, rather than the flow, stops meaning anything when that implementation
  changes.
- **Made by:** `0022`, `0213`.

### D31 · A flow declares whether it is tagged

**`flow.json` declares `"tagger": true | false`, and the sheet reads the declaration.** `tag` names no
flow; `sheet` fills an untagged flow's sheet with every field empty, for a person to fill, and Prepare tags a
photograph only for a flow that declares `true`.

- **Why:** flows that need no tag list are coming. A boolean, not a list of taggers: `tag` runs both
  together, so a list would declare a choice no flow makes.
- **Made by:** `0032`, `0103`.

### D38 · A control flow is its subject with the face chain at zero

**Superseded by [D49](#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once) in `0111`: a copy
no longer names its source, and no check holds it to its source: a `T=S` render reads the source's seeds when it runs.**

- **Made by:** `0054`, `0103`; superseded by `0111`.

### D49 · A control flow is its subject with the face chain at zero, copied once

**`control-anime-wai` is `summon-anime-wai`'s directory with `ip_weight` and `identity_cn_strength` at 0, held equal
to it by a test. `approve --from` copies `summon`'s approval once — its fields and its seeds — and records neither
the source flow nor its approval; a draft from another flow's approval is taken once the same way; the copy names
the target's own sheet, filled first where it holds none, and a draft from another flow's image holds a copy of that
image in the target's `sources/`. A stage reads another flow's work only when the operator names it as a source; the
photograph's description is every flow's (D17).**

- **Why:** the floor is the same sheet and the same noise with the face mechanism off. The copy lists the source's
  seeds; a `T=S` render reads the source's latest seeds when it runs, and the copy's fields follow the source's only
  when `approve --from` is run again. A copy naming its source kept the source's approval from being cancelled or
  deleted with its renders.
- **Made by:** `0054`, `0103`, `0111`, `0112`.

### D50 · The last render takes its approval, and a flow holds only its own files

**Deleting an approval's last render deletes that approval, its prompt, its failure records, in its render group too,
and its source copy, every older approval with no render — a group of failure records alone is none — and the
newest's waiting draft; nothing goes back to a draft. A flow left with no approval keeps only its directory, its
assignment: its sheets go too, and so does its own copy of each kind of the photograph's description that `photo/`
holds, every numbered list of it, so an own caption older than the newest, which `isekai migrate` never copied, is
lost; `photo/`'s stay (D17). No file of one flow names a file of another. Deleting a render also deletes every edit of its seed, and their chain
([D51](#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)).**

- **Why:** the operator deletes a render to be rid of it; an approval, a draft or a sheet left behind kept the Hub and
  Review offering what was deleted, and a reference into another flow breaks when that flow's work goes, and a
  failure record or a flow's own description left behind kept its folder from emptying.
- **Made by:** `0111`, `0112`, `0114`, `0119`.

### D51 · An edit is one flat directory, pinned by its digest

**An edit is one flat directory under `edits/` — `edit.json` and `graph.json` — named `<what>-<base>`, and a test
holds its digest against a pin and a recorded entry as it does a flow's. An edit's image is written beside its
source, in the render's group, as `<seed>.edit-<k>.png`; no edit is a flow, and no run-level directory holds one.**

- **Why:** a flow takes one photograph and gates on a sheet, and an edit takes a finished render and a composite.
  `Run.flows` reads every run-level directory as a flow, so an edit kept there would be read as one; the group
  already holds a render's files, and the next free `k` chains edits.
- **Made by:** `0119`.

### D52 · The tattoo library is kept whole until a tattoo is removed

**An upload is a folder `.tattoos/<name>/` of the library, outside every collection: `design.png` upright with no
metadata and at most `long_side` of `config/tattoo.json` on its long side, `tattoo.json` and `outline.json`. A cut is a
tattoo with no `design.png`, whose record names the run digest of the photograph it is cut from and whose size is that
photograph's; it is the folder `.tattoos/.cuts/<digest>/<name>/` and serves only that photograph's renders. A name is
one tattoo on a render: it is found by the render's digest, an upload refuses a name any cut holds, and a cut refuses
an upload's name and a cut of its own photograph's. A tattoo is removed by `DELETE /api/tattoos/{name}`, and no route
renames one. A baked edit keeps its own copy of what it was placed with, so a removal changes no edit. The photograph
a cut is taken from, and every tattoo, stays on this machine.**

- **Why:** one tattoo is an input for many renders in many collections, so a folder in a collection would copy it. The
  ink of a cut is already in the photograph's pixels, so copying the photograph would only keep a likeness twice. A
  cut carries its photograph's light and angle, so it is kept by that photograph and no other render lists it. A test
  cut and a tattoo kept by mistake must be able to go, and nothing reads the library back once an edit is baked, so
  removal costs no edit; the name a removal frees can be kept again.
- **Made by:** `0121`, `0126`.

### D53 · A placement is recorded beside its edit

**A bake is recorded as `<seed>.edit-<k>.placement.json` beside its edit's record, written by the edit stage with the
composite and never an image: the tattoo, the mode, the image it is placed on, the outline and tone, a copy of the
stage-1 pairs it used, its own pairs, the limb and the exclusions. A tattoo's stage-1 pairs are the tattoo's, kept per
photograph in `.tattoos/<name>/stage1/<digest>.json` as the page sends them; the stage-2 or direct pairs, the limb and
the exclusions are held by the page until the bake writes them.**

- **Why:** a bake is a request the render session fulfils, so its record sits where the edit's does and goes with it.
  Stage 1 depends on the tattoo and the photograph and not on the render, so a second render of one photograph
  needs only its own stage; the record's copy keeps it whole when those pairs change later. A draft file for the
  held work is a later change, when losing it on a leave is missed.
- **Made by:** `0122`.

### D54 · Automatic pairs run on the operator's machine and are kept nowhere

**The pairs stage 2 proposes are found by DWPose and SAM 2.1 on the operator's machine, in the server's process, over files
pinned in `config/placement.json` and fetched by `make setup`; each file is digest-verified before a session opens, and a
proposal is an answer to one request, never a stage, an artifact or a file. The operator accepts or corrects it, and a
placement records only the pairs the operator holds ([D53](#d53--a-placement-is-recorded-beside-its-edit)).**

- **Why:** a proposal is a guess the operator reads before forward, so it is no run's output and nothing in a
  run directory could hold it truthfully. The models are the tagger's precedent
  ([D7](#d7--wd14-is-one-artifact-in-two-files)): the gate never fetches, a missing file refuses by naming
  its fetch, and the entry point loads no package for them
  ([D20](#d20--the-entry-point-loads-no-third-party-package)). The pod image takes no part.
- **Made by:** `0123`.

### D57 · The white point is the prototype's percentile

**The automatic white point is the `white` percentile, per channel, of the lit pixels inside the outline, compared with
nothing; an outline with no lit pixel is refused, naming the fix.**

- **Why:** the prototype proved it on a blackwork sleeve, and a check that compared the point with the skin beside
  the outline refused that sleeve. A fill read as its own white point shows in the ink view, which is where the
  operator judges it and widens the outline over the skin.
- **Made by:** `0132`.

### D44 · A flat flow is summon with the face chain ending early

**`summon-flat-anime-wai` is `summon-anime-wai`'s directory with InstantID ending at 0.65 of the steps, a lower
`ip_weight`, and `flat color, cel shading, anime coloring, colorful` in its trailer and `realistic, photorealistic,
3d, semi-realistic` in its negative, held equal to it otherwise by a test; `config/ui.json` offers it in the app.**

- **Why:** the face is set in the early steps and the style in the late ones, so ending the face chain early
  keeps the person and frees the look from InstantID's photographic shading. The cohort count cannot judge it:
  its photo-trained encoder does not read flat faces, so the flow was chosen by eye.
- **Made by:** `0084`, `0090`.

### D46 · A semireal and a vivid flow are flat's face chain in other looks

**`summon-semireal-anime-wai` is flat's directory with summon's whole prompt, and `summon-vivid-anime-wai` is flat's
directory with summon's trailer and `realistic, photorealistic, 3d, semi-realistic, monochrome, greyscale, muted
color` in its negative; a test holds each equal to summon but for that style, and `config/ui.json` offers both.**

- **Why:** flat kept the person but lost colour, and the prompt was the cause, not `lineart` or the early end of the
  face chain. Each look was chosen by eye on the operator's photographs, as flat was, because the cohort count
  cannot judge a stylised face.
- **Made by:** `0090`.

### D79 · A flow offers models and the approval picks one

**A flow's manifest lists the models it offers, the first the default, and the rules a draft starts by. The
draft and the approval carry the pick as an optional `model`, and the render applies the choice and records it.**
A choice names its checkpoint, its LoRA, its prompt words and its dials; a choice that cannot resolve is
refused at load, and an id the flow does not offer is refused where it is written or read. A choice that names no
LoRA, in a flow whose graph has the `lora` role, is **loaderless**: the render leaves the loader out and each input
that read it reads the checkpoint.

- **Why:** a look that is a LoRA or another checkpoint was a new flow, and one hub column per style with the
  model chosen per approval keeps the columns few. The pick follows `renders`, the one per-approval choice
  there already is: the draft's file sets it, and an approval that names none renders the first choice, so an
  older approval renders as before ([D32](#d32--a-run-files-version-moves-only-when-an-old-file-could-be-misread)).
  A draft's rules are applied where it is first written, so Review shows them and the approval records what was
  rendered.
- **Accepts:** a draft the rules changed reads as edited. A style flow renders on a pod only when the image
  holds its models, or a Civitai file lands for it ([D80](#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
- **Made by:** `0213`, `0216`.

## Runs

### D16 · A run is keyed by the photograph's bytes

**A run's id is a prefix of the photograph's digest plus a readable slug. Opening the same photograph
again resumes the same run.**

- **Why:** the photograph is the one thing every flow shares, and its bytes are what identify it. A
  renamed file is the same run; a re-exported one is not.
- **Made by:** `0013`, `0016`.

### D17 · Input above, flow below

**`runs/<input>/photo/` holds the photograph's caption and tag lists, read by every flow;
`runs/<input>/<flow>/<stage>/` holds each flow's own work.**

- **Why:** one briefing, one model and one pinned tagger read a photograph alike, so its description is
  written once; a flow still adds one subtree, and reads another's work only when the operator names it
  ([D49](#d49--a-control-flow-is-its-subject-with-the-face-chain-at-zero-copied-once)).
- **Made by:** `0016`, `0103`.

### D18 · Runs stay out of what git tracks

**Everything a run produces lives in its runs root — `.data/runs` by default, which git ignores. A runs
root inside the repository must sit under `.data/`; one outside it may sit anywhere. The library
`isekai ui` serves, `ISEKAI_LIBRARY`, is held to the same rule, and so is each collection's `runs/` in it.**

- **Why:** a run holds a copy of the photograph, so a person's likeness is in it by construction.
  Anywhere else inside the repository, those files would be one `git add` from being published.
- **Made by:** `0014`, `0018`, `0061`.

### D32 · A run file's version moves only when an old file could be misread

**A key that only records is added under the kind's current version, as optional. A key whose meaning
changes is a new key.** A version moves only when a file written before the change could be misread by a
reader after it.

- **Why:** moving a version makes every existing file of that kind unreadable, so a run in progress could
  not resume. A record key cannot be misread by its absence; a changed meaning can, which is why the
  render's `sheet` replaced `sheet_version` rather than redefining it.
- **Made by:** `0033`.

### D40 · A collection is a library folder holding `sources/`

**A folder in the library is a collection when it holds `sources/`; its runs root is `runs/` beside it. No
file records a collection, and a dot-folder is never listed; `.tattoos/` is a dot-folder of the library,
never a collection
([D52](#d52--the-tattoo-library-is-kept-whole-until-a-tattoo-is-removed)). Every figure the UI shows of a
collection — its counts, each cell's stage — is a listing read on each request. A batch is not a folder: it is the
photographs one GPU session renders.**

- **Why:** layout alone decides, so no marker file can disagree with the disk, and a stage is a
  directory listing already. The operator never types a path: the collection is in the URL. *Batch*
  names the set a session renders, so the folder needs a word of its own.
- **Made by:** `0061`, `0082`.

### D43 · A source holds pixels and orientation only

**Import writes into `sources/` a JPEG or PNG carrying its pixels and its orientation, and nothing else:
no location, camera or time, its colour in sRGB.** Each file is verified by the strip's own walk before
it is committed; one that cannot be cleaned is left out unless the operator imports it as it is, and the
hub marks it. A tattoo is cleaned as a source is, and bounded to its long side
([D52](#d52--the-tattoo-library-is-kept-whole-until-a-tattoo-is-removed)).

- **Why:** a library holds personal photographs, and every run copies its source, so metadata kept at
  import is metadata kept everywhere. A profile dropped without conversion shifts every colour.
- **Made by:** `0062`.

### D65 · A run is a folder holding its frame file

**A run is a folder of a runs root that holds its frame, `run.json`, as a file. `runs_in(root)` lists the runs of a root by id and `run_at(root, id)` returns the run a folder names; both are in `isekai/foundation/rundir.py`, and a front end reads them through `isekai.foundation.run`. A site that lists or finds a run calls them and tests no frame of its own.**

- **Why:** the front end's sites each asked of a folder whether it was a run, in their own words, so a change to the rule was an edit in each. The library passes its separator filter to `runs_in` as `named`, so a folder with another name is never probed, and keeps its key; the hub is unchanged.
- **Accepts:** resume and evaluation differ by design. Resume's `_run_for` finds a run by its photograph's digest and passes over a folder with no frame, so `open_run` writes one in place. Evaluation's `runs_in` lists every folder holding anything named `run.json`, so a frame that is no file is a run that does not read and its renders are unreadable rows. `_laid_out` and the remedy `rendered_at` picks ask about one path. Reopen when a front-end site tests a frame itself, or the evaluators list by the rule.
- **Made by:** `0165`, `0169`.

## Code and environment

### D19 · One place builds the components

**`wiring.py` builds the components, and the CLI and the UI both use it; the UI builds one collection's
wiring through `wiring_from` on every request inside it. `ISEKAI_WIRING` is the one way past the real
components, and it still passes the runs-root check ([D41](#d41--the-test-seam-is-a-factory-named-in-the-environment)).**

- **Why:** the runs-root check ([D18](#d18--runs-stay-out-of-what-git-tracks)) and the choice of
  reader, tagger and transport happen in one place, so neither front end can skip them.
- **Made by:** `0015`, `0018`, `0061`.

### D20 · The entry point loads no third-party package

**The entry point loads no third-party package at module scope; a package is imported inside the verb
that needs it.**

- **Why:** `show` and the other free verbs work on a checkout that has installed none of the models.
- **Made by:** `0025`.

### D21 · Retries follow what can fail

**A stage that calls a local model may retry a dropped call. A deterministic stage gets one attempt, and
so does the paid render.** The numbers are the `budget` of each row of `PRODUCERS` in `producers.py`, read as `BUDGETS` of `failures.py` through `run.py`.

- **Why:** a deterministic stage fails the same way twice, while a call to the local model server can
  drop and succeed on the next attempt. The paid stage is never retried on its own.
- **Made by:** `0013`, `0023`, `0183`.

### D22 · Dependencies are declared and pinned

**Runtime dependencies are declared and pinned exactly. There is no optional extra: the evaluator adds no
package to the runtime list, and one it ever needs goes into an `[eval]` extra, never into the pipeline's.**

- **Why:** an optional extra that the gate's `uv sync` is not told about gets uninstalled — the tagger
  disappeared on every gate run. The pins decide what a second machine installs.
- **Made by:** `0025`, `0053`.

### D23 · System dependencies refuse rather than being assumed

**Ollama, node and `ffmpeg` are system dependencies. A missing one refuses, naming what installs it.** `render
--videos` refuses before it rents when `ffmpeg` is missing or has no `libx264`, naming `brew install ffmpeg`.

- **Why:** `uv sync` cannot install them, so the refusal must name the command that does. A tool found missing after
  the pod is paid for loses the clip's money.
- **Made by:** `0018`, `0019`, `0207`.

### D24 · The review UI serves only this machine

**The UI serves only on the local loopback address, and checks `Host` and `Origin` on every request.
A request with no `Origin` is answered only when `Sec-Fetch-Site` is `same-origin` or `none`, or absent
as it is from a client that is not a browser.**

- **Why:** the page shows personal photographs and writes approvals. Nothing off the machine, and no
  other site open in the browser, may reach it. A browser marks every request with `Sec-Fetch-Site`, so
  an image tag on another site, which sends no `Origin`, is still refused.
- **Made by:** `0018`, `0023`, `0061`.

### D25 · Shortcuts match the physical key

**A shortcut is matched on `event.code` and declared once, in the key store:
a plain letter moves, a command is `⇧` + a letter, or `⇧⌫`, the large view's Delete, which asks first, a plain
letter only where nothing is typed, and Mod — `⌘` on macOS, `Ctrl` elsewhere — where a command must reach into a
text field. Inside a text field only `Esc`,
`Mod+↵`, `Mod+Z`, `⇧Mod+Z`, `Mod+K`, `⌃/` and `⌃;` run, Review's `⌃P`, on macOS Review's `⌃H` `⌃L`,
which alone move between its panes, and `⌃J` `⌃K`, which move between its fields, and in ④'s seed slots
`slot-down` and `slot-up`, `j` `k` `↓` `↑`, which move between the slots.**

- **Why:** a key typed into a field is text. Option types characters on macOS and is the window
  manager's on Linux, and a layout moves letters but not keys. One declaration is what the hints and
  the key list read, so they cannot disagree with the keys. On macOS `⌃` is free of the window manager
  and of `⌘`'s shortcuts, but a text field's `⌃H` deletes backward, and Review's fields give that key up
  to the pair; elsewhere the pair is not offered, so a wrong platform guess only hides it. A seed slot takes
  digits alone, so its letters are free to move. `⌫` is the key a delete is pressed on, and the dialog's *No*
  first keeps it two keys and a choice.
- **Made by:** `0021`, `0069`, `0076`, `0078`, `0091`, `0106`.

### D41 · The test seam is a factory named in the environment

**`ISEKAI_WIRING=<module>:<factory>` replaces the components `wiring_from` builds, after its runs-root
check, and is imported then and only then. The suite's doubles stay in `tests/`; the browser tests name
`tests.e2e.wiring:fake`.**

- **Why:** the browser tests drive the real server in its own process, where no fake can be passed as
  a parameter, and CI has no vocabulary, models or GPU. Naming the factory keeps production from
  importing `tests/`, and the import inside the function keeps the entry point's graph unchanged
  ([D20](#d20--the-entry-point-loads-no-third-party-package)).
- **Made by:** `0061`.

### D47 · A change is measured from isekai's own catalogue

**`metrics/catalogue.toml` names what a change is measured by. Each measure is a stdlib script under
`scripts/metrics/` that prints one number, or a value the station passes. The build drafts the values and the
release commits them to `metrics/changes/<change-id>.json`; a measure that fails is recorded unavailable and
halts nothing.**

- **Why:** the gate says whether isekai works, not where it is heading. A version that moves tests between the
  gate and the browser run is read as numbers. The scripts count isekai's own tree and sit outside `tools/`, whose
  guards they do not need.
- **Made by:** `0092`.

### D48 · A theme is a token set, chosen in the browser

**A theme sets every colour token the app and the sheet declare, in `ui/src/themes.css`, and nothing else; Nocturne,
the vendored sheet's own, is the default. `⇧T` chooses one, and the browser keeps the choice in `localStorage` under
`isekai.theme`, applied by `ui/index.html`'s head script before the first paint.**

- **Why:** a look is the person's, not the library's, so no API or file holds it. A token set means no screen carries a
  rule of its own for a theme, and a test reads every value.
- **Accepts:** the choice is per browser and per origin, so the UI served on another `--port` opens on Nocturne. Reopen
  when the UI is served from more than one origin.
- **Made by:** `0098`, `0109`.

### D55 · A stage may be a package

**A stage is the first segment under `isekai.pipeline`: one module, or one package whose `__init__.py` is its front door. The modules of a stage import each other; no stage imports another, its front door included.**

- **Why:** the layer guard read a stage as any file under `pipeline/`, so a stage that grew past one file would have tripped it on its own modules, and its private maths went down into `shared/` instead.
- **Made by:** `0129`.

### D56 · Size and patches are held by ratchets

**`tests/test_ratchets.py` holds a ceiling for the lines of a file under `isekai/`, the lines of a function, a function's positional parameters, the lines of a file under `ui/src/` and the patches of a module's own names. An offender past its ceiling is a listed row of its table; one unlisted is red, and a row whose offender no longer offends is red until it is removed. A listed offender may grow; a row is removed by the version that removes the offender, and none is added.**

- **Why:** the gate held no rule of size or shape, so the largest files and the most-patched modules grew with every feature. A ceiling on the unlisted stops a new one; leaving a listed offender free to grow keeps the next route or screen from halting on a refactor that is queued and not yet built.
- **Accepts:** a listed offender grows unchecked until its row goes. Reopen when a refactor version leaves a row standing past its work.
- **Made by:** `0129`.

### D58 · A verb is declared once, in its family's module

**A verb is one `Verb` row, with its name, summary, arguments and run, in the module of its family under `isekai/interface/verbs/`. `cli.py` holds the tuple `ROWS` of every row, builds the parser from their arguments and dispatches to their runs.**

- **Why:** a verb's name, arguments and run sat in separate places of one file, and that file and `build_parser` were rows of the ratchet ([D56](#d56--size-and-patches-are-held-by-ratchets)). One row a verb makes the next versions small, and `tests/record/verbs.json` proves each verb's arguments in order.
- **Accepts:** the runs of `render` and `migrate` are bound in `cli.py`, because they need `_dispatch_argv` and the `RUNS_ROOT` and `wiring` the tests patch there. Reopen when a version moves `_dispatch_argv`.
- **Made by:** `0145`, `0187`.

### D59 · A resource is a class, registered from a table, over one surface

**A resource of the UI server is a class in `isekai/interface/ui/routes/`, built over one `Surface` from `surface.py`, with a handler a method and a `ROUTES` table of `Route(method, path, handler)` rows, each with a `status` where the route answers other than `200`. Its `mount(app, surface)` registers each row on the app itself, and `app.py` calls each `mount` before the catch-alls. `surface.py` imports no web framework, the modules of `routes/` are reached through `app.py` alone, and no module builds an `APIRouter`.**

- **Why:** `create_app` was one closure holding every route, and its file and function were rows of the ratchet ([D56](#d56--size-and-patches-are-held-by-ratchets)). A route registered on the app stays one `APIRoute` of `app.routes`, where the server's tests and `tests/record.py` read its path and methods; an included router leaves one `_IncludedRouter` there.
- **Accepts:** the middleware, the refusal handler and the catch-alls stay in `app.py`, which also keeps `make_jobs` and `run`; none is a resource. Reopen when a route of a resource is declared in `create_app` again.
- **Made by:** `0147`, `0148`, `0150`, `0154`, `0158`.

### D60 · The page's CSS is the files of ui/src/css/

**The page's own rules are the files of `ui/src/css/`, imported by `main.ts` each on its own line after `themes.css`, in the order the cascade needs. A new rule goes in its screen's file, and each file is imported once.**

- **Why:** one sheet held every screen's rules and was the largest row of the ratchet's `ui/src` table ([D56](#d56--size-and-patches-are-held-by-ratchets)). A file a screen puts a rule where a reader looks, and the order of the imports is the cascade's.
- **Accepts:** a file holds some rules another screen's element wears, and some files depend on their order. Reopen when the rules are regrouped by screen.
- **Made by:** `0149`.

### D61 · What a test replaces in the server is a parameter of create_app

**`create_app` takes, as keyword-only parameters each defaulting to the object the product uses, what a test replaces: the jobs' factory, the file response, `save_draft`, `approve`, the precondition check and the draft lock. The `Surface` holds each but the factory, a route reads it there, and the draft lock is the app's own. `serve` takes the library's root, `ensure_built` and the server's `run` the same way, and `ensure_built` takes the binary and the timeout.**

- **Why:** a patch of a module's own name is global state that a route moving to another module leaves stranded ([D56](#d56--size-and-patches-are-held-by-ratchets)), and one lock for the process was shared by every app in it.
- **Accepts:** nothing.
- **Made by:** `0150`, `0185`.

### D62 · The run directory is run.py, its siblings imported through it

**The run directory is `isekai/foundation/run.py`. It re-exports every name of `names.py`, `rundir.py`, `layout.py`, `failures.py`, `producers.py` and `command.py` under `__all__`, and a module outside the foundation imports a run's names from `isekai.foundation.run`, never from a sibling. A sibling imports no `run.py` and stays on the standard library and the foundation.**

- **Why:** the run directory was one file of clusters and a listed row of the ratchet ([D56](#d56--size-and-patches-are-held-by-ratchets)). A front that re-exports changes no importer, keeps `RUNS_ROOT` and `DATA_ROOT` in one module and leaves the layer guard's cycle rule nothing to find.
- **Accepts:** the roots, `open_run`, `rendered_at`, the command text and the provenance records stay in `run.py`, because `rendered_at` reads `stage_command`, which reads the patched `RUNS_ROOT`. Review holds that an importer reads the front; no test does. Reopen when `RUNS_ROOT` is no longer patched.
- **Made by:** `0152`, `0183`, `0193`.

### D63 · The wire is declared in shapes.py and held by tests

**Each JSON answer of the UI server is a `TypedDict` in `isekai/interface/ui/shapes.py` or a module it imports; `ANSWERS` maps `"<METHOD> <path template>"`, as `tests/record/routes.json` keys it, to the answer's declaration; `tests/test_ui_shapes.py` holds each against its recorded shape; a handler keeps its annotation and no route passes `response_model`.**

- **Why:** the page's types were written by hand beside the server and drifted; one declaration in Python is a fact a test can hold the server to. FastAPI would validate and serialise an answer by a declared type, so a declaration stays apart from the handlers.
- **Accepts:** the page's types are derived from the declarations after it. Reopen when a handler is annotated with a declared type.
- **Made by:** `0163`, `0164`, `0166`.

### D64 · The answers the record lacks are a second table, held by cases that ask the server

**An answer with no recorded success is a row of `UNRECORDED` in `isekai/interface/ui/shapes.py`, keyed as `ANSWERS` is and disjoint from it. One case that asks a `TestClient` holds each row, and `tests/test_ui_shapes.py` holds that every JSON route of the tattoo, place and render tables has a row in exactly one table.**

- **Why:** `test_every_answer_fits_the_record` asserts each key of `ANSWERS` is a recorded entry the declaration fits, so a row with no recorded success fails it. A new record entry or a changed assertion would move [D63](#d63--the-wire-is-declared-in-shapespy-and-held-by-tests)'s shipped case; a second table leaves it as it is.
- **Accepts:** what the record samples empty, a list with no element and a map with no key, is declared from the builder's code and held by no test. Reopen when the record holds a success for an `UNRECORDED` route, or a sample is wrong.
- **Made by:** `0164`.

### D66 · The refusals are classes, and the stream's events have a table of their own

**A refusal is `Refused`, or `DraftRefused` where the draft's 409 adds its images, in `isekai/interface/ui/shapes.py`, and the catch-all's 404 is the row of `ANSWERS` that holds `Refused`. The stream's events are `EVENTS`, keyed by the event's name. A case that asks the server holds each refusal, a case that reads what the server publishes holds each event, and a case holds that every route of `create_app` has a row, a recorded media type, or is the stream. A cell's stage, a job's state and kind and a file's state are the `Literal` of the module that writes them, and `shapes.py` reads it.**

- **Why:** any route answers a 403 or a 409, so no route owns one and a row per route would repeat it. An event is named by its kind, so `ANSWERS`' key does not fit it. A route added later must be declared or named.
- **Accepts:** the billing volume's state, a session's outcome and a cell event's stage and state are `str`; the typecheck holds the page's kinds to `Events`' keys, which a test holds to `EVENTS`'; FastAPI's own 422 and 405 are not declared.
- **Made by:** `0166`, `0167`, `0172`.

### D67 · The page's wire is derived from shapes.py, and a test re-derives it

**`tools/derive_wire.py` writes `ui/src/wire.ts` from `isekai/interface/ui/shapes.py` and the modules it imports, and `ui/src/wireVideo.ts` from `isekai/interface/ui/shapes_video.py`, which `wire.ts` imports, by `ast` alone, and `tests/test_derive_wire.py` holds each committed file equal to what the tool writes. A class keeps Python's name, an imported alias is its module's name then its own, and a form outside the tool's grammar is refused naming the class and the field.**

- **Why:** a hand-written copy of the server's answers drifts; a derived one is held by a test that expects the same bytes. The tool names no `isekai` module, because `tools/` may not import the UI package and an import moves an *Imported by* table.
- **Accepts:** a form `shapes.py` gains that the grammar lacks fails the committed-file case, and the author adds the form and its case. A pair stays a list. `ui/src/types.ts` narrows a pair in the overlays `Tattoo`, `Outline`, `Stage1`, `Proposal` and `TattooList`. A page file may import a shape from `wire.ts` or `wireVideo.ts` by its own name.
- **Made by:** `0168`, `0171`, `0210`.

### D68 · The collection's names and the session's read side are foundation/library.py, re-bound at their old homes

**`isekai/foundation/library.py` holds the library's folder names and a collection's, `root`, `is_collection`, `listed` and `collection`, and the read side of a collection's session records: `UNSUPPORTED`, `record_running`, `running`, `collection_held`, `render_running` and `session`, and where a thumbnail sits in the cache and what names it: `stat_key`, `file_digest`, `thumbnail_of`, `named_thumbnail` and `drop_thumbnails`. Each name is re-bound at its old home, so no importer changes; a name the old home no longer reads is bound as `import X as X`. The module imports the standard library and the foundation, `Run` through `run.py`.**

- **Why:** the code read these names from above, `SOURCES` from the importer and `record_running` from the render verb, so nothing below the interface could meet a collection, and `ui/library.py` was a listed long file ([D56](#d56--size-and-patches-are-held-by-ratchets)). A move that re-binds changes no importer and no test.
- **Accepts:** `thumbnail` and the sources' thumbnails stay in `ui/library.py`, and `render_running` stays wrapped by `ui/__init__.py`. `pipeline/importing.py` and `interface/verbs/library.py` keep their hand copy of `is_collection`'s test. `isekai/README.md`'s file list names no `foundation/library.py`, and no test holds that list. The CLI's imports of the UI package stay. Reopen when the base's seams lift them.
- **Made by:** `0173`, `0180`, `0182`, `0190`.

### D69 · A render group's files are listed in foundation/layout.py, and a module above the pipeline reads the listing from the foundation

**`isekai/foundation/layout.py` lists a render group: `is_render`, `is_sidecar`, `rendered_seeds`, `sidecars` and `render_groups`, and `rendered`, which lists each flow's seeds by approval. A module outside the foundation reads them from `isekai.foundation.run`, never from the paid stage. The stage keeps what reads an approval or deletes: `lacks`, `shortfall`, `duration` and `source_seeds`; `discard_render` is bound there from `isekai/foundation/discard.py`. A render's image and record are named there by `render_image(group, seed, suffix)` and `render_record(group, seed)`. The draft being worked on, `current_draft(directory)`, and the draft's source copy, `source_copy(run, flow, version)`, are in `layout.py` too, and `DRAFT` is in `names.py`, each read through `run.py`.**

- **Why:** `run_view.py`, `compare_view.py`, `render.py` and `ui/library.py` imported the paid stage to list a folder, and `review` may not import it. The names read foundation names alone. A move that re-binds changes no test.
- **Accepts:** The other definitions of "rendered", `_holds_render` and `rendered_at`, stand. `render_groups` lists a folder by `str.isdigit`, where the layout's own test is three ASCII digits. The evaluator still imports `trackable` from the wiring.
- **Made by:** `0174`, `0175`, `0179`, `0181`.

### D70 · A render is addressed by a named type, and a version is read off a name by one function

**`isekai/foundation/layout.py` holds `RenderRef(run, flow, version, seed)` and `EditRef(run, flow, version, seed, k)`, `NamedTuple`s that `rendered_at` and `edit_at` return, and `version_of(path)`, which reads the version an artifact's name spells. A caller reads a ref by field name, and `run.py` re-exports the three. Review's `Revision` is `RenderRef`.**

- **Why:** callers read the tuples by index, by slice and by star-unpack, and sliced a name's first characters to read a version. A `NamedTuple` is flat and ordered as the tuple was, so each caller that unpacks holds; a dataclass would break them. One function leaves the width of a name in one place.
- **Accepts:** no signature takes a ref, and a ref has no method. A site that unpacks a ref whole stays. The folder climbs by `parents[n]`, the reads of `int(group.name)` and the server's check of a seed, a version or a bake's number in a path stay. `failures.py` still parses an error record's name whole. Reopen when a function's signature would take the run, flow, version and seed together.
- **Made by:** `0176`.

### D71 · A seed is rendered when its image is a file in its group

**`is_rendered(group, seed, suffix)` in `isekai/foundation/layout.py`, re-exported by `isekai/foundation/run.py`, is true when `render_image(group, seed, suffix)` is a file. Review's sites, `refuse_revision`, `_refuse_unchanged` and `drafting_approval`, and the app's, `Surface.rendered` and `_revision`, ask it; `copied_renders` and `_first_image` list a group by `rendered_seeds`. A record with no image is no render.**

- **Why:** the paid stage's resume check asks the image alone and spends the money, and the spec reads a record with no image as unrendered. The product writes a record beside its image and a delete removes both, so no folder it writes answers differently.
- **Accepts:** review reads `OUTPUT_SUFFIX` as a constant, because it has a flow's name and no flow. `_holds_render`, `rendered_at`, `render_groups`' `str.isdigit` and `is_render` stand. A hand-made folder with a record and no image is refused a revision, and one with an image and no record is revised.
- **Made by:** `0177`.

### D72 · A delete has one owner, isekai/foundation/discard.py

**`isekai/foundation/discard.py` holds `delete_render(image)` and `delete_edit(image)`, which name the thumbnail of every image that goes while it is still a file, drop them, delete the files and, for a render, the approval its last render leaves, then unlink any named thumbnail that came back, and return `Deleted(files, thumbnails)`. The bodies of `discard_render`, `withdraw`, `_holds_render` and `discard_edit` are there too, bound back at the stages that held them. The `discard` verb and the app's delete call the owner and write no loop.**

- **Why:** a delete was chained by hand in each front end, and the chains differed: the app dropped each edit image's thumbnail, the verb the render's alone and, on an edit's path, none. A thumbnail is named by its image's digest, so it is named before its image goes, and one rebuilt in between is unlinked by that name.
- **Accepts:** the guards stay with the acts: the app's, which refuses while its render slot runs or a session holds the collection (0182), and the verbs', which refuse while a session holds the run's runs root (D74). `_derived`, `review.discard` and `tattoos.remove` stay where they are. Reopen when a delete's guards move into the owner.
- **Made by:** `0181`, `0182`, `0190`.

### D73 · A stage is declared once, in isekai/foundation/producers.py

**`isekai/foundation/producers.py` declares each stage a run passes through as a frozen `Producer(key, folder, scope, verb, budget)`, in `PRODUCERS`, in the order a run passes them: caption, wd14, tags, sheet, review, assemble, render. `BUDGETS` of `failures.py`, and `DESCRIPTION`, `PHOTOGRAPH_VERBS` and the stage folders' words of `names.py`, are read from it, and `run.py` re-exports `Producer` and `PRODUCERS`. The module imports nothing of `isekai`. `producer_for(key)` returns a stage's row, and `attempt` in `run.py` is the sequence of `caption`, `wd14`, `tags` and `sheet`, which reads the row by `producer_for`. `PREPARE` and `tagged_runs` beside the record hold Prepare's order by verb and its tag rule, which the app's plan and the `prepare` verb read; `_KINDS` of `ui/library.py` reads its keys from the record, and a test holds the keys of `STAGES`, `_WRITES`, `PREPARE`, `REACHED` and the runner's `_BUILDERS` to it.**

- **Why:** a stage was spelled in several literals that no test held to agree, and a new stage edited each of them. One row says what a stage is, and a table that names it is read from the row. The key is the budget's key and the `stage` of a failure record on disk, so it never changes.
- **Accepts:** `STAGES`, `_WRITES`, `REACHED` and the runner's builders stay written, each held to the record by a test, the pipeline's own `STAGE` constants and the hub cell's `Stage` stay as they are, the paid stages, `assemble` and `render`, keep their own sequences, and `review` has a row with no budget. `Producer` gains no field for a table with one reader. Reopen when a second reader of one of those tables earns it a field.
- **Made by:** `0183`, `0188`, `0201`.

### D74 · A terminal delete or cancel refuses beside a live render

**`render_running(run)` of `isekai/foundation/library.py` reads the sessions beside the run's runs root, whether or not the root sits in a collection, and `isekai discard` and `isekai approve --cancel` refuse a run while it answers yes. A session writes its record beside any runs root, so the question is one function of the root.**

**A `render --videos` session holds each runs root by the lock `video-sessions/hold.lock` beside it, from before it finds its videos until it ends, whether or not it rents. While `video_running(run)` answers yes, `discard` refuses a delete that would take a video and `approve --cancel` refuses the run; the app refuses the same.**

- **Why:** the verb's guard answered no for a root outside a collection, and `approve --cancel` asked nothing, so a delete or a cancel could run beside a live render. A delete under a video session would take the record or the source of a clip being paid for, or of a video a free finish is about to write.
- **Accepts:** the gap between a check and a delete, the window before a record opens and a lock an act holds stay as they are, and the review stage's cancel decides nothing about a render. Reopen when a lock both a session and an act take is added.
- **Made by:** `0190`, `0207`.

### D75 · A command is built by command, in isekai/foundation/command.py

**`isekai/foundation/command.py` holds `ENTRY`, the words every printed command starts with, and `command(verb, *words)`, which joins the entry, the verb and the words by one space and quotes none. `run.py` re-exports `ENTRY` and `command`. A command a refusal or a message prints is built by `command`, its site keeping its own quoting and any prefix such as `uv run`, and a test holds that no string of `isekai/` outside the module spells the entry.**

- **Why:** a command a person pastes was spelt by hand at sites beside its builders, so a change to the entry would edit each and nothing failed on a missed one. One constant is one edit.
- **Accepts:** the argv of `again` and of the children, the bare `isekai ui` texts and the `isekai.boundary` provisioning commands stay as they are, and a docstring or a comment that names the entry is not read. A refusal's reason and its fix are still one string. Reopen when the entry changes, or when a refusal's fix rides the wire.
- **Made by:** `0193`.

### D76 · The child's lines are declared in isekai/interface/progress.py

**`isekai/interface/progress.py` declares a child's lines — the item line, and the session's step and image lines — their stage, state and step names, and `--progress json`; `Reporter.item`, `Steps` and `_Images` write and read them there, and `progress_line` is the one reader.**

- **Why:** a line was spelled by its emitter, again in each verb that names its stage and state, and again in each reader, and no test held them to agree. One module says what a line is, and a test holds each sample to it.
- **Accepts:** the `steps.step` literals in `render.py`, the emitters' `str` parameters, the pipeline's `STAGE_RENDER` and the app's `cell` event stay as they are. Reopen when an emitter is typed by a shape.
- **Made by:** `0196`.

### D77 · review is a package entered by its front door, and a patch names the module that reads the name

**`isekai/pipeline/review/` is the review stage. `__init__.py` is its front door: it defines `Status` and `state` and re-exports every name an importer or a test reads. `records.py` holds the draft's read and write with the helpers the parts share, `budget.py` the token budget, and `drafts.py`, `approval.py` and `cancelling.py` the three parts. A part imports `records.py`, `approval.py` also `budget.py`, and no other part. A test patches a name of the stage on the module that reads it, `isekai.pipeline.review.records` for `create` and `write`.**

- **Why:** a patch of a name in a module that no longer reads it changes nothing, and the wire's deriver names a type by its module, so a moved `Status` renames the page's `ReviewStatus`. The front door keeps every importer and every test import as it was.
- **Accepts:** a private name of the stage is not importable from the front door, and a name two parts read lives in `records.py`. Reopen when a part needs a name another defines.
- **Made by:** `0198`, `0199`.

## Infrastructure

### D26 · Renders run on a rented GPU

**A RunPod pod runs this project's own ComfyUI image, with PyTorch built for CUDA 12.8. A session's limit
and price are its quote's, at most its spec's `ceiling` and `max_hourly`** — `gpunit.toml`'s, or
`video/gpunit.toml`'s under `render --videos`: the limit is the work's estimate from recorded durations, each
image at no less than `config/render.json`'s `per_image_s`, never below the provisioning hold plus five
minutes, and gpunit refuses a card dearer than `max_hourly`. A video session's estimate adds the landing of its
models, `models_s`, to the boot, and takes each segment of a video at no less than `per_video_s`. Each render and each sampled
video records the device it ran on.

- **Why:** rendering is the work that needs a GPU, and renting by the second costs less than owning
  one. The Blackwell GPU has no kernels in older CUDA builds. A fixed limit caps a batch at what fits in it;
  a limit from the work fits the work, and a price at the hourly maximum is a bound rather than a guess.
  A median recorded on a fast card says nothing of a slow one, and gpunit takes whichever card is in
  stock, so the figure per image is the slowest card's. A video's models are landed in every session's estimate,
  whether or not the window's volume holds them already: a bound that does not run short is worth a quote a little
  high. An image session's estimate adds the landing of a Civitai file, `style_models_s`, to the boot when a queued
  render's choice names one ([D80](#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
- **Made by:** the founding setup, `0063`, `0107`, `0207`, `0216`.

### D27 · The models live on a network volume

**A volume holds exactly the manifests its sessions land: the render's holds the image's manifest, and the video's,
apart from it, holds the image's and `config/video_models.json`. A pod refuses to start when what is mounted is below
the capacity floor** — the floor is `pod_start.py`'s. A network volume reports its storage cluster's capacity,
far above the floor, so the floor tells it from the pod's own disks; it does not measure the volume's
quota, and a 20 GB volume passes. **The volume lives for a working window**: `gpunit volume up` makes it
from `gpunit.toml`'s `volume_gb` and `volume_ceiling`, in a data centre chosen from stock, and each pod of the
window runs there; `gpunit volume down` deletes it. The ceiling is not a teardown: past it, the volume bills
until gpunit's next session, `up`, `status`, `down`, `volume up` or `volume down` sweeps it, if that delete
succeeds. Nothing checks the volume's size before the create;
the pod's floor is the size check. The video's window is `video/gpunit.toml`'s, made and deleted by the same
verbs run from `video/`. A video pod boots on the image's manifest, and once its endpoint answers the session sends
the video's over SSH to the image's own fetcher, so the image needs no rebuild. A Civitai file lands at session time,
by a link that grants one file, and the key never reaches the pod
([D80](#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).

- **Why:** re-downloading every session costs more than a window's rent, the weights download once a window,
  and no storage bills once a window is closed. A volume filled only from the manifest is clean by construction. A missing mount would fall through to the container disk: it would
  render, bill, and lose everything at teardown. A volume cannot move between data centres, so a pod
  elsewhere boots without its models.
- **Accepts:** a pin freezes bytes, not intent: most weights come only from third-party mirrors,
  trusted as the publisher's. Reopen when a publisher ships a first-party copy, or a mirror is compromised.
- **Made by:** `0009`, `0011`, `0033`, `0041`, `0052`, `0058`, `0060`, `0207`, `0216`.

### D28 · The image carries code, the volume carries weights

**The image lives on GHCR with no weights baked in, is built only on request, and is pinned by digest in
`gpunit.toml`, with `config/image.json` recording the same digest and the files it was built from. A pod
is made only by `isekai render`, through gpunit, and boots that digest and nothing else.** Its base and uv
are named by digest, and its Python environment is the locked uv project under `image/`. A Civitai file is no part of
the image or its manifest: it lands at session time, and the key never reaches the pod
([D80](#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).

- **Why:** only a gpunit session knows the image, the volume and the session's SSH key, so a pod made any
  other way has no models and no way in. A moving tag is not a pin: every build under one name was a
  different image, and nothing recorded which one a render ran on. Moving the pin is a commit.
- **Made by:** `0010`, `0011`, `0033`, `0058`, `0216`.

### D34 · Renders stay on a pod

**A rented pod renders, reached through an SSH tunnel; serverless endpoints are declined.**

- **Why:** serverless adds places a photograph can linger — the provider's job store, boot snapshots whose
  contents are undocumented, a gateway that decrypts in transit. The pod has one tunnel and nothing
  between.
- **Made by:** `0041`.

### D35 · The pod's operator is a trust boundary, accepted knowingly

**Whoever runs the machine can read its memory while a render runs, so the photograph is not encrypted:
the key would sit in the same memory.**

- **Why:** no program can hide memory from its host, and the provider offers no confidential computing.
  Only rendering locally removes the boundary.
- **Accepts:** gpunit's boot script holds the stop key, and ComfyUI runs without it; code ComfyUI runs can
  still read it from the boot script's `/proc` entry, since the image names no `USER`. Reopen when a node or
  model is not fully trusted, or the key's scope is account-wide.
- **Accepts:** the host's swap is inside the same boundary: memory it swaps out reaches its disk. The pod's
  start prints whether the container can swap, and holds for neither. Reopen when the provider offers swap off.
- **Made by:** `0041`, `0052`, `0058`, `0059`.

### D36 · A render session is `isekai render`

**It assembles every prompt before any pod exists, opens a gpunit session, waits for the endpoint through its
tunnel, renders, and closes the session on every exit.** With no request it renders what each approval lacks of
its count, in each collection it names, less each `--without`, on one pod, then runs the pending edits of those
collections. A queue whose renders name a Civitai file has its key checked and each link asked for after the free pass
and before the pod, and the files land over the session's SSH once the endpoint answers, before the first render; a
refusal at either leaves no pod listed ([D80](#d80--a-civitai-file-lands-at-session-time-by-a-link-that-grants-one-file)).
Under `--videos` it makes the queued videos alone, finishing each clip already on disk before it rents,
on the pod of `video/gpunit.toml`. Three bounds hold either session: the laptop's
watchdog at the session's
limit; the pod's own stop at that limit, armed by gpunit's boot script and never past its spec's ceiling;
and gpunit, which refuses a session beside a recorded or listed pod of the spec's project and leaves none listed at
teardown. One image session and one video session may run at once, each project's pod, volume, records and local
port its own; the app's Render runs an image session as a child, between `gpunit volume up` and `volume down`, with
`--progress json`, and its video dialog runs a video session the same way, on `video/`'s volume, opening none when
every paid clip is on disk.

- **Why:** the lifecycle is gpunit's, tested as a library; isekai keeps the order of its flows, its free pass
  and its log. A pod the laptop can no longer reach must still stop, so the pod stops itself. A video needs other
  models and a bigger card than an image, so its session has a pod of its own.
- **Accepts:** ComfyUI's history and node cache hold every photograph and still the session renders from,
  from every collection, until the teardown.
- **Accepts:** gpunit's signal handlers replace isekai's while the session is open, so isekai sets none.
  Reopen when isekai needs a handler of its own.
- **Refusals:** `isekai render` exits with gpunit's code, 1, 4 or 5, and the drawer names a 4 or a 5 by its kind and
  quotes gpunit's `refused:` line, a form gpunit documents for callers to parse.
- **Made by:** `0035`, `0043`, `0044`, `0052`, `0058`, `0063`, `0083`, `0097`, `0108`, `0119`, `0207`, `0210`, `0216`.

### D80 · A Civitai file lands at session time, by a link that grants one file

**A file that lives on Civitai is declared in `config/civitai_models.json` and lands on the pod once its endpoint
answers, by a link this machine asked for.** `isekai render` reads `CIVITAI_API_KEY` from its environment, asks
Civitai's download address for each file a queued choice names, and takes the redirect's address without following
it. The links go over the session's SSH, with each file's digest and size, to a script that skips a file the pod
holds and keeps a downloaded one only when its digest matches. The key enters no pod's environment, no command line
and no log, and a queue with no such file asks Civitai nothing.

- **Why:** Civitai answers a request with no login by refusing it, and the image's fetcher takes a Hugging Face
  address at a pinned revision and sends no credential. A key on a rented machine is readable by its operator
  ([D35](#d35--the-pods-operator-is-a-trust-boundary-accepted-knowingly)); a link grants one file and holds no key. A
  link lives for hours, so it cannot sit in a manifest, and the landing needs no image rebuild. A missing key or a
  withdrawn file is found before a pod exists, so it costs nothing.
- **Accepts:** Civitai's storage sees the pod's address, and the pod's operator can read a link in memory and fetch
  that one file. A digest written by hand shows its typo at the first landing, as a refusal naming the file, before
  any render. Reopen when a Civitai file is needed that a link cannot reach, or a file is offered on a host the
  fetcher takes.
- **Made by:** `0216`.
