# Video view — design

A made video gets a view that plays it, with its delete, its way to be made again and its place in Compare. Verdict:
ready to build, in the phases of [tasks](tasks.md).

## Context

The queue version (`0208-video-queue`) shipped the make-a-video screen, the chain's video rows and the queued video's
view. A made or failed video's row opens nothing, and no route serves a clip.

```
chain row ─▶ queued  ─▶ the still + Take back                       (stands)
          ─▶ made    ─▶ the player + Delete · Make another · Compare  (new)
          ─▶ failed  ─▶ the still + Queue again · Delete · Make another
          ─▶ missing ─▶ the still + Delete · Make another
          ─▶ damaged ─▶ no view                                     (stands)
```

The rows below [D1](#d1)–[D16](#d16) are the brief's ([brief](brief.md)); D5, D6 and D14 are the session version's.

## Goals / Non-Goals

**Goals:** what the brief's video-view phases name. **Non-goals:** running a video session from the app, sound, size,
length or frame-rate controls, motion previews.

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
| [D17](#d17) | `GET …/videos/{n}/clip` serves a made video's clip through `Surface.file_response`, `video/mp4`, `Cache-Control: no-cache`, `nosniff`; `playable` in `ui/videos.py` is the one judge of a clip that can play | Starlette's `FileResponse` answers ranges; a freed number goes to the next video | a digest in the address; no cache header |
| [D18](#d18) | a made video's view draws `VideoPlayer.vue` in place of the still; its chip reads what the player was last asked to do | the browser tests decode nothing ([D13](#d13)), so a chip read off `play` events would never move in them | native `controls`; reading the chip off media events |
| [D19](#d19) | every video row but a damaged one opens its view; the record adds its `at` and marks an edited prompt | a video is watched, queued again or deleted on its own view | views for made videos alone |
| [D20](#d20) | `missing` is a state the server derives: recorded `made`, clip not a file; the record is not written | the CLI's record is the truth of what a session did | a `missing` outcome in the record |
| [D21](#d21) | a finished video is deleted by its own route, `POST …/videos/{n}/discard`; *Take back*'s `DELETE` keeps taking a queued one alone | a video made since a queued view opened must not be deleted by that view's *Take back* | one `DELETE` branching on the state |
| [D22](#d22) | *Queue again* is `POST …/videos/{n}/again`, which runs `isekai video --again` | [D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children) | rewriting the record in the server |
| [D23](#d23) | *Delete this render?* names each bake and video: `edit 1 · video 1 · video 2` | [D8](#d8) says it names them | counts |
| [D24](#d24) | *Make another* carries `?from=<n>` to the make-a-video screen; leaving that screen asks as it does for any edit held | one screen; a prefilled edit is an edit | a second screen; a second leave rule |
| [D25](#d25) | Compare keeps its addresses and names a video side by query: `?n=<k>` for the image it started from, `?withN=<k>` for the one picked | the render's address stays the pair's | new video paths beside each compare path |
| [D26](#d26) | two videos carry no `loop`; `ui/src/video.ts` starts both when both can play and again when both ended | a video that loops itself never ends, so the pair would drift | `loop` on each |

### D1

This version is **video view**. **Video queue** shipped as `0208-video-queue`.

### D2

The motions ship. *Make another* reads them through the offer.

### D3

The composed prompt is the offer's.

### D4

The view plays the backend's clip, and `ui/design/spec.md` says so.

### D5

The session version's.

### D6

The session version's.

### D7

Shipped by `0208-video-queue`.

### D8

On a finished video `⇧V` is *Make another*, `j k` walk the chain, and the delete dialog names. `↵` in the cell modal
stands.

### D9

Held by [D26](#d26).

### D10

Shipped by `0208-video-queue`.

### D11

Shipped, unchanged.

### D12

Shipped, unchanged.

### D13

Held by [D18](#d18) and [Tests](#tests).

### D14

The session version's.

### D15

[tasks](tasks.md) holds this version's phases.

### D16

The run's models. Nothing in this change.

### D17

`def playable(group, seed, k) -> Path` in `isekai/interface/ui/videos.py` reads `whole_record`, returns the clip's path,
or refuses:

| the record | the refusal |
|---|---|
| queued, failed | `<clip>: the video is <outcome>; it has no clip to play` |
| made, no clip file | `<clip>: its record is there, its clip is gone; run `…discard <path>` to delete it` |
| unreadable | `whole_record`'s own |

The missing view's `reason` is the second sentence, so one function words it. The route is `read_video_clip` in
`routes/videos.py`, its row in `ROUTES`, its line in `app.py`'s route list.

The recorder records it on a made video: `served()` in `tests/record.py` writes that video, record and small clip, into
the `OTHER_FLOW` render's group of its library copy, and the call runs before that render's delete.

### D18

```
<video src=clip poster=still muted loop playsinline preload="auto" :autoplay="!reduced">
chip: "playing" | "paused"  <- wanted, a ref: starts !reduced; space, chip and click flip it
```

`reduced` is `matchMedia('(prefers-reduced-motion: reduce)').matches`, read as the view opens. A `play()` that the
browser refuses is caught and leaves the chip as asked. `space` is the command `id: 'play'` of `RenderLarge.vue`, which
calls the player's exposed `toggle`, and is not offered while a button or a link holds focus (`isControl`).

The browser test writes a made video into the `served.shown` render's group, reads the player and chip, presses `space`,
reloads under `page.emulate_media(reduced_motion="reduce")`, and removes the video's files in a `finally`.

### D19

`viewTo` in `ui/src/video.ts` and the row in `BakeChain.vue` open a video row where `state !== 'damaged'`. The `j` `k`
test's chain gains a damaged video, which the walk steps over.

A video view keeps the queued view's record rows: *state* (with its reason), *motion*, *prompt*, *seed*, *size*, *made
from*. It adds *at*, the record's time of its current state, and `· edited` after *prompt* when the record says so.

### D20

`listed` and `read_video` answer `missing`. `VideoDetail.state` and `ListedVideo.state` take the word; `artifacts.VideoOutcome`
does not, so the CLI, `show` and a render session read the record as before.

### D21

`discard(clip, prompt, seed, edit)` shares *Take back*'s identity check, refuses a queued video naming *Take back*, then
runs `isekai discard <clip>`, whose refusals beside a running session stand. After it, the Hub is read again, for its
badge, and the large view of the image the video was made from opens.

The view's *Delete* is `data-discard-video`, in a group after the render's *Delete* group. `⇧⌫` stays the one command
`delete`, its label read from the address. `removable(video)` in `ui/src/video.ts` is true of made, failed and missing.

### D22

`queue_again(clip, prompt, seed, edit)` makes the same identity check, then runs `isekai video --again <clip>`; the verb
refuses a video that is not failed or whose recipe changed. The view then reads the video and the render's detail again,
in place.

The view's button is `data-queue-again`, shown where `retryable(video)`: failed. The route answers `{"k": <k>}`.

| page builder in `ui/src/api.ts` | route | answer |
|---|---|---|
| `discardVideo` | `POST …/videos/{n}/discard` | `Deleted` |
| `queueVideoAgain` | `POST …/videos/{n}/again` | `VideoQueued` |

Each sends `prompt`, `seed` and `edit`, so its `wire.json` entry names `TAKE_BACK_KEYS`. To record them, `served()`
also writes a failed video of the current recipe beside [D17](#d17)'s made one.

### D23

The bakes by number, then the videos by number, a damaged row of either among them, since the delete takes its files.
None of either: no name, as today.

In `ui/src/confirm.ts` the constant `deletion` becomes `deletion(bakes, videos)`, and `videoDeletion(k, motion)` answers
*Delete this video?* over `video 2 · breathing`, or `video 2` with no motion.

### D24

| the video's | the screen opens with |
|---|---|
| motion, offered by the recipe | that motion chosen |
| motion, gone or none | the first motion chosen |
| prompt edited, or motion not offered | the prompt as the chosen motion's edit |
| prompt not edited, motion offered | the composed prompt |

The seed is the offer's fresh one. A queued video's view keeps *Make a video*, with no `from`.

| in | becomes |
|---|---|
| `ui/src/video.ts` | `opened(offer, from?)` fills the screen; `videoOffered` is true on any read video; `videoTo(place, from?)` |
| `RenderLarge.vue` | a finished video's button reads *Make another*, and it and `⇧V` pass `n` as `from` |
| `MakeVideo.vue` | reads `route.query.from`, reads that video, and sends *Back* and `Esc` to its view |
| `ui/src/video.test.ts` | binds `ui:make-video:make-another-is-filled-from-the-video` and its siblings |

### D25

| came from | address | Esc opens |
|---|---|---|
| a render's view | `…/compare/<flow>/v<n>/<seed>` or `…/compare/photo` | the render's view |
| a video's view | the same, `?n=<k>` | that video's view |
| either, a video picked | `…?withN=<k>` added | — |

The server takes `n` and `other_n`, refuses a side `playable` refuses, and refuses only the pair whose flow, version,
seed and video are all equal. `source[].images[].videos` lists each image's playable numbers, and each side carries
`video`, a number or null. A video made from an edit is its seed's video, so it has a tile beside its render.

An image's pick keeps its start: the newest older version of its seed, else the nearest *image* tile before it, video
tiles skipped, else the photograph. `RenderLarge.vue` hands the origin video to `sourceGrid` and to `ComparePick`'s
`from`.

`PickTile` gains `video?`, and `imageName` and `pickHead` add `· video <k>` where it is set, so a video never reads as
its image. `cells.test.ts` gains a `pickHead` case of a video tile.

Under `ui:compare:a-seed-pairs-with-its-newest-older-version` it also gains a start after an image that has a video, on
that image, and a start from a row's first image, on the photograph.

| in | becomes |
|---|---|
| `routes/images.py` | the `source` rows list `videos`; the compare routes take `n` and `other_n`; `_images_out` stays, the Hub's shape |
| `ui/src/cells.ts` | `sourceGrid(detail, video?)` puts a tile per video after its image; `rowOrder` stays images |
| `ComparePick.vue` | keys its tiles by video too |
| `ui/src/cells.test.ts` | fixtures hold `videos`; binds `ui:compare:the-pick-holds-each-made-video` |
| `ui/src/api.ts` | `comparison` sends `n` and `other_n` |
| `RenderLarge.vue` | offers `⇧C` on a made video's view too, starts the pick there, and pushes `n` and `withN` |

### D26

```
both canplay ─▶ play both ─▶ … ─▶ both ended ─▶ currentTime = 0 ─▶ play both
space ─▶ any playing? pause both : play each not ended (both from the start when both ended)
reduced motion ─▶ no start by itself
```

`space` leaves an ended video ended while the other has not, so the pair stays together. As in [D18](#d18), Compare's
`space` command is offered only where a side is a video and no button or link holds focus (`isControl`). A side whose
element holds an `error` is left out of the pair, since it never ends and would stop the other for good.

`video.test.ts` reads `./views/Compare.vue?raw` under `ui:compare:space-pauses-both`, and asserts `keys: plain('Space')`
and `!isControl(` in it.

The playing and the address compare goes back to are plain functions in `ui/src/video.ts`, tested with stand-in players.
`Compare.vue` reads `n` and `withN`, draws a video side as a `<video>`, and `usePair.ts` measures it by `videoWidth`.

## Tests

| layer | file | what is added |
|---|---|---|
| integration (`pytest`) | `tests/test_ui_api.py` | the clip whole, by range and refused; Compare's video sides |
| integration (`pytest`) | `tests/test_ui_videos.py` | the missing state; delete and queue again, served and refused |
| unit (`vitest`) | `ui/src/video.test.ts`, `ui/src/cells.test.ts`, `ui/src/confirm.test.ts`, `ui/src/api.test.ts` | the views' offers, the pick's tiles, the dialogs' names, *Make another*, the pair's playing |
| end to end | `tests/e2e/test_video.py`, new | one test: the player's source and attributes, the chip, `space`, reduced motion |

`tests/record.py`, the recorder, writes the made and failed videos its new calls read, and `tests/record/` is derived
from it.

One end-to-end test is added, run on Chromium alone. No test there reaches a video (`git grep -c video -- tests/e2e`
prints nothing), so none is extended (T2). `grep -c "^def test_" tests/e2e/test_video.py` counts it once built. The
build's sandbox runs no browser, so CI runs it ([D15](#d15)).

No test is removed or merged. Assertions that change in place:

| test | what changes |
|---|---|
| `ui:make-video:offered-on-an-image-with-a-file` in `ui/src/video.test.ts` | a made video is now offered; the source strings it reads |
| `ui:videos:j-and-k-walk-the-views` in `ui/src/video.test.ts` | a made video has a view |
| `ui:videos:a-videos-view-offers-no-writes` in `ui/src/bakes.test.ts` | Compare's and Delete's conditions |
| the first case of `ui/src/confirm.test.ts` | `deletion` is a function |
| the `sourceGrid` cases of `ui/src/cells.test.ts` | each image of a fixture holds `videos`; [D25](#d25)'s starts are added |

## Dependencies

None.

## Risks / Trade-offs

- **The design's frames were not read.** `.data/video/design/` lies outside what the cut could read, so the chip's words,
  the dialogs' name lines and the buttons' places come from the brief and `ui/design/spec.md`. The operator judges them by
  eye.
- **Playback is not tested.** No test decodes a frame ([D13](#d13)).
- **The browser test first runs in CI.** A slip in it shows after the push, not in the gate.

## Verdict

Ready to build.
