# the video UI · a minor · hard · 2026-12-17

**The app's video screens: make a video of an image, a dialog that quotes and starts a video session, its drawer, and a video's view that plays it.**

At cf9a8f3a, 2026-12-17.

## Facts

The design is journey J10, in the checkout's ignored data at `.data/video/design/design_handoff_video/` (`README.md`, 28 frames, `source/css/video.css`), untracked so uncited. Its §10 splits it into three versions: video queue (① make a video, the chain's video rows, the queued view, the Hub badge), video session (③ the dialog, ④ the drawer, the third slot, the video volume's strip item and band, the bar's video group) and video view (⑤ playback, Delete, the failed and missing states, Compare). It draws 16 fps, 80 frames, files under `<collection>/videos/` and 19 min / $0.23 / $0.34, the prototype's figures. Checks: 7 debt cards, under the paydown line of 10; a minor each; no package.

- The backend makes 160 frames at 32 fps (`videos/loop-wan/graph.json:14-24`, `isekai/pipeline/video.py:72` at `cf9a8f3a`)
- A video sits beside its render, numbered per seed (`isekai/foundation/layout.py:337-347`, `isekai/foundation/layout.py:380-400` at `cf9a8f3a`)
- A video session quotes from `config/render.json` at the price ceiling, its price computed inline (`config/render.json:2-9`, `isekai/interface/video_session.py:254-277` at `cf9a8f3a`)
- `isekai video` takes an image, `--prompt`, `--motion`, `--edited` and `--seed`, and `--again` alone (`isekai/interface/verbs/videos.py:32-36`, `isekai/interface/verbs/videos.py:65-95` at `cf9a8f3a`)
- `isekai render --videos` shares `--limit`, `--session`, `--without` and `--progress json` with the image render (`isekai/interface/verbs/session.py:10-71` at `cf9a8f3a`)
- `--progress json` prints step lines and image lines (`isekai/interface/progress.py:1-10` at `cf9a8f3a`)
- A made video's progress line names its run, flow, version and seed, not its number (`isekai/interface/video_session.py:227-235` at `cf9a8f3a`)
- The models land under no step of their own (`openspec/changes/archive/0207-video-session/design.md:45` at `cf9a8f3a`)
- No motion list exists, `--motion` is a free label, and the app's screens were left to this version (`isekai/interface/verbs/videos.py:76`, `openspec/changes/archive/0207-video-session/design.md:17` at `cf9a8f3a`)
- A video's record holds recipe, digests, source, size, prompt, motion, edited, seed, outcome and `at`, no fps or frames (`isekai/foundation/artifacts.py:388-415` at `cf9a8f3a`)
- `estimate_videos` sits beside the image quote's `Quote` (`isekai/interface/plan.py:162-180`, `isekai/interface/plan.py:391` at `cf9a8f3a`)
- A video session holds `video-sessions/hold.lock` beside its records (`isekai/foundation/library.py:146-179` at `cf9a8f3a`)
- `isekai show` prints nothing about videos though the spec says it reads them (`isekai/interface/run_view.py:268-273`, `openspec/specs/video/spec.md:66-68` at `cf9a8f3a`)
- The app has two job slots, the render child run with `--progress json` (`isekai/interface/ui/jobs.py:68`, `isekai/interface/ui/jobs.py:133`, `isekai/interface/ui/jobs.py:587` at `cf9a8f3a`)
- The design spec's rules 1.3 and 1.6-1.8: one accent, two slots, money only after the Render quote, the Render dialog has no URL (`ui/design/spec.md:18-28` at `cf9a8f3a`)
- Billing reads only the image project's gpunit records under `.gpunit/` (`isekai/interface/ui/billing.py:1-12`, `isekai/boundary/gpu.py:263-267` at `cf9a8f3a`)
- The app's only video code refuses a render's delete or an approval's cancel beside a video session (`isekai/interface/ui/routes/images.py:205-222`, `isekai/interface/ui/surface.py:210-217` at `cf9a8f3a`)
- The routes the screens join (`ui/src/routes.ts:15-45` at `cf9a8f3a`)
- Images are served through Starlette's `FileResponse`, and nothing serves an MP4 yet (`isekai/interface/ui/app.py:256` at `cf9a8f3a`)
- Browser tests: vitest in the gate, Playwright's `make e2e` outside it, run by CI (`./Makefile:6-28` at `cf9a8f3a`)
- Card `0206·S3` looks fixed already: `publish` checks the image and makes no parent (`isekai/pipeline/video.py:296-307`, `.factory/debt/0206-S3.md:10` at `cf9a8f3a`)
- Card `0190·S1` triggers on a change that opens the thumbnail routes (`.factory/debt/0190-S1.md:11` at `cf9a8f3a`)
- D36 lets one image and one video session run at once, the app running the image's as a child (`docs/decisions.md:851-862` at `cf9a8f3a`)
- D78: a video is requested free, and lives and dies with its render (`docs/decisions.md:116` at `cf9a8f3a`)
- Only `open-backlog-cards` has a watch, 10, and none is past it (`metrics/catalogue.toml:27-34` at `cf9a8f3a`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q1 | three versions, as the design's §10: **video queue**, then **video view**, then **video session**, each after the one before | one diff would be too large for review; the view second, so videos made from the terminal can be watched before the session's screens |
| Q2 | the motions are `videos/loop-wan/motions.json`, a name and a text each, in order; the design's five to start: breathing, hair in a breeze, a slight head tilt, a blink and a smile, camera only; restraint written into each text | the operator: motions come from the UI; a record keeps its motion's name and the whole prompt, so retuning one never rewrites an old video |
| Q3 | the sentence about the still is a template over the render's approved sheet fields, written at queue time, no model call | free and local; the prompt can be edited anyway |
| Q4 | where the design and the backend differ, the backend wins: 32 fps, 160 frames, 5 s; files beside the render; the quote from `config/render.json` at the price ceiling; `ui/design/spec.md` is written to match | what ships is the backend; the design's figures are the prototype's |
| Q5 | the session version adds a `models` step and the video's number to `render --videos --progress json`; `pod` and `teardown` stay as the job loop reads them | the drawer draws a models step and each video's tile |
| Q6 | the session version reads the video project's gpunit records, `video/.gpunit/`, into billing: the video pod's alert, the video volume's quiet item and band, each holding only the video slot | a video volume left open bills with no word in the app today |
| Q7 | the queue version makes `isekai show` list a run's videos | the video spec already requires it |
| Q8 | the design's answers to its open questions 6–9: `⇧V` is video wherever it stands; `j k` walk the chain on the large view; *Delete this render?* names its bakes and its videos; `↵` in the cell modal opens the still | the operator's; its 2–5 and 10 are settled by Q2 and the backend |
| Q9 | the view version's Compare plays videos side by side, started and looped together, `space` pausing both | every video is 160 frames |
| Q10 | the queue version takes `0206·S3`: a test proves `publish` refuses a request whose image went, and the card closes | the fix looks in place already; `0190·S1` stays open for its own design |
| Q11 | the five motions' starting texts, each after `Anime illustration, Live2D style, very limited motion.` and the sentence about the still: **breathing** "She breathes slowly and blinks once, quickly, her lips closed. Her body and clothes stay still. The camera does not move." · **hair in a breeze** "A light breeze stirs the tips of her hair, then they settle. She blinks once, quickly, her lips closed. The camera does not move." · **a slight head tilt** "She tilts her head very slightly, then returns to her first pose. Her hair follows softly. Her lips stay closed. The camera does not move." · **a blink and a smile** "She blinks once, quickly, and smiles faintly, her lips closed. Nothing else moves. The camera does not move." · **camera only** "She stays still. The camera pushes in very slowly." · the pronoun follows the template's subject (she, he, they) | the prototype's working wording, with *lips closed* and *a quick blink* against the open mouth and shut eyes it showed; restraint goes in the positive prompt, as a negative one does nothing at CFG 1 |
| Q12 | the sentence about the still takes, in order, framing, count, hair colour and silhouette, clothes, pose and background, each tag written as words, an empty field skipped; eyes, marks and expression are left to the motion | e.g. *Close portrait of a woman with long wavy blonde hair, in a black leather jacket, leaning against a wall, on a dark background.* |
| Q13 | the browser tests check the player's source and attributes, the chip, `space` and reduced motion, never a decode; the server tests check the clip is served with byte ranges; playback is judged by eye in the app | Playwright's Chromium has no H.264 decoder; Safari needs byte ranges, which Starlette's `FileResponse` answers |
| Q14 | the app runs a video session as Render does: the dialog's `⌘↵` runs `isekai render --videos … --progress json` as a child in the video slot, the video volume opened and closed from `video/`, with *Keep the volume open 4 hours* | D4: the app runs stages only as the CLI's children; one path for both kinds |
| Q15 | the phases below; each version's Acceptance is `make gate`; `make e2e` runs in CI after each push | the unattended run's sandbox cannot run the browser tests |
| Q16 | queue and view: build Sonnet 5.5 high; session: build Opus 5.5 high, its moderate phases Sonnet 5.5 high; each: conformance Sonnet 5.5 high, adversarial Opus 5.5 high, fix Sonnet 5.5 medium, cut and release Sonnet 5.5 high, `decide: recommended` | the session version holds the slot, the quote and billing, the riskiest parts |
| C1 | decided by the cutter: `/billing` judges each project apart; a running session hides only its own project's state, and a running video job counts as running | a video pod alert during a render would otherwise show no way out |
| C2 | decided by the cutter: a running video job refuses a delete of a render with videos and an approval's cancel in its collections | its child takes the lock only after the volume is open and billing; a render with no video is deleted as before |
| C3 | decided by the cutter: a progress line moves the first listed video with its names that is still waiting | a line names no collection, so two collections can hold videos it cannot tell apart |
| C4 | decided by the cutter: a video the endpoint or the finish leaves unmade gets its line before the endpoint is asked again; one a disk fault ends the session on gets none | a video recorded failed must not read as queued again; a disk fault refuses the session and the video stays queued |
| C5 | decided by the cutter: the video offer and quote routes are recorded, the session route left to a child, and the record re-derived with the new billing shape | the route and shape tests fail on an unrecorded route or a stale record |
| C6 | decided by the cutter: the task that adds the video slot re-derives the page's wire | the slot's kinds are derived into it, so it would be stale inside that phase |
| C7 | decided by the cutter: the billing page task's check is the scenario's key in its test file, which mounts the page and the shell | the file's run passes before any new test is written |
| C8 | decided by the cutter: the Hub's video key and dialog logic go to a composable of their own | the Hub view stands near its line cap |

## Dependencies

None.

## Phases

**video-queue**

1  the motions, the sentence about the still, and the offer ① reads: motions, prompt, size line, a new seed · moderate
2  the request through `isekai video` as the CLI's child, its refusals, and *Take back* through `isekai discard` · moderate
3  ① make a video: its routes, the motion list, the prompt's edit and its way back, the seed, *Queue*, the Leave dialog, its keys · hard
4  ② the chain's video rows, `j k` on the chain, the queued video's view with *Take back* · moderate
5  ⑥ the Hub's badge and the cell modal's count; `isekai show` lists videos; `0206·S3` proved and closed · moderate
6  the documents: J10's queue part in `ui/design/spec.md`, the decisions, the operator's pages · moderate

**video-view**

1  a made video's clip served, MP4 with byte ranges · moderate
2  ⑤ a video's view: playback, the chip, `space`, reduced motion, the record · moderate
3  *Delete this video?*, *Delete this render?* naming bakes and videos, the failed view and *Queue again*, the missing state · moderate
4  *Make another*: ① prefilled from a video · moderate
5  Compare with a video on either side, started and looped together · moderate
6  the documents: J10's view part in `ui/design/spec.md`, the decisions, the operator's pages · moderate

**video-session-screens**

1  `render --videos --progress json`: a `models` step and each made video's number · moderate
2  the video job slot: the CLI's child, the video volume from `video/`, Stop · hard
3  the video quote and ③ the video dialog: rows, tiles with captions, take-out, the estimate, the price, the volume line · hard
4  ④ the video session in the drawer, the switch when both run, Stop, done and failed · hard
5  the shell: two clocks, the JobStrip's video item, the Hub bar's video group · moderate
6  billing: the video pod and the video volume read from `video/.gpunit/`, the alert, the quiet item, the band, each holding the video slot · moderate
7  the documents: J10's session part in `ui/design/spec.md`, rule 1.6's three slots, D36 in the app, the operator's pages · moderate

## Not in this

- Sound, length, frame-rate or size controls; motion previews.
- An image rebuild.

- Parallel model downloads: a version of its own, queued after this one (the operator, 2026-12-17).


## For the cut

1. **video-queue** · minor · after: none · beside: none · debt: [0206·S3] · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `test -f videos/loop-wan/motions.json` exits 0; phase 5 `uv run pytest tests/test_video.py tests/test_run_view.py -k video` passes; phase 6 `git grep -n "J10" -- ui/design/spec.md` prints a line.
2. **video-view** · minor · after: video-queue · beside: none · debt: none · decide: recommended
   - models: build claude-sonnet-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `uv run pytest tests/test_ui_api.py -k video` passes; phase 6 `git grep -n "J10" -- ui/design/spec.md` prints a line.
3. **video-session-screens** · minor · after: video-view · beside: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `uv run pytest tests/test_video_session.py -k progress` passes; phase 6 `uv run pytest tests/test_ui_api.py -k billing` passes and `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits 0; phase 7 `git grep -n "Three job slots" -- ui/design/spec.md` prints a line.

Cut 2026-12-17 as 0208-video-queue at 3ec6e741.
Cut 2026-12-17 as 0209-video-view at 3f6984da.
