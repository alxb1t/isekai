---
bump: minor
version: v0.93
after: [0209-video-view]
---

# Video session screens

The app quotes and starts a video session, shows it in a drawer and in the shell, and reads the video project's
billing.

Reading map: [design](design.md) how the job, the quote and the drawer work, [tasks](tasks.md) its phases,
[specs](specs/) what it requires.

## Why

The app queues and plays videos, but only the terminal makes them. A video pod or volume left behind bills with no
word in the app.

## What Changes

`video`:

- MODIFIED *A video session has a pod and a volume of its own*: the app may open and close the volume around the
  session it runs.
- MODIFIED *A video session writes its record apart from a render's*: under `--progress json` it reports a `models`
  step, and a line for each video made or left unmade, with the video's number.

`ui`:

- ADDED *The app runs a video session as the CLI's child*: a third job slot, the video volume, Stop.
- ADDED *A video session is quoted and confirmed in a dialog*: `⇧V`, the estimate, the price and the volume line.
- ADDED *A video session opens in the drawer*: its steps, a tile per video, Stop, done and failed.
- ADDED *The shell shows both sessions*: a clock per running session, the job strip's video item and the Hub bar's video group.
- MODIFIED *The page is told of a job as it runs*: the snapshot holds the `prepare`, `render` and `video` job slots.
- MODIFIED *The running render opens in a drawer every screen offers*: `⌃;` is the session drawer's, shared with video.
- MODIFIED *Billing state is read from gpunit's own records*: the video pod and volume too, each holding only video.
- MODIFIED *Each command has one key, declared once, and none fires while typing*: the video dialog's `Mod+↵` spends
  too.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `ui`: the video session's screens, its job slot and its billing.
- `video`: the progress lines and who opens the volume.

## Impact

- `isekai/interface/`: `progress.py`, `video_session.py`, `wiring.py`, `ui/jobs.py`, `ui/billing.py`, `ui/app.py`,
  `ui/shapes.py`, `ui/surface.py`, new `ui/session_job.py`, `ui/shapes_video.py` and `ui/routes/video_sessions.py`.
- `isekai/boundary/gpu.py`, `tools/derive_wire.py`.
- `ui/src/`: the Hub, the shell, a video dialog, a video drawer, the billing page.
- `ui/design/spec.md`, `docs/decisions.md`, `THREAT_MODEL.md`, `README.md`, `docs/data-flow.md`, `docs/modules.md`
  and the layer READMEs.
- Tests: `tests/test_progress.py`, `tests/test_video_session.py`, `tests/test_ui_jobs.py`, `tests/test_ui_api.py`,
  `tests/test_ui_billing.py`, `tests/test_derive_wire.py`, `tests/test_ui_placement.py`, `tests/test_ui_propose.py`,
  `tests/test_ui_tattoo.py`, `tests/test_propose.py`, `tests/stages.py`, `tests/e2e/wiring.py`,
  `tests/e2e/test_import.py`, `tests/mutants.json`, `tests/record.py`, `tests/record/routes.json`.
- Money: a second act in the app spends, the video dialog's confirmation.

## Not in this change

- Sound, length, frame-rate or size controls; motion previews.
- An image rebuild.
- Parallel model downloads: a version of its own, queued after this one (the operator, 2026-12-17).
- Showing a video session run from the terminal: built when the operator wants such a session drawn.
