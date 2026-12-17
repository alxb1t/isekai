# Video session screens — design

The app runs the video session as a third job, and draws everything from that job's slot. Verdict: ready to build, in
the phases of [tasks](tasks.md).

## Context

`isekai render --videos` makes the queued videos ([0207](../archive/0207-video-session/design.md)); the app queues
them and plays them, and runs no session. D1–D16 are the brief's rows for the video UI's versions; D1–D3, D7, D9–D13
were the queue's and the view's. D17 on are this version's.

```
③ dialog ─▶ POST /api/videos/quote   ─▶ quoted_videos: the verb's checks and price, free
   ⌘↵    ─▶ POST /api/videos/session ─▶ the video slot
video slot: volume up (video/) ─▶ render --videos --progress json ─▶ volume down, unless kept
                                      │ step lines, a line per video
                                      ▼
                        the job's videos ─▶ /events ─▶ ④ drawer · app bar · job strip · hub bar
```

## Goals / Non-Goals

Goals: quote, start, watch and stop a video session from the app, and see its pod and volume while they bill. The
non-goals are the proposal's [Not in this change](proposal.md#not-in-this-change).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | three versions, as the design's §10: **video queue**, then **video view**, then **video session**, each after the one before | one diff would be too large for review; the view second, so videos made from the terminal can be watched before the session's screens | — |
| [D2](#d2) | the motions are `videos/loop-wan/motions.json`, a name and a text each, in order; the design's five to start: breathing, hair in a breeze, a slight head tilt, a blink and a smile, camera only; restraint written into each text | the operator: motions come from the UI; a record keeps its motion's name and the whole prompt, so retuning one never rewrites an old video | — |
| [D3](#d3) | the sentence about the still is a template over the render's approved sheet fields, written at queue time, no model call | free and local; the prompt can be edited anyway | — |
| [D4](#d4) | where the design and the backend differ, the backend wins: 32 fps, 160 frames, 5 s; files beside the render; the quote from `config/render.json` at the price ceiling; `ui/design/spec.md` is written to match | what ships is the backend; the design's figures are the prototype's | — |
| [D5](#d5) | the session version adds a `models` step and the video's number to `render --videos --progress json`; `pod` and `teardown` stay as the job loop reads them | the drawer draws a models step and each video's tile | — |
| [D6](#d6) | the session version reads the video project's gpunit records, `video/.gpunit/`, into billing: the video pod's alert, the video volume's quiet item and band, each holding only the video slot | a video volume left open bills with no word in the app today | — |
| [D7](#d7) | the queue version makes `isekai show` list a run's videos | the video spec already requires it | — |
| [D8](#d8) | the design's answers to its open questions 6–9: `⇧V` is video wherever it stands; `j k` walk the chain on the large view; *Delete this render?* names its bakes and its videos; `↵` in the cell modal opens the still | the operator's; its 2–5 and 10 are settled by Q2 and the backend | — |
| [D9](#d9) | the view version's Compare plays videos side by side, started and looped together, `space` pausing both | every video is 160 frames | — |
| [D10](#d10) | the queue version takes `0206·S3`: a test proves `publish` refuses a request whose image went, and the card closes | the fix looks in place already; `0190·S1` stays open for its own design | — |
| [D11](#d11) | the five motions' starting texts, each after `Anime illustration, Live2D style, very limited motion.` and the sentence about the still: **breathing** "She breathes slowly and blinks once, quickly, her lips closed. Her body and clothes stay still. The camera does not move." · **hair in a breeze** "A light breeze stirs the tips of her hair, then they settle. She blinks once, quickly, her lips closed. The camera does not move." · **a slight head tilt** "She tilts her head very slightly, then returns to her first pose. Her hair follows softly. Her lips stay closed. The camera does not move." · **a blink and a smile** "She blinks once, quickly, and smiles faintly, her lips closed. Nothing else moves. The camera does not move." · **camera only** "She stays still. The camera pushes in very slowly." · the pronoun follows the template's subject (she, he, they) | the prototype's working wording, with *lips closed* and *a quick blink* against the open mouth and shut eyes it showed; restraint goes in the positive prompt, as a negative one does nothing at CFG 1 | — |
| [D12](#d12) | the sentence about the still takes, in order, framing, count, hair colour and silhouette, clothes, pose and background, each tag written as words, an empty field skipped; eyes, marks and expression are left to the motion | e.g. *Close portrait of a woman with long wavy blonde hair, in a black leather jacket, leaning against a wall, on a dark background.* | — |
| [D13](#d13) | the browser tests check the player's source and attributes, the chip, `space` and reduced motion, never a decode; the server tests check the clip is served with byte ranges; playback is judged by eye in the app | Playwright's Chromium has no H.264 decoder; Safari needs byte ranges, which Starlette's `FileResponse` answers | — |
| [D14](#d14) | the app runs a video session as Render does: the dialog's `⌘↵` runs `isekai render --videos … --progress json` as a child in the video slot, the video volume opened and closed from `video/`, with *Keep the volume open 4 hours* | D4: the app runs stages only as the CLI's children; one path for both kinds | — |
| [D15](#d15) | the phases below; each version's Acceptance is `make gate`; `make e2e` runs in CI after each push | the unattended run's sandbox cannot run the browser tests | — |
| [D16](#d16) | queue and view: build Sonnet 5.5 high; session: build Opus 5.5 high, its moderate phases Sonnet 5.5 high; each: conformance Sonnet 5.5 high, adversarial Opus 5.5 high, fix Sonnet 5.5 medium, cut and release Sonnet 5.5 high, `decide: recommended` | the session version holds the slot, the quote and billing, the riskiest parts | — |
| [D17](#d17) | `video_pod` steps `pod` `ready` when the endpoint answers, then `models` `starting`, then `done`, or `failed` when no try lands them | the drawer's pod boot ends where the models begin, and `pod ready` then means what a render's does | the models inside `pod starting` — the boot reads as running while they land |
| [D18](#d18) | each video made or left unmade prints an image line naming `video`, its number; an unmade one reads `failed` with a `message`, counts in `n` and lands nothing in the record | a failure says nothing on stdout until the next video lands, minutes later | reading the video records between lines |
| [D19](#d19) | the job holds the session's videos as the quote listed them, and the lines move them; no `video-sessions/` record is read, so a terminal video session is drawn nowhere and a restarted server holds none | the slot outlives the page and holds what is still to come, with each video's number and motion | reading `video-sessions/` as `sessions/` is read — a record holds neither |
| [D20](#d20) | `video_session.py` gains `priced` and `quoted_videos`; the verb and the app both price through them, the models counted in every session ([D26](../../../docs/decisions.md#d26--renders-run-on-a-rented-gpu)) | one price cannot disagree with itself, and the dialog never reads the models as skipped | pricing in the route |
| [D21](#d21) | `Wiring.video_volume` is a `Volume` whose gpunit runs in `video/` on the repository's `.env`; the job opens it before the child and closes it after unless kept, and opens none when every video is already on disk | a clip already paid for costs nothing to finish | the verb opening it — the render verb opens none either |
| [D22](#d22) | a rented job's commands and line reading go to `ui/session_job.py`, the video answers to `ui/shapes_video.py`, written to `ui/src/wireVideo.ts`, its routes to `ui/routes/video_sessions.py`, the page's calls to `ui/src/videoSessionApi.ts` | `jobs.py`, `shapes.py`, `wire.ts` and `api.ts` stand near the caps of `tests/test_ratchets.py` | a ratchet row, which [D56](../../../docs/decisions.md) forbids adding; squeezing `wire.ts` |
| [D23](#d23) | `Billing` reads `video/.gpunit/` beside `.gpunit/`, its state gaining `video: {pod, volume}`; a video pod alert or volume band holds the video button alone | each project has a pod and a volume of its own ([D6](#d6)) | one merged alert, which would hold both slots |
| [D24](#d24) | `⇧G` and `⇧V` switch the drawer when both sessions run; `⌃;` opens on the kind shown last, else started last; its label is `the session drawer` | [D8](#d8): `⇧V` is video wherever it stands | a second drawer key |

### D1

This version is **video session**. **Video queue** shipped as `0208-video-queue`, **video view** as `0209-video-view`.

### D2

The motions ship. The dialog and the drawer read each video's motion from its record.

### D3

Shipped, unchanged.

### D4

The estimate, the price and the steps are the backend's, and `ui/design/spec.md` says so.

### D5

Held by [D17](#d17) and [D18](#d18).

### D6

Held by [D23](#d23).

### D7

Shipped by `0208-video-queue`.

### D8

`⇧V` opens the video dialog on the hub and switches to the video session in the drawer ([D24](#d24)).

### D9

Shipped by `0209-video-view`.

### D10

Shipped by `0208-video-queue`.

### D11

Shipped, unchanged.

### D12

Shipped, unchanged.

### D13

Held by [Tests](#tests).

### D14

Held by [D19](#d19), [D20](#d20) and [D21](#d21).

### D15

[tasks](tasks.md) holds this version's phases.

### D16

The run's models. Nothing in this change.

### D17

The record's `steps` gain `models` with the rest. A landing that no try makes leaves `models` `failed` and the session
refused, as before.

### D18

`Steps.unmade` counts the video in `n` and calls no recorder. `not_sampled` prints its line before the endpoint is
asked again, so a video recorded `failed` has one even when the session then ends. A video never taken has none, nor the
one a disk fault ends the session on: each stays `waiting`.

### D19

A line names its video by `digest`, `flow`, `version`, `seed` and `video`. The page reads a `waiting` video as running
when it is the first of them while the pod is ready and the models are landed, and as queued again once the job ended.

A line names no collection, so it moves the first listed video with its names that is still `waiting`. While the job
runs, `surface.filming` answers for each of its `collections`, as `rendering` does, so no render with videos is deleted,
no approval cancelled and no video taken back, discarded or queued again while the volume comes up.

### D20

`quoted_videos` raises what the verb raises before it rents, and returns each record's refusal beside the videos. The
hub's offer counts the videos beside such a raise, and the dialog's route also disables while a video session holds a
named collection.

### D21

The steps of a session that opens no volume read `skipped` for `volume up` and `volume down`. Its quote prices it 0.

### D22

`jobs.py` keeps the slots and the one loop both rented kinds run through.

### D23

A video job's unanswered volume open or close raises the video volume alert, as a render's does its own.

`/billing` judges each project apart: a running session hides only its own project's state, and a running video job
counts as running, as a render does.

### D24

The switch reads `render ● 06:41 ⇧G │ video ● 12:05 ⇧V`, and stands only while both run.

## The lines

[D17](#d17) and [D18](#d18), as `render --videos --progress json` prints them:

```
{"step": "pod", "state": "starting"}
{"step": "pod", "state": "ready"}
{"step": "models", "state": "starting"}
{"step": "models", "state": "done"}
{"step": "image", "n": 1, "of": 2, "run": "…", "digest": "…", "flow": "…", "version": 1, "seed": "42", "video": 1, "state": "done"}
{"step": "image", "n": 2, "of": 2, "run": "…", "digest": "…", "flow": "…", "version": 1, "seed": "42", "video": 2, "state": "failed", "message": "…"}
{"step": "teardown", "state": "done"}
```

A render's image line is unchanged: it names no `video` and no `message`.

A `message` is the sentence the verb prints on standard error for that video, after `refused: `.

## The shapes

Declared in `isekai/interface/ui/shapes_video.py` ([D22](#d22)):

| shape | fields |
|---|---|
| `SessionVideo` | `collection`, `run`, `digest`, `flow`, `version` int, `seed` str, `video` int, `edit` int or null, `name` (the source's), `motion` str or null, `state` `waiting` · `made` · `failed`, `message` str or null |
| `VideoRow` | `collection`, `videos` (`SessionVideo`, `waiting`), `refused` str or null |
| `VideoQuote` | `collections` (`VideoRow`), `estimate` (`VideoEstimate`), `price` (`VideoPrice`), `disabled` str or null |
| `VideoEstimate` | `seconds`, `limit_s`, `boot_s`, `models_s`, `teardown_s`, `ceiling_s` |
| `VideoPrice` | `about`, `at_most`, `keep_open` |
| `VideoRunOffer` | `disabled` str or null, `queued` (this collection's), `others` (every other's) |

`shapes.JobSession` gains `videos` (`NotRequired`, a list of `SessionVideo`) and `since` (`NotRequired`, when the last
line of a video session was read). A video job's `of` is the number of its videos, and its `images` stays empty.

The routes:

| route | does |
|---|---|
| `GET /api/c/{collection}/video-offer` | the `VideoRunOffer` the hub's `⇧V` and bar read |
| `POST /api/videos/quote` | `{collections?, without}` → `VideoQuote`, free |
| `POST /api/videos/session` | `{collections, without, limit_s, videos, keep_open}` → the job, refused as a render's confirmation is |

A `without` entry is `{collection, run, flow, version, seed, video}`. The route turns it into the clip's path,
`<runs>/<run>/<flow>/outputs/<version>/<seed>.video-<video>.mp4`, refusing one that names no queued video.

## Tests

The change adds unit tests in pytest and vitest, at least one for each new scenario of [specs](specs/), and no
end-to-end test.

| layer | files | what |
|---|---|---|
| pytest | `tests/test_video_session.py`, `tests/test_progress.py` | the lines |
| pytest | `tests/test_ui_jobs.py` | the video job, its volume, Stop and the server's stop |
| pytest | `tests/test_ui_api.py`, `tests/test_ui_billing.py`, `tests/test_derive_wire.py` | the routes, billing, the second wire file |
| vitest | `ui/src/components/VideoDialog.test.ts`, `ui/src/components/VideoDrawer.test.ts`, `ui/src/components/VideoGroup.test.ts`, `ui/src/stores/*.test.ts` | the dialog, the drawer, the shell |
| e2e | — | 0 added tests, so 0 added runs; `git grep -c "def test_" -- tests/e2e` counts what stands |

The tests edited beside them: `tests/stages.py` and `tests/e2e/wiring.py` give the video volume a double,
`tests/e2e/test_import.py`'s mocked frame holds the video slot and billing, `tests/mutants.json` follows the lines of
`jobs.py`, and `tests/record.py` calls the new routes, `tests/record/routes.json` derived from it.

No end-to-end test: a browser run of a video session needs a double that returns a clip and a codec the browser kit
does not hold, and each behaviour is one a component test can fail for
([D13](#d13): the browser tests decode nothing).

The change deletes and merges no test. It renames one: `tests/test_ui_jobs.py`'s
`test_a_stream_opened_for_a_collection_starts_with_both_slots_and_its_hub` becomes
`test_a_stream_opened_for_a_collection_starts_with_every_slot_and_its_hub`, as the first frame now holds the video
slot beside the prepare and render slots.

## Dependencies

None.

## Risks / Trade-offs

- A video queued between the confirmation and the child's start is made and not drawn: a line naming no listed video
  is dropped. The limit still bounds the session.
- A video session run from the terminal raises the video pod alert in the app, as a terminal render does today.
- A render's volume past its window still leaves *Render* enabled, as before this change; only the video button holds
  on its band.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
