---
bump: minor
version: v0.89
---

# Video request

A finished render becomes a short, silent, looping video, queued free from the terminal and rendered in a session of its own.

This change is the first half: the recipe, the video's files, the request and the delete. Read [design](design.md) for
the decisions, [tasks](tasks.md) for the phases, [specs](specs/) for the requirements and [brief](brief.md) for the
evidence.

## Why

The operator wants a finished render to move. A paid clip needs a request that costs nothing and cannot be wasted, and
a delete that leaves no likeness behind, so both land before anything rents a GPU
([D9](design.md#d9)).

## What Changes

- **A video recipe is one flat directory pinned by its digest**: `videos/loop-wan/`.
- **The video's models have a manifest of their own**: `config/video_models.json`, derived by
  `tools/derive_video_models.py`.
- **A video's files sit beside its render**: `<seed>.video-<k>.mp4`, its record and the pod's raw clip.
- **A video is requested from a finished image, free and local**: `isekai video <image> --prompt <text>`.
- **A request that would waste a paid clip is refused**.
- **A failed video waits to be queued again**: `isekai video --again <video>`.
- **A delete takes a video, and every video of what goes**: `isekai discard <video>`, and every discarded render or edit.
- **The discard verb deletes a render named by its image path**, modified: it takes a video's path too.

## Capabilities

### New Capabilities

- `video`: the recipe, its models, a video's files, the request, `--again` and the delete.

### Modified Capabilities

- `cli`: the discard verb takes a video's path.

## Impact

- New: `videos/loop-wan/graph.json`, `videos/loop-wan/video.json`, `config/video_models.json`,
  `tools/derive_video_models.py`, `isekai/foundation/video.py`, `isekai/pipeline/video.py`,
  `isekai/interface/verbs/videos.py`, `tests/test_video.py`, `tests/golden/video.json`.
- Changed code: `isekai/foundation/layout.py`, `isekai/foundation/run.py`, `isekai/foundation/artifacts.py`,
  `isekai/foundation/discard.py`, `isekai/interface/run_view.py`, `isekai/interface/cli.py`,
  `isekai/interface/verbs/__init__.py`, `isekai/interface/verbs/drafts.py`, `Makefile`.
- Changed tests: `tests/test_package_paths.py`, `tests/test_flow.py`, `tests/test_derivation.py`,
  `tests/test_artifact_bytes.py`, `tests/test_run_view.py`, `tests/test_pipeline_cli.py`, `tests/record/verbs.json`.
- Documents: `README.md`, `docs/decisions.md`, `docs/data-flow.md`, `docs/modules.md`, `docs/pins.md`,
  `docs/principles.md`, `isekai/foundation/README.md`, `isekai/pipeline/README.md`, `isekai/interface/README.md`.
- The app's delete of a render deletes its videos, through `delete_render`.
- Unchanged: `config/models.json`, `config/image.json`, the pod image, `isekai render`.
- A queued video waits: nothing renders it until a video session exists, the next change.

## Not in this change

- The video session: `ffmpeg`, `video/gpunit.toml`, `isekai render --videos`, the finish on the Mac and the guards on a
  delete beside a video session. It is the change after this one.
- The app: no button, dialog, job slot or player, no list of motions and no sentence about the still. That is the version after, from the design.
- An image rebuild.
- Sound, length, frame rate or size controls; upscaling; MiniMax H3.
