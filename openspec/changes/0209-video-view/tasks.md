# Video view — tasks

The phases of [design](design.md): the clip, the view, the writes, *Make another*, Compare, the documents.

## Progress

- [x] 1 — a made video's clip served, MP4 with byte ranges · moderate
- [x] 2 — ⑤ a video's view: playback, the chip, `space`, reduced motion, the record · moderate
- [x] 3 — *Delete this video?*, *Delete this render?* naming bakes and videos, the failed view and *Queue again*, the missing state · moderate
- [x] 4 — *Make another*: ① prefilled from a video · moderate
- [x] 5 — Compare with a video on either side, started and looped together · moderate
- [ ] 6 — the documents: J10's view part in `ui/design/spec.md`, the decisions, the operator's pages · moderate

## 1 — a made video's clip served, MP4 with byte ranges

- [x] 1.1 Add `playable` of [D17](design.md#d17) to `isekai/interface/ui/videos.py`.
  Verify: `git grep -c "def playable" -- isekai/interface/ui/videos.py` prints a line.
- [x] 1.2 Add [D17](design.md#d17)'s route to `routes/videos.py` and `app.py`'s list, with `test_video_clip_*` in
  `tests/test_ui_api.py` bound to the keys of *A made video's clip is served*.
  Verify: `uv run pytest tests/test_ui_api.py -k video_clip` exits `0`.
- [x] 1.3 Record it in `tests/record.py` as [D17](design.md#d17) says; `uv run python -m tests.record` rewrites `tests/record/`.
  Verify: `uv run pytest tests/test_record.py tests/test_ui_shapes.py` exits `0`.

## 2 — ⑤ a video's view: playback, the chip, `space`, reduced motion, the record

- [x] 2.1 Open every video row but a damaged one in `video.ts` and `BakeChain.vue`, and change
  `ui:videos:j-and-k-walk-the-views` of `video.test.ts` as [D19](design.md#d19) says.
  Verify: `git grep -c "state !== 'damaged'" -- ui/src/components/BakeChain.vue` prints a line.
- [x] 2.2 Add `ui/src/components/VideoPlayer.vue` ([D18](design.md#d18)), `clipAt(place, n)` in `ui/src/api.ts` and the
  player's styles in `ui/src/css/large.css`.
  Verify: `git grep -c "prefers-reduced-motion: reduce" -- ui/src/components` prints a line.
- [x] 2.3 In `RenderLarge.vue`, draw the player on a made video's view, declare `play` ([D18](design.md#d18)), add the
  rows of [D19](design.md#d19), and say so in its header comment.
  Verify: `git grep -c "id: 'play'" -- ui/src/views/RenderLarge.vue` prints a line.
- [x] 2.4 Add `tests/e2e/test_video.py`, the test of [D18](design.md#d18), bound to the keys of *A made video's view plays it*.
  Verify: `uv run pytest --collect-only -q tests/e2e/test_video.py` exits `0`.

## 3 — *Delete this video?*, *Delete this render?* naming bakes and videos, the failed view and *Queue again*, the missing state

- [x] 3.1 Answer `missing` ([D20](design.md#d20)) in `ui/videos.py`, `routes/videos.py` and `shapes.py`, then run
  `uv run python -m tools.derive_wire`; test as `test_video_missing_*` in `tests/test_ui_videos.py`, bound to `a-gone-clip-reads-missing`.
  Verify: `uv run pytest tests/test_ui_videos.py -k video_missing` exits `0`.
- [x] 3.2 Add `discard` ([D21](design.md#d21)) to `ui/videos.py`, its route to `routes/videos.py` and `app.py`'s list, with
  `test_video_discard_*` bound to the server keys of *…deleted from its view*.
  Verify: `uv run pytest tests/test_ui_videos.py -k video_discard` exits `0`.
- [x] 3.3 Add `queue_again` ([D22](design.md#d22)) and its route the same way, with `test_video_again_*` bound to the server
  keys of *…queues it again*.
  Verify: `uv run pytest tests/test_ui_videos.py -k video_again` exits `0`.
- [x] 3.4 Record both routes in `tests/record.py` ([D22](design.md#d22)) with their `ANSWERS` rows in `shapes.py`; run
  `uv run python -m tests.record` and `uv run python -m tools.derive_wire`.
  Verify: `uv run pytest tests/test_record.py tests/test_ui_shapes.py` exits `0`.
- [x] 3.5 Add [D22](design.md#d22)'s builders to `ui/src/api.ts`, their entries to `ui/src/test/wire.json` and their cases
  to `ui/src/api.test.ts`.
  Verify: `git grep -c "queueVideoAgain" -- ui/src/test/wire.json` prints a line.
- [x] 3.6 Name the dialogs' subjects ([D23](design.md#d23)) in `confirm.ts`, pass them from `RenderLarge.vue`, and test
  and bind them in `confirm.test.ts`.
  Verify: `git grep -c "videoDeletion" -- ui/src/confirm.test.ts` prints a line, and `npm --prefix ui test` exits `0`.
- [x] 3.7 Add `removable` ([D21](design.md#d21)) and `retryable` ([D22](design.md#d22)) to `video.ts`, tested in
  `video.test.ts` under `offered-on-a-finished-video` and `queue-again-is-offered`.
  Verify: `git grep -c "retryable" -- ui/src/video.test.ts` prints a line, and `npm --prefix ui test` exits `0`.
- [x] 3.8 In `RenderLarge.vue`, offer *Delete* and `⇧⌫` ([D21](design.md#d21)) and *Queue again* ([D22](design.md#d22));
  update `bakes.test.ts`'s count of `offered` conditions.
  Verify: `git grep -c "data-queue-again" -- ui/src/views/RenderLarge.vue` prints a line.

## 4 — *Make another*: ① prefilled from a video

- [x] 4.1 Change `video.ts` as [D24](design.md#d24) says; in `video.test.ts` bind the screen's keys, and turn the made
  video's `false` in `offered-on-an-image-with-a-file` to `true`.
  Verify: `git grep -c "make-another-is-filled-from" -- ui/src/video.test.ts` prints a line, and `npm --prefix ui test` exits `0`.
- [x] 4.2 Change `RenderLarge.vue` as [D24](design.md#d24) says, and the source strings `video.test.ts` reads from it.
  Verify: `git grep -c "Make another" -- ui/src/views/RenderLarge.vue` prints a line.
- [x] 4.3 Change `MakeVideo.vue` as [D24](design.md#d24) says; bind `make-another-goes-back-to-the-video` in `video.test.ts`.
  Verify: `git grep -c "query.from" -- ui/src/views/MakeVideo.vue` prints a line.

## 5 — Compare with a video on either side, started and looped together

- [x] 5.1 Change `routes/images.py` and `shapes.py` as [D25](design.md#d25) says, with `test_video_compare_*` in
  `tests/test_ui_api.py` bound to `a-video-is-served-as-a-side`.
  Verify: `uv run pytest tests/test_ui_api.py -k video_compare` exits `0`.
- [x] 5.2 Run `uv run python -m tools.derive_wire`, `uv run python -m tests.record` and
  `uv run python -m tools.derive_imported_by`.
  Verify: `uv run pytest tests/test_record.py tests/test_ui_shapes.py` exits `0`.
- [x] 5.3 Change `cells.ts`, `ComparePick.vue` and `cells.test.ts` as [D25](design.md#d25) says, binding the pick's keys of
  *Compare sets a video…*.
  Verify: `git grep -c "holds-each-made-video" -- ui/src/cells.test.ts` prints a line, and `npm --prefix ui test` exits `0`.
- [x] 5.4 Change `api.ts` and `RenderLarge.vue` as [D25](design.md#d25) says, and `bakes.test.ts`'s Compare assertions.
  Verify: `git grep -c "withN" -- ui/src/views/RenderLarge.vue` prints a line.
- [x] 5.5 Add [D26](design.md#d26)'s plain functions to `video.ts`, tested in `video.test.ts` under `two-videos-start`,
  `space-pauses-both` and `back-opens-the-view`.
  Verify: `git grep -c "space-pauses-both" -- ui/src/video.test.ts` prints a line, and `npm --prefix ui test` exits `0`.
- [x] 5.6 Play the pair in `Compare.vue`, `composables/usePair.ts` and `css/compare.css`, and assert `Compare.vue`'s source in
  `video.test.ts`, both as [D26](design.md#d26) says.
  Verify: `git grep -c "Compare.vue?raw" -- ui/src/video.test.ts` prints a line, and `npm --prefix ui test` exits `0`.

## 6 — the documents: J10's view part in `ui/design/spec.md`, the decisions, the operator's pages

- [ ] 6.1 In `ui/design/spec.md`'s J10, drop that the app plays no clip, and add the frames J10·7 on with their rules: the
  player, the failed and missing views, the delete, *Make another*, Compare.
  Verify: `git grep -c "J10·7" -- ui/design/spec.md` prints a line.
- [ ] 6.2 In `ui/design/spec.md`, bring §4's routes (`n=`, `withN=`, `from=`), §6's states, §7's keys and §10's versions
  up to J10.
  Verify: `git grep -c "withN=" -- ui/design/spec.md` prints a line.
- [ ] 6.3 In `docs/decisions.md`'s UI-runs-stages and video-lifetime decisions, add `video --again`, the `discard` of a
  finished video and, to the second, the served clip; add `0209` to each *Made by*.
  Verify: `git grep -c "video --again" -- docs/decisions.md` prints a line.
- [ ] 6.4 Say what the app now does with a video in `README.md` and `docs/data-flow.md`, naming *Queue again*, and in
  `docs/modules.md`, naming `playable`.
  Verify: `git grep -c "playable" -- docs/modules.md` prints a line.
- [ ] 6.5 Name the clip, `discard` and `again` routes in `isekai/interface/ui/README.md` and in the `ui/videos.py` row of
  `isekai/interface/README.md`.
  Verify: `git grep -c "clip" -- isekai/interface/ui/README.md` prints a line.
