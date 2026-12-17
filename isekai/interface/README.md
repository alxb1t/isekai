# `interface/` — what an operator touches

The two front ends. The verb line, the composition behind them both, the
read-only account of a run, the comparison page of a collection, and the browser
surface for stage ③.
`isekai/__main__.py` stays at the package root because `runpy` pins that path; it
is a shim over `cli.py` and holds nothing else.

**`ui/` is a sibling of `cli.py` and `verbs/`, not a client of them.** Both reach
the pipeline the same way — `wiring_from()` and the stage functions, called
directly — so neither is privileged. The verb line imports `isekai.interface.ui`
inside `run_ui` and `run_discard` of `verbs/` and `_migrate` of `cli.py`, never at
module scope, and the UI imports no CLI module.

**A verb is a row of `verbs/`, declared once** ([D58](../../docs/decisions.md#d58--a-verb-is-declared-once-in-its-familys-module)).
`cli.py` imports names from `verbs/__init__.py` alone; a module of `verbs/` imports its siblings by their own name.

## Files

| file | does |
|---|---|
| `cli.py` | holds `ROWS`, builds the parser from each row's arguments, resolves the flows a verb was given against `flows/`, dispatches a row's run or per flow — `tag` and `caption` once per photograph, naming none — and reports every refusal together, or with `--progress json` a JSON line per item; it keeps `migrate` and `render`'s run, bound to `_dispatch_argv`, or under `--videos` to `video_session.py` |
| `verbs/__init__.py` | the package's front door: the rows, `_per_item` and the shared names `cli.py` reads |
| `verbs/runner.py` | the flow stages' runner: `_per_item` returns the work one identifier gets for a stage, `assign` or `show`, with a builder per stage and `assign`'s own work; the approve builder refuses a cancel beside a render session or a video session |
| `verbs/common.py` | `Verb`, the argument types and shared arguments, the reporter, and the run helpers every family reads |
| `verbs/library.py` | `import`, `compare` and `ui`: `import` composes `pipeline/importing.py`, `compare` writes the page, `ui` serves the library |
| `verbs/drafts.py` | `draft` and `discard`: `discard` deletes a render, an edit or a video, with the videos made from what goes, and each image's thumbnail, refusing beside a render session, and beside a video session when it takes a video |
| `verbs/edits.py` | `ink` and `edit`, with `--pending`'s run |
| `verbs/videos.py` | `video`: a request from an image and its prompt, or with `--again` a failed video queued again, over `pipeline/video.py` |
| `verbs/session.py` | `render`'s arguments, `--videos` among them, and its row; the run is `render.py`'s, or under `--videos` `video_session.py`'s, bound in `cli.py` |
| `verbs/prepare.py` | `prepare` over cells, each photograph through `tag`, `caption` and its sheets in turn |
| `verbs/generate.py` | `generate`: assembles every prompt locally, then renders |
| `verbs/stages.py` | the arguments and rows of `assign`, `caption`, `tag`, `sheet`, `review`, `approve` and `show` |
| `wiring.py` | composes the modules — resolves the reader and the two taggers, with no flow, verifies the vocabulary before it is read, and builds the transport and the vocabulary and field-map thunks, with or without a parser |
| `drafting.py` | drafts a flow from an image for `draft` and the page — its own flow a revision, another from the image's approval, assigning a flow with no sheet and filling it from the source's tags first; and copies an approval across for `approve --from`, its sheet filled first |
| `render.py` | the `render` verb: takes the requests (parsed, with their argv, by `requests.py`) or what `plan.py` finds each approval lacks, less each `--without`, assembles every prompt, quotes the session and sets its limit, opens a GPU session through `boundary/gpu.py` stopping at that limit, waits for the endpoint, runs `generate` per flow, reports each step with `--progress json`, and writes the prose to the collection's log; `in_runs`, the runs roots' checks and the log, and `in_pod`, the records, the pod, the endpoint and the teardown, and `watched`, the watchdog, are the video session's too |
| `video_session.py` | `render --videos`: `run_video_session` refuses a request, a busy `VIDEO_PORT`, a missing `ffmpeg` and a `--limit` out of bounds, holds each runs root, checks every video, finishes each raw clip free, then quotes the rest, each video by its segments, and makes it; `video_pod` lands the video's models over SSH once the endpoint answers, through `render.py`'s `in_pod`, and `make_videos` makes each video on the pod, a chain one segment at a time from the first not kept, reporting each through `Steps.segment` |
| `requests.py` | parses `<flow>=<count\|source>` requests, refuses a source placed before or chained to another, builds the retry command, a video session's too, and the `--without` pairs, lists a collection's runs and builds the `generate` and `edit` argv; imports `plan.py`, `wiring.py`, `compare_view.py` and the foundation, and never `render.py` |
| `plan.py` | the plan of a session: its timing, a render's estimate, what each approval lacks, the edit queue's reading and the quote's data, and a video session's estimate, `estimate_videos` over `recent_videos`, which divides a made video's duration by its weight in 5 s segments; read by `render.py`, and importing nothing of it |
| `progress.py` | declares the lines a child prints and `--progress json`: the item, step, image and segment lines, their stage, state and step names and the flag; holds `emit`, `progress_line`, `Steps` and `_Images`. **Imports the standard library alone** |
| `run_view.py` | the `show` verb: a run's artifacts, active versions, producers and failure records, each video under its seed, and the names below a flow it does not read. Decides nothing |
| `compare_view.py` | the `compare` verb: one page of every run's photograph beside each flow's renders, written into the collection directory. Reads, decides nothing |
| `ui/__init__.py` | the `ui` verb: opens the library `ISEKAI_LIBRARY` names, sweeps import's staging, reads the offered flows, prints the address, serves until stopped, and `render_running` for the `discard` verb |
| `ui/library.py` | the library, its collections and each source × offered flow's stage, all read from folders, each source's not-cleaned mark, each approval's rendered seeds and the thumbnails in the library's `.cache/`; the collection's names, its session records' read side and a thumbnail's path, drop and digest are `foundation/library.py`'s, re-bound here (D68). **Imports no web framework**, which keeps it testable in the main suite |
| `ui/bundle.py` | builds the browser bundle when it is absent; refuses naming `npm install` rather than fetching |
| `ui/jobs.py` | Prepare, Render and the video session as jobs, a slot per kind, side by side: one `prepare` child, each photograph through `tag` → `caption` → its sheets, after a probe of the model server; for each rented kind, `gpunit volume up` → `render`, or `render --videos` → `volume down` unless kept, on its own project's volume; Stop and server stop sending SIGINT |
| `ui/session_job.py` | what a rented job runs and reads: the render's and the video session's verb lines, `RENTED`, each kind's steps, words and `volume down`, gpunit's refusals worded, whether a video session rents, and its child's lines taken in, a video session's image line moving the video it names. **Imports no web framework** |
| `ui/billing.py` | what may be billing, read from gpunit's records in `.gpunit/` and `video/.gpunit/`, each project apart: the pod alert, the window's quiet item and the band; gpunit asked at start, every half minute while needed, and on Check again |
| `ui/events.py` | the event stream: a snapshot on connect, then each `job`, `cell`, `billing` and `file` change, to every open page; the snapshot also carries each staging's files |
| `ui/videos.py` | a seed's videos listed from their records, a damaged one marked and a made one with no clip `missing`; `playable`, the judge of a clip the clip route may serve; a video queued by an `isekai video` child, the `again` route's by `video --again`, and a queued one taken back or, by the `discard` route, a finished one deleted by an `isekai discard` child, each waited for apart from the job slots; a made or failed video, or one whose paid clip waits, is not taken back. **Imports no web framework** |
| `ui/surface.py` | what the routes share, as `Surface`: the folders, the wiring, the flows, the jobs, billing, imports, the broadcast, the shared vocabulary, the upload limit and the seams a test replaces (the file response, `save_draft`, `approve`, the precondition check and the draft lock), and the lookups every route makes over them, `rendering` and `filming` among them. **Imports no web framework** |
| `ui/uploads.py` | the upload session behind the import sheet: `Reader` reads one open import's uploads in turn, and `Imports` holds each open import's staging folder and reader and seals the reader before a commit; both call `pipeline/importing.py` as `importing.<name>`, so a test replaces `read` or `commit` by name. **Imports no web framework** |
| `ui/shapes.py` | each JSON answer of the hub, staging, images, videos, vocabulary, review, tattoo, place and render routes as a `TypedDict`, `ANSWERS` keyed as the record is for the answers it records, and `UNRECORDED` for those it lacks, `Refused` and `DraftRefused` for the refusals, and `EVENTS` for the stream's events; a test holds each and no route reads it. A cell's stage, a job's state and kind and a file's state are the `Literal` of the module that writes them, and `ty` holds each write. **Imports no web framework** |
| `ui/shapes_video.py` | the video session's answers as `TypedDict`s, `SessionVideo` first, which `ui/shapes.py` imports; `tools/derive_wire.py` writes them to `ui/src/wireVideo.ts`. **Imports no web framework** |
| `ui/routes/` | the hub, staging, images, videos, sources, vocabulary, tattoo library, place, render and jobs, video session (`video_sessions.py`: the offer, the quote, the session), review, and events routes, each a class over one `Surface` with a `ROUTES` table of `Route` rows and a `mount(app, surface)` ([D59](../../docs/decisions.md#d59--a-resource-is-a-class-registered-from-a-table-over-one-surface)); `table.py` registers a table on the app, `keys.py` and `common.py` hold what the resources share. They import FastAPI and are mounted by `ui/app.py` |
| `ui/app.py` | the guard on every request, the refusal handler, the catch-alls and the bundle's `index.html` for every other path; it takes the seams a test replaces and the jobs' factory, builds the `Surface`, mounts each resource of `ui/routes/` and imports uvicorn |

## Imported by

**Derived.** `uv run python -m tools.derive_imported_by` writes this table from the import graph of `tools/import_graph.py`, the one the layer guards read, and a test re-derives it. It names importers in `isekai/`, `evaluation/` and `tools/`, never a test.

| file | inside `isekai/` | outside |
|---|---|---|
| `cli.py` | `__main__.py` | — |
| `wiring.py` | `cli.py`, `plan.py`, `render.py`, `requests.py`, `ui/__init__.py`, `ui/app.py`, `ui/library.py`, `ui/routes/place.py`, `ui/surface.py`, `verbs/common.py`, `verbs/drafts.py`, `verbs/edits.py`, `verbs/generate.py`, `verbs/library.py`, `verbs/prepare.py`, `verbs/runner.py`, `verbs/videos.py`, `video_session.py` | `evaluation/record.py`, `tools/derive_field_map.py` |
| `drafting.py` | `ui/routes/reviewing.py`, `verbs/drafts.py`, `verbs/runner.py` | — |
| `render.py` | `cli.py`, `ui/jobs.py`, `ui/routes/rendering.py`, `ui/session_job.py`, `verbs/edits.py`, `video_session.py` | — |
| `requests.py` | `render.py`, `ui/routes/video_sessions.py`, `video_session.py` | — |
| `plan.py` | `render.py`, `requests.py`, `video_session.py` | — |
| `progress.py` | `render.py`, `ui/jobs.py`, `ui/session_job.py`, `verbs/common.py`, `verbs/edits.py`, `verbs/generate.py`, `verbs/prepare.py`, `verbs/runner.py`, `verbs/session.py`, `video_session.py` | — |
| `run_view.py` | `verbs/runner.py` | — |
| `compare_view.py` | `requests.py`, `verbs/library.py` | — |
| `ui/` | `cli.py`, `verbs/drafts.py`, `verbs/library.py` | — |
| `verbs/` | `cli.py` | — |

> The file is `run_view.py`; the **verb is still `show`**, and the entry-point
> tests pin it.

> `verbs/library.py` and `verbs/drafts.py` import `isekai.interface.ui` **inside
> `run_ui` and `run_discard`**, and `cli.py` inside `_migrate`, not at module
> scope. `tests/test_pipeline_cli.py` imports the entry point under `-S`, with
> site-packages off the path: a top-level import here would put FastAPI on
> `python -m isekai`'s import graph and turn that guard red for every verb.

> Files and importers only. What a component *is* is
> [`docs/principles.md`](../../docs/principles.md)'s, and the choices in force are
> [`docs/decisions.md`](../../docs/decisions.md)'s; neither restates the other.
