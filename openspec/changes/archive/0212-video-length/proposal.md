---
bump: minor
version: v0.95
debt: [0207·R6]
---

# Video length

A video runs a whole number of seconds, 2 to 10, and a clip past 5 s is made as chained segments of one pinned graph.

Reading map: [design](design.md) holds the decisions, the tests and the risks, [tasks](tasks.md) its phases, and `specs/` the delta of the video and ui capabilities.

## Why

A clip is fixed at 5 s today, and larger motions, such as a walk away, need longer. Wan's 14B is trained on 5 s alone, so a longer clip is a chain of passes, each started from the last frame of the one before.

D78 keeps a paid clip before anything reads it, so each segment is kept on its own.

## What Changes

- **ADDED** "A video runs a whole number of seconds": the record's `seconds`, a record without it read as 5.
- **ADDED** "A video's length is set in its recipe's graph by role": the pass's length per role in both graphs.
- **ADDED** "A video longer than one pass is a chain of segments": the start frame, the kept segments, the resume.
- **MODIFIED** "A video's files sit beside its render": a segment's clip holds its video's number.
- **MODIFIED** "A video is requested from a finished image, free and local": the request takes seconds.
- **MODIFIED** "A request that would waste a paid clip is refused": seconds out of range, a loop past 5 s.
- **MODIFIED** "A failed video waits to be queued again": `--again` keeps the length.
- **MODIFIED** "A delete takes a video, and every video of what goes": a chain's raw clips go with it.
- **MODIFIED** "A video is made from its still, and its paid clip is kept first": kept per segment.
- **MODIFIED** "`render --videos` renders the queued videos alone, free work first": a chain short of a segment is made.
- **MODIFIED** "A video session's limit and price are estimated from its videos": quoted by segments.
- **MODIFIED** "A video session writes its record apart from a render's": a segment is reported.
- **MODIFIED** "A video's prompt is composed from a motion and the still's sheet": the offer carries seconds and bounds.
- **MODIFIED** "The one-way recipe starts at the still and ends where its motion does": its length follows the roles.
- **MODIFIED** "A video's finish takes it to the still's colours, and closes a loop's": a chain is joined first.
- **MODIFIED** (ui) "A video of an image is made on a screen of its own": the seconds field, its clamp, the shape line.
- **MODIFIED** (ui) "The app queues and takes back a video through the CLI's child": the offer and the queue carry seconds.
- **MODIFIED** (ui) "A video session opens in the drawer": a chain's tile reads `running n/m`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `video`: the length, the chain, the files, the verb, the quote and the finish.
- `ui`: the make-a-video screen, the offer and the drawer tile.

## Impact

- Pipeline: `isekai/pipeline/video.py`, `isekai/shared/finish.py`, `isekai/foundation/video.py`, `isekai/foundation/artifacts.py`, `isekai/foundation/layout.py`, `isekai/foundation/run.py`, `isekai/foundation/discard.py`.
- Recipes: `videos/loop-wan/graph.json`, `videos/loop-wan/video.json`, `videos/oneway-wan/graph.json`, `videos/oneway-wan/video.json`.
- Session and verbs: `isekai/interface/video_session.py`, `isekai/interface/plan.py`, `isekai/interface/progress.py`, `isekai/interface/verbs/videos.py`.
- App: `isekai/interface/ui/videos.py`, `isekai/interface/ui/shapes.py`, `isekai/interface/ui/shapes_video.py`, `isekai/interface/ui/session_job.py`, `isekai/interface/ui/routes/keys.py`, `isekai/interface/ui/routes/videos.py`, `isekai/interface/ui/routes/video_sessions.py`.
- UI: `ui/src/video.ts`, `ui/src/views/MakeVideo.vue`, `ui/src/videoSession.ts`, `ui/src/components/VideoDrawer.vue`, `ui/src/types.ts`, `ui/src/test/wire.json`.
- Tests: `tests/test_video.py`, `tests/test_video_session.py`, `tests/test_video_finish.py`, `tests/test_flow.py`, `tests/test_artifact_bytes.py`, `tests/test_progress.py`, `tests/test_ui_videos.py`, `tests/test_ui_jobs.py`, `tests/record.py`, `tests/golden/video.json`, `ui/src/video.test.ts`, `ui/src/components/VideoDrawer.test.ts`.
- Documents: `docs/decisions.md`, `ui/design/spec.md`, `README.md`, `docs/data-flow.md`, `docs/pins.md`, `isekai/pipeline/README.md`, `isekai/shared/README.md`, `isekai/foundation/README.md`, `isekai/interface/README.md`, `isekai/interface/ui/README.md`.
- Debt: card 0207·R6 is taken; the release deletes it.
- Frozen, unchanged: `Dockerfile`, `config/image.json`, `config/models.json`, `isekai/boundary/pod_start.py`, `isekai/boundary/provision.py`.

## Not in this change

- Parallel downloads, and the paydown of the debt cards. Trigger: a change cut to close cards.
- Debt card 0211·S1, Make another of a one-way video queueing a loop. Trigger: a paydown change. `VideoDetail` carries no seconds, so Make another opens at the offer's default.
- Sound, frame-rate or size controls, and upscaling.
- An image rebuild or new models.
