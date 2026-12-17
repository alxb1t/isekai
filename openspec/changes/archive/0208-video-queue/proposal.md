---
bump: minor
version: v0.91
debt: [0206·S3]
---

# Video queue

The app queues a video of a render: pick a motion, edit its prompt, queue it free, and take it back.

Reading map: [design](design.md) says what is decided, [tasks](tasks.md) the phases, [brief](brief.md) the source.

## Why

A video can be requested from the terminal alone, with a prompt written by hand. The app has no motion list, no
prompt and no sign of which renders have videos.

## What Changes

- `video`, *A video recipe is one flat directory pinned by its digest*: the recipe holds `motions.json`, outside the
  digest.
- `video`, *A video's prompt is composed from a motion and the still's sheet*: new; the motions and the sentence.
- `video`, *A video's files sit beside its render*: `isekai show` lists each video.
- `video`, *A request that would waste a paid clip is refused*: an image deleted as its record lands leaves none.
- `sheet`, *A schema is a declared field list inside its flow*: the one ordering is the render prompt's; the video
  sentence keeps its own.
- `ui`, *A video of an image is made on a screen of its own*: new; *Make a video* and `⇧V`.
- `ui`, *The app queues and takes back a video through the CLI's child*: new.
- `ui`, *A render's large view lists its videos, and a queued video has a view of its own*: new; `j` `k`.
- `ui`, *The Hub and the cell modal say how many videos a render has*: new.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `video`: motions, the composed prompt, `show`, the refusal of a deleted image.
- `sheet`: the one field ordering is the render prompt's.
- `ui`: the video screens of the queue.

## Impact

- `videos/loop-wan/motions.json`, `isekai/foundation/video.py`, `isekai/foundation/layout.py`,
  `isekai/pipeline/video.py`, `isekai/interface/run_view.py`.
- `isekai/interface/ui/`: a child runner, routes, shapes, the Hub's and the render's listings.
- `ui/src/`: the make-a-video screen, the chain, the queued video's view, the Hub's badge.
- `tests/record.py`, `tests/record/`, `ui/src/wire.ts`: the new routes, regenerated.
- `tests/test_sheet_schema.py`: the one-ordering check exempts the video sentence's module from its field-name text check.
- `isekai/README.md`, `isekai/interface/README.md`: the new modules.
- `ui/design/spec.md`, `docs/`, `README.md`.
- Card `0206·S3` closes.

## Not in this change

- Sound, length, frame-rate or size controls; motion previews.
- An image rebuild.
- Parallel model downloads: a version of its own, queued after this one (the operator, 2026-12-17).
- Playing a video, deleting a made one and comparing videos: when the app serves a clip.
- A video session in the app, its quote and billing: when videos made from the terminal can be watched in the app.
