---
bump: minor
version: v0.94
---

# Video oneway

A one-way video recipe for larger motions, with its own motion buttons.

Reading map: [design](design.md) says what is decided, [tasks](tasks.md) the phases, [brief](brief.md) the source.

## Why

Every video is a subtle loop: its graph pins the still as the first and the last frame, and each motion is written to
come back to the first pose. A motion that ends somewhere else, walking away or raising both hands, cannot be asked for.

## What Changes

- `video`, *A motion picks the recipe a video is requested under*: new; `--recipe`, and `loop-wan` by default.
- `video`, *The one-way recipe starts at the still and ends where its motion does*: new; `videos/oneway-wan/`.
- `video`, *A video's finish takes it to the still's colours, and closes a loop's*: new; a one-way clip is not faded.
- `video`, *A video's finish takes it to the still's colours and closes its loop*: removed; renamed to the one above.
- `video`, *A video recipe is one flat directory pinned by its digest*: each tracked recipe loads.
- `video`, *The video's models have a manifest of their own*: it declares the files of every recipe's graph.
- `video`, *A video is requested from a finished image, free and local*: the request takes `--recipe`.
- `video`, *A request that would waste a paid clip is refused*: a recipe that is not the motion's.
- `video`, *A video is made from its still, and its paid clip is kept first*: a one-way video runs its own graph.
- `video`, *A video's prompt is composed from a motion and the still's sheet*: the offer holds every recipe's motions
  and names each one's recipe.
- `ui`, *A video of an image is made on a screen of its own*: the motions stand in a *loop* and a *one-way* group.
- `ui`, *The app queues and takes back a video through the CLI's child*: the offer names each motion's recipe.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `video`: a second recipe, the choice between them, and a finish by recipe.
- `ui`: the make-a-video screen's groups.

## Impact

- `videos/oneway-wan/`, new, pinned in `tests/test_flow.py`.
- `isekai/pipeline/video.py`, `isekai/shared/finish.py`, `isekai/interface/verbs/videos.py`,
  `isekai/interface/ui/shapes.py`.
- `ui/src/video.ts`, `ui/src/views/MakeVideo.vue`, `ui/src/wire.ts`.
- `docs/decisions.md` D78, `ui/design/spec.md` J10, `docs/data-flow.md`, `docs/pins.md`, `README.md`,
  `isekai/pipeline/README.md` and `isekai/shared/README.md`.
- `tests/test_flow.py`, `tests/test_video.py`, `tests/test_video_finish.py`, `tests/test_video_session.py`,
  `tests/test_ui_videos.py`, `tests/record/verbs.json`, `tests/record/routes.json` and `ui/src/video.test.ts`.
- No image rebuild, no new model, no new dependency; a queued loop video stays current.

## Not in this change

- A setting for a clip's seconds, chained segments and a quote by length: a change of their own, after this one.
- Parallel downloads; the paydown.
- Sound, frame-rate or size controls; upscaling.
- An image rebuild or new models.
- A player that stops at a one-way clip's end.
