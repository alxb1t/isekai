# `pipeline/` — the staged verbs

One file per stage, or one package, in the order a photograph passes through them. No stage reads
another's output directly: each is handed a path inside a run and hands back a
numbered artifact, and **no stage imports another** — the last such edge closed
when `validate` moved to `shared/fields.py`. `caption` and `tag` write the
photograph's description into `photo/`, once for every flow; every other stage is
per flow: the flow supplies the schema it fills against and the directory it
writes into ([D17](../../docs/decisions.md#d17--input-above-flow-below)).

**The verbs are `import` · `caption` · `tag` · `sheet` · `review` · `approve` · `draft` · `discard` · `generate` · `edit` · `video`.**
`importing.py` is `import`: it fills a collection's `sources/` and comes before every run. `edit.py` is `edit`: it
works on a finished render after `generate`, and writes its files beside the render's own
([D51](../../docs/decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)).
`tattoos.py` is no verb: it keeps the library's tattoos and makes the app's ink view, `preview` and `composite`, and
imports no stage ([D52](../../docs/decisions.md#d52--the-tattoo-library-is-kept-whole-until-a-tattoo-is-removed)).
`proposing.py` is no verb either: it proposes the pairs of stage 2 for the app and keeps nothing
([D54](../../docs/decisions.md#d54--automatic-pairs-run-on-the-operators-machine-and-are-kept-nowhere)).
`review/` holds `review`, `approve` and the revision and draft writers serving `draft`;
`tagging.py` is `tag`: its two functions write
the two tag lists, each refusal collected on its own. `caption` and `tag` are
independent, and neither reads the other's output
([D1](../../docs/decisions.md#d1--stage--is-two-independent-verbs)).

## Files

| file | does | costs |
|---|---|---|
| `importing.py` | reads a file into staging, cleans it to its pixels and orientation, verifies it, previews it, and commits the collection's `sources/`; the upload session over it is `interface/ui/uploads.py`'s | free |
| `caption.py` | ① `caption`: turns a photograph into descriptive prose | a model call |
| `tagging.py` | ① `tag`: a scored tag list from a local ONNX session, then a raw one from a hosted model. **Neither is narrowed** — filtering is ②'s job | free, then a model call |
| `sheet.py` | ② routes the photograph's local tag list into the flow's schema's fields, through the authored table | free |
| `review/` | ③ copies a sheet somewhere a human may correct it, then approves it. The front door `__init__.py` holds `Status`, `state` and the re-exports; `drafts.py` the drafts and what refuses them; `approval.py` `approve`; `cancelling.py` the discard and the cancel; `records.py` the draft's reads and writes and the helpers the stage shares; `budget.py` the token budget | a human — the largest measured gain in the pipeline |
| `generate.py` | ④ assembles every prompt locally, then renders each against an endpoint, and discards one render | free, then **money** |
| `edit.py` | `edit`: requests an edit from a render and its composite, or with `request_placed` from a bake's composite and its placement record, and lists the pending ones, then samples a pending one over the transport and stitches it; discards an edit. It takes its transport helpers from `boundary/comfy/prompt.py` and its maths from `shared/tattoo.py`, and imports no stage | free to request and check, then **money** to sample |
| `video.py` | `video`: `request` checks a render or an edit's image and a prompt and writes the queued record, `publish` creating it under the next free number of its render's seed, and `again` queues a failed video again. `offer` says what a request of an image can take, each motion's prompt composed by `compose` around the still's `sentence`, and writes nothing. For a session, `videos_of` finds each `Video` of a runs root and `source_of` checks its source; `sample` runs its graph over the transport, for one segment of the video's seconds, `keep` writes the pod's clip as the raw file, or a chain's segment as `raw-<n>`, and records what shaped it, `last_frame` reads a segment's clip and returns its last frame as PNG bytes for the next segment's start, `finish` joins a chain's raw clips, takes the clip to the still's colours, closes a loop's clip alone and writes it through the `Codec` of `boundary/ffmpeg.py`, and `fail` records a failed one. Its finish is `shared/finish.py`'s, and it imports no stage | free to request, then **money** to sample |
| `proposing.py` | `propose`: the pairs stage 2 proposes from a photograph, a render and the tattoo's points on the photograph, as `Proposal(arm, pairs)`, none for no person and none for no usable bone; a `Proposer` holds the pose finder and the segmenter it is given. It reads no file, takes the pose from `boundary/pose.py`, the segmenter from `boundary/sam2.py` and its geometry from `shared/proposal.py`, and imports no stage | free |
| `tattoos.py` | the library's `.tattoos/<name>/` and its cuts under `.tattoos/.cuts/<digest>/<name>/`: keeps an upload upright and bounded, cuts a tattoo from a photograph, reads every name by the render's digest, removes a tattoo, saves and reads an outline with its tone and a tattoo's stage-1 pairs per photograph, makes the ink view on the outline's crop, the `preview` of a warp on a crop of its target and the `composite` over a whole render. It takes bytes and paths, takes its maths from `shared/chain.py`, `shared/ink.py` and `shared/tattoo.py`, and imports no stage; Pillow is imported inside its functions | free |

## Imported by

**Derived.** `uv run python -m tools.derive_imported_by` writes this table from the import graph of `tools/import_graph.py`, the one the layer guards read, and a test re-derives it. It names importers in `isekai/`, `evaluation/` and `tools/`, never a test.

| file | inside `isekai/` | outside |
|---|---|---|
| `importing.py` | `interface/ui/__init__.py`, `interface/ui/app.py`, `interface/ui/library.py`, `interface/ui/routes/staging.py`, `interface/ui/routes/tattoos.py`, `interface/ui/shapes.py`, `interface/ui/uploads.py`, `interface/verbs/library.py` | — |
| `caption.py` | `interface/verbs/runner.py`, `interface/wiring.py` | — |
| `tagging.py` | `interface/verbs/runner.py`, `interface/wiring.py` | — |
| `sheet.py` | `interface/drafting.py`, `interface/verbs/runner.py` | — |
| `review/` | `interface/drafting.py`, `interface/ui/app.py`, `interface/ui/library.py`, `interface/ui/routes/images.py`, `interface/ui/routes/reviewing.py`, `interface/ui/shapes.py`, `interface/verbs/drafts.py`, `interface/verbs/runner.py` | — |
| `edit.py` | `interface/plan.py`, `interface/ui/routes/place.py`, `interface/ui/routes/rendering.py`, `interface/verbs/edits.py` | — |
| `video.py` | `interface/plan.py`, `interface/run_view.py`, `interface/ui/routes/video_sessions.py`, `interface/ui/routes/videos.py`, `interface/ui/videos.py`, `interface/verbs/videos.py`, `interface/video_session.py` | — |
| `proposing.py` | `interface/wiring.py` | — |
| `tattoos.py` | `interface/ui/routes/place.py`, `interface/ui/routes/tattoos.py`, `interface/ui/shapes.py` | — |
| `generate.py` | `interface/plan.py`, `interface/ui/library.py`, `interface/ui/routes/reviewing.py`, `interface/ui/surface.py`, `interface/verbs/generate.py` | — |

> Files and importers only. What a component *is* is
> [`docs/principles.md`](../../docs/principles.md)'s, and the choices in force are
> [`docs/decisions.md`](../../docs/decisions.md)'s; neither restates the other.
