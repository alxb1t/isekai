# `foundation/` — what a run, a flow and a refusal are

The types every other group is built on, and the record that declares a stage. Nothing here knows about an
endpoint or a score; everything here is imported by something that does.

## Files

| file | does |
|---|---|
| `refusal.py` | one error that names its own fix, raised anywhere and caught once |
| `artifacts.py` | the run directory's contract: every run file kind's shape and version, one typed `read` and `write`, `require` for a key a hand-edited file may lack, and the JSON form every artifact is written in |
| `run.py` | the front of the run directory: it re-exports its siblings' names and holds the roots, `open_run` and `find_run`, `rendered_at`, the command text with `photo_of`, the migration state, `refusal_for` and `attempt`, `instructions_record` and `constant_record` |
| `names.py` | a run's id, the names of its layout, read from the stage record, and the draft's label |
| `producers.py` | the stage record: a frozen `Producer` for each stage a run passes through, in `PRODUCERS`, with its key, folder, scope, verb and budget, `producer_for`, which finds a row by its key, and, beside it, `PREPARE`, Prepare's order by verb, and `tagged_runs`, its tag rule; it imports nothing of `isekai` |
| `command.py` | `ENTRY`, the words every printed command starts with, and `command(verb, *words)`, which builds the command a person is told to run; it imports nothing of `isekai` |
| `rundir.py` | `Run`, one photograph's directory and its frame, `assign`, and `runs_in` and `run_at`, which folders are runs |
| `layout.py` | numbering and completion, the seeds, the names of a render's image and record, the rule that a seed is rendered, a render group's listing, the refs an image's or a clip's path names, the edit and video files, the draft being worked on and its source copy |
| `failures.py` | the failure shape the stages share: `Kind`, the budgets, read from the stage record, the attempts a directory records, `across` and `StageFailure`, here and not in `refusal.py` because `refusal.py` imports nothing by design and the class needs `Kind` |
| `migrate.py` | `migrate(run)`: copies a run's per-flow caption and tag lists into `photo/`, each kind whole or not at all, never deleting a source |
| `flow.py` | reads and validates a frozen flow directory — flat, its files named rather than counted — lists what is tracked, and owns the `Workflow` graph type, the `Schema` type, its reader and prompt assembly |
| `video.py` | reads and validates a video recipe's directory under `videos/`: `Recipe`, `load_recipe`, the tracked listing, the recipe's digest, and its motions through `load_motions`, which the digest leaves out |
| `caption_config.py` | reads `config/caption.json` — the model the reader and the hosted tagger run, and the briefing beside it — the library's, not a flow's |
| `config.py` | reads a JSON config by the keys a build reads, refusing a key it does not read and a key it lacks |
| `atomic_write.py` | writes bytes to a path, or writes nothing — temp-then-replace on one filesystem |
| `library.py` | the library's folder names and a collection's, `root`, `is_collection`, `listed` and `collection`, and the read side of a collection's session records: `UNSUPPORTED`, `record_running`, `running`, `collection_held`, `render_running` and `session`, a video session's hold: `video_hold`, `video_held` and `video_running`, and where a thumbnail sits in the cache and what names it: `stat_key`, `file_digest`, `thumbnail_of`, `named_thumbnail` and `drop_thumbnails` |
| `discard.py` | a delete's one owner: `delete_render` and `delete_edit`, which name each thumbnail, drop them, delete the files and the approval, then unlink any that came back, `delete_video`, `takes_videos`, whether a delete takes a video, and the bodies they call, `discard_video` among them |

## Imported by

**Derived.** `uv run python -m tools.derive_imported_by` writes this table from the import graph of `tools/import_graph.py`, the one the layer guards read, and a test re-derives it. It names importers in `isekai/`, `evaluation/` and `tools/`, never a test.

| file | inside `isekai/` | outside |
|---|---|---|
| `refusal.py` | `boundary/comfy/contract.py`, `boundary/comfy/prompt.py`, `boundary/ffmpeg.py`, `boundary/gpu.py`, `boundary/ollama.py`, `boundary/pose.py`, `boundary/sam2.py`, `boundary/wd14.py`, `artifacts.py`, `caption_config.py`, `config.py`, `discard.py`, `edit.py`, `failures.py`, `flow.py`, `layout.py`, `library.py`, `migrate.py`, `names.py`, `run.py`, `rundir.py`, `video.py`, `interface/cli.py`, `interface/compare_view.py`, `interface/drafting.py`, `interface/plan.py`, `interface/render.py`, `interface/requests.py`, `interface/run_view.py`, `interface/ui/app.py`, `interface/ui/bundle.py`, `interface/ui/jobs.py`, `interface/ui/library.py`, `interface/ui/routes/common.py`, `interface/ui/routes/hub.py`, `interface/ui/routes/images.py`, `interface/ui/routes/place.py`, `interface/ui/routes/rendering.py`, `interface/ui/routes/reviewing.py`, `interface/ui/routes/staging.py`, `interface/ui/routes/stream.py`, `interface/ui/routes/tattoos.py`, `interface/ui/surface.py`, `interface/ui/uploads.py`, `interface/ui/videos.py`, `interface/verbs/common.py`, `interface/verbs/drafts.py`, `interface/verbs/edits.py`, `interface/verbs/library.py`, `interface/verbs/prepare.py`, `interface/verbs/runner.py`, `interface/verbs/videos.py`, `interface/video_session.py`, `interface/wiring.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/importing.py`, `pipeline/review/approval.py`, `pipeline/review/cancelling.py`, `pipeline/review/drafts.py`, `pipeline/review/records.py`, `pipeline/sheet.py`, `pipeline/tagging.py`, `pipeline/tattoos.py`, `pipeline/video.py`, `shared/chain.py`, `shared/field_map.py`, `shared/fields.py`, `shared/image.py`, `shared/ink.py`, `shared/tattoo.py`, `shared/vocabulary.py` | `evaluation/__main__.py`, `evaluation/cohort.py`, `evaluation/face.py`, `evaluation/recall.py`, `evaluation/record.py` |
| `artifacts.py` | `boundary/comfy/prompt.py`, `boundary/ollama.py`, `boundary/wd14.py`, `discard.py`, `failures.py`, `layout.py`, `library.py`, `migrate.py`, `run.py`, `rundir.py`, `interface/compare_view.py`, `interface/plan.py`, `interface/render.py`, `interface/run_view.py`, `interface/ui/jobs.py`, `interface/ui/library.py`, `interface/ui/routes/common.py`, `interface/ui/routes/images.py`, `interface/ui/routes/reviewing.py`, `interface/ui/shapes.py`, `interface/ui/videos.py`, `interface/verbs/common.py`, `interface/video_session.py`, `pipeline/caption.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/review/approval.py`, `pipeline/review/cancelling.py`, `pipeline/review/drafts.py`, `pipeline/review/records.py`, `pipeline/sheet.py`, `pipeline/tagging.py`, `pipeline/tattoos.py`, `pipeline/video.py`, `shared/field_map.py`, `shared/vocabulary.py` | `evaluation/__main__.py`, `evaluation/recall.py`, `tools/derive_field_map.py` |
| `run.py` | `boundary/comfy/client.py`, `boundary/comfy/contract.py`, `boundary/gpu.py`, `boundary/ollama.py`, `discard.py`, `library.py`, `migrate.py`, `interface/cli.py`, `interface/compare_view.py`, `interface/drafting.py`, `interface/plan.py`, `interface/render.py`, `interface/requests.py`, `interface/run_view.py`, `interface/ui/__init__.py`, `interface/ui/bundle.py`, `interface/ui/jobs.py`, `interface/ui/library.py`, `interface/ui/routes/common.py`, `interface/ui/routes/hub.py`, `interface/ui/routes/place.py`, `interface/ui/routes/rendering.py`, `interface/ui/routes/reviewing.py`, `interface/ui/surface.py`, `interface/ui/videos.py`, `interface/verbs/common.py`, `interface/verbs/drafts.py`, `interface/verbs/edits.py`, `interface/verbs/generate.py`, `interface/verbs/library.py`, `interface/verbs/prepare.py`, `interface/verbs/runner.py`, `interface/verbs/videos.py`, `interface/video_session.py`, `interface/wiring.py`, `pipeline/caption.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/importing.py`, `pipeline/review/__init__.py`, `pipeline/review/approval.py`, `pipeline/review/cancelling.py`, `pipeline/review/drafts.py`, `pipeline/review/records.py`, `pipeline/sheet.py`, `pipeline/tagging.py`, `pipeline/tattoos.py`, `pipeline/video.py`, `shared/field_map.py`, `shared/vocabulary.py` | `evaluation/__main__.py`, `evaluation/recall.py`, `evaluation/record.py` |
| `names.py` | `failures.py`, `layout.py`, `run.py`, `rundir.py` | — |
| `producers.py` | `failures.py`, `names.py`, `run.py` | — |
| `rundir.py` | `failures.py`, `layout.py`, `run.py` | — |
| `layout.py` | `run.py` | — |
| `failures.py` | `run.py` | — |
| `flow.py` | `boundary/comfy/client.py`, `boundary/comfy/contract.py`, `boundary/comfy/prompt.py`, `edit.py`, `layout.py`, `video.py`, `interface/cli.py`, `interface/compare_view.py`, `interface/drafting.py`, `interface/plan.py`, `interface/render.py`, `interface/requests.py`, `interface/run_view.py`, `interface/ui/library.py`, `interface/ui/routes/images.py`, `interface/ui/routes/rendering.py`, `interface/ui/surface.py`, `interface/verbs/common.py`, `interface/verbs/drafts.py`, `interface/verbs/generate.py`, `interface/verbs/prepare.py`, `interface/verbs/runner.py`, `interface/wiring.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/review/approval.py`, `pipeline/review/budget.py`, `pipeline/review/drafts.py`, `pipeline/review/records.py`, `pipeline/sheet.py`, `pipeline/video.py`, `shared/field_map.py`, `shared/fields.py` | `evaluation/__main__.py`, `evaluation/recall.py` |
| `migrate.py` | `interface/cli.py` | — |
| `video.py` | `interface/video_session.py`, `pipeline/video.py` | — |
| `caption_config.py` | `interface/verbs/runner.py`, `interface/wiring.py` | — |
| `config.py` | `caption_config.py`, `video.py`, `pipeline/tattoos.py`, `shared/ink.py` | — |
| `atomic_write.py` | `artifacts.py`, `run.py`, `interface/compare_view.py`, `interface/ui/library.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/importing.py`, `pipeline/review/drafts.py`, `pipeline/tattoos.py`, `pipeline/video.py`, `shared/ink.py` | — |
| `library.py` | `discard.py`, `interface/compare_view.py`, `interface/render.py`, `interface/ui/library.py`, `interface/ui/surface.py`, `interface/verbs/drafts.py`, `interface/verbs/runner.py`, `interface/video_session.py`, `pipeline/importing.py` | — |
| `discard.py` | `interface/ui/routes/images.py`, `interface/ui/videos.py`, `interface/verbs/drafts.py`, `pipeline/edit.py`, `pipeline/generate.py`, `pipeline/review/__init__.py`, `pipeline/video.py` | — |
| `command.py` | `run.py` | — |

> Files and importers only. What a component *is* is
> [`docs/principles.md`](../../docs/principles.md)'s, and the choices in force are
> [`docs/decisions.md`](../../docs/decisions.md)'s; neither restates the other.
