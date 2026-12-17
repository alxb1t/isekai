---
bump: minor
version: v0.90
after: [0206-video-request]
---

# Video session

A finished render becomes a short, silent, looping video, queued free from the terminal and rendered in a session of its own.

This change is the second half: the session that makes the queued videos. Read [design](design.md) for the decisions,
[tasks](tasks.md) for the phases, [specs](specs/) for the requirements and [brief](brief.md) for the evidence.

## Why

The request, the video's files and the delete land first, in `0206-video-request`, and nothing renders what is queued.
Videos need other models, a bigger card and an h264 codec on the Mac, so they get a session of their own
([D1](design.md#d1), [D7](design.md#d7)).

## What Changes

- **The Mac reads and writes a video with its own ffmpeg**: `brew install ffmpeg`, checked before anything is rented.
- **A video's finish takes it to the still's colours and closes its loop**, on the Mac.
- **A video session has a pod and a volume of its own**: `video/gpunit.toml`, port 8189.
- **The video's models are landed over SSH by the image's own fetcher**, with no image rebuild.
- **A video is made from its still, and its paid clip is kept first**: the raw file, then the finished video.
- **A video that fails on the pod stays failed**, until `isekai video --again` queues it.
- **`render --videos` renders the queued videos alone, free work first**.
- **A video session's limit and price are estimated from its videos**.
- **A video session writes its record apart from a render's**: `<collection>/video-sessions/`.
- **A video session holds its runs roots against a delete and a cancel**, in the terminal and the app.
- **A pod boots only the image the repository pins by digest**, modified: `video/gpunit.toml` names it too.
- **A render with no request renders every approval short of its count**, modified: not under `--videos`.

## Capabilities

### New Capabilities

None. `video` comes from `0206-video-request`, and this change adds requirements to it.

### Modified Capabilities

- `video`: the codec, the finish, the video session and its guards.
- `pod-image`: the video session's spec names the pinned image too.
- `cli`: `render` with no request renders approvals only without `--videos`.

## Impact

- New: `video/gpunit.toml`, `isekai/boundary/ffmpeg.py`, `isekai/shared/finish.py`,
  `isekai/interface/video_session.py`, `tests/test_video_finish.py`, `tests/test_video_session.py`.
- Changed code: `isekai/boundary/gpu.py`, `isekai/pipeline/video.py`, `isekai/foundation/artifacts.py`,
  `isekai/foundation/library.py`, `isekai/foundation/discard.py`, `isekai/interface/render.py`,
  `isekai/interface/plan.py`, `isekai/interface/requests.py`, `isekai/interface/cli.py`,
  `isekai/interface/verbs/session.py`, `isekai/interface/verbs/drafts.py`, `isekai/interface/verbs/runner.py`,
  `isekai/interface/ui/surface.py`, `isekai/interface/ui/routes/images.py`,
  `isekai/interface/ui/routes/reviewing.py`, `config/render.json`.
- Changed tests: `tests/test_render.py`, `tests/test_ratchets.py`, `tests/test_ui_api.py`, `tests/record/verbs.json`.
- Documents: `docs/decisions.md`, `docs/principles.md`, `THREAT_MODEL.md`, `AGENTS.md`, `README.md`,
  `docs/data-flow.md`, `docs/modules.md`, `docs/pins.md`, `isekai/README.md`, and the `README.md` of
  `isekai/boundary/`, `isekai/shared/`, `isekai/foundation/`, `isekai/pipeline/` and `isekai/interface/`.
- Money: `isekai render --videos` rents a pod and, by the operator's hand, a 70 GB volume. The build rents nothing.
- Unchanged: the image's build file, its pinned digest and model manifest, the image session's spec and the
  dependencies.
- The app's billing view reads the image session's records alone, so it shows no video pod or volume.

## Not in this change

- The app: no button, dialog, job slot or player, no list of motions and no sentence about the still. That is the version after, from the design.
- An image rebuild.
- Sound, length, frame rate or size controls; upscaling; MiniMax H3.
