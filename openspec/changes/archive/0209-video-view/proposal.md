---
bump: minor
version: v0.92
after: [0208-video-queue]
---

# Video view

A made video is watched in the app, deleted, made again and compared.

Reading map: [design](design.md) holds the decisions and the test cost, [tasks](tasks.md) the phases,
[brief](brief.md) what was settled.

## Why

The queue version lists a made video and opens nothing: it is watched in a file browser. A failed one is queued again, and
a finished one deleted, from the terminal alone.

## What Changes

The `ui` requirements, added:

- **A made video's clip is served, whole and by byte range** — the route the player reads.
- **A made video's view plays it** — the player, its chip, `space`, *reduce motion*.
- **A made video whose clip is gone reads missing** — its word and its way out.
- **A made, failed or missing video is deleted from its view after asking** — *Delete this video?*.
- **A failed video's view says why and queues it again** — *Queue again*.
- **Make another opens the make-a-video screen filled from a video**.
- **Compare sets a video beside an image or a video, played together**.

Modified:

- **A version says what it was, and Compare sets an image beside any image of its source** — the pick and the heads hold
  videos.
- **The large view deletes its render after asking, and the Hub opens on its cell** — the dialog names the bakes and videos.
- **Each command has one key, declared once, and none fires while typing** — `⇧⌫` on a video's view, `space` where one
  plays.
- **The app queues and takes back a video through the CLI's child** — why a paid clip may go from the app.
- **A render's large view lists its videos, and a queued video has a view of its own** — every video but a damaged one
  has a view.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ui`

## Impact

| part | files |
|---|---|
| the server | `isekai/interface/ui/`: the routes, `videos.py`, `shapes.py`, `app.py` |
| the page | `ui/src/`: the large view, Compare, the make-a-video screen, a new player |
| the recorded answers | `tests/record.py`, `tests/record/` |
| the documents | `ui/design/spec.md`, `docs/decisions.md`, `docs/data-flow.md`, `docs/modules.md`, `README.md`, `isekai/interface/README.md`, `isekai/interface/ui/README.md` |

No change to the CLI, the pipeline, the image or a dependency.

## Not in this change

- Sound, length, frame-rate or size controls; motion previews.
- An image rebuild.
- Parallel model downloads: a version of its own, queued after this one (the operator, 2026-12-17).
- Running a video session from the app, its dialog, drawer and billing: the session version.
