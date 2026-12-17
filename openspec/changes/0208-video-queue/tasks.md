# Video queue — tasks

The phases of [design](design.md): the backend's offer, the CLI's child, the screens, then the documents.

## Progress

- [x] 1 — the motions, the sentence about the still, and the offer ① reads: motions, prompt, size line, a new seed · moderate
- [x] 2 — the request through `isekai video` as the CLI's child, its refusals, and *Take back* through `isekai discard` · moderate
- [x] 3 — ① make a video: its routes, the motion list, the prompt's edit and its way back, the seed, *Queue*, the Leave dialog, its keys · hard
- [ ] 4 — ② the chain's video rows, `j k` on the chain, the queued video's view with *Take back* · moderate
- [ ] 5 — ⑥ the Hub's badge and the cell modal's count; `isekai show` lists videos; `0206·S3` proved and closed · moderate
- [ ] 6 — the documents: J10's queue part in `ui/design/spec.md`, the decisions, the operator's pages · moderate

## 1 — the motions, the sentence about the still, and the offer ① reads: motions, prompt, size line, a new seed

- [x] 1.1 Add `videos/loop-wan/motions.json` in the form of [D2](design.md#d2), its texts per [D11](design.md#d11).
  Verify: `test -f videos/loop-wan/motions.json` exits `0`.
- [x] 1.2 Add `load_motions` to `isekai/foundation/video.py`; `recipe_digest` skips `motions.json` ([D17](design.md#d17)).
  `test_video_motions_*` binds `video:motions:*`; `test_video_pinned_a_retuned_motion_keeps_the_digest` its recipe key.
  Verify: `uv run pytest tests/test_video.py tests/test_flow.py -k motion` exits `0`.
- [x] 1.3 Add the sentence and the composed prompt to `isekai/pipeline/video.py`, per
  [the sentence](design.md#the-sentence-about-the-still). Tests `test_video_sentence_*` bind the `video:prompt:*` keys.
  Verify: `uv run pytest tests/test_video.py -k video_sentence` exits `0`.
- [x] 1.4 Add `FRAMES` and `offer` to `isekai/pipeline/video.py` ([D19](design.md#d19), [D4](design.md#d4)). A test
  `test_video_offer_*` binds `video:offer:an-offer-carries-a-request` and holds `FRAMES` to the graph's `kept` length.
  Verify: `uv run pytest tests/test_video.py -k video_offer` exits `0`.
- [x] 1.5 In `tests/test_sheet_schema.py`, `test_no_second_ordering_is_defined_anywhere_else` leaves
  `isekai/pipeline/video.py` out of its `hair_silhouette` carriers, its comment saying the video sentence keeps its own
  order ([D27](design.md#d27)); `field_name_literals` and `ORDERING_CARVE_OUT` stay as they are.
  Verify: `uv run pytest tests/test_sheet_schema.py` exits `0`.

## 2 — the request through `isekai video` as the CLI's child, its refusals, and *Take back* through `isekai discard`

- [x] 2.1 Add `isekai/interface/ui/videos.py` with `queue` ([D20](design.md#d20)). Tests `test_queue_*` in the new
  `tests/test_ui_videos.py` run the real child and bind `ui:video:queue-runs-the-verb` and
  `ui:video:a-refusal-is-the-verbs`. Verify: `uv run pytest tests/test_ui_videos.py -k queue` exits `0`.
- [x] 2.2 Add `take_back` to `isekai/interface/ui/videos.py`, with the refusals of [D22](design.md#d22). Tests
  `test_take_back_*` bind the `ui:video:take-back-*` keys.
  Verify: `uv run pytest tests/test_ui_videos.py -k take_back` exits `0`.
- [x] 2.3 List the module in `isekai/README.md` and `isekai/interface/README.md`, then run
  `uv run python -m tools.derive_imported_by`.
  Verify: `git grep -q "ui/videos.py" -- isekai/interface/README.md` exits `0`.

## 3 — ① make a video: its routes, the motion list, the prompt's edit and its way back, the seed, *Queue*, the Leave dialog, its keys

- [x] 3.1 Add the offer and queue [routes](design.md#the-routes) in `ui/routes/videos.py`, `VIDEO_KEYS` in
  `routes/keys.py`, their mount in `ui/app.py`, their `isekai/interface/README.md` row. A `test_offer_*` binds
  `ui:video:the-offer-is-served`; rerun `tools.derive_imported_by`. Verify: `uv run pytest tests/test_ui_videos.py -k offer` exits `0`.
- [x] 3.2 Add `videos/offer` and the queue to `ui/shapes.py` and `CALLS` of `tests/record.py`, rerun `tests.record`
  (`tests/record/`) and `tools.derive_wire` (`ui/src/wire.ts`), and re-export in `ui/src/types.ts`.
  Verify: `git grep -q "videos/offer" -- tests/record` exits `0`.
- [x] 3.3 Add `videoOffer` and `queueVideo` to `ui/src/api.ts`, the body to `ui/src/test/wire.json` and its case to
  `ui/src/api.test.ts`. Verify: `git grep -q "queueVideo" -- ui/src/test/wire.json` exits `0`.
- [x] 3.4 Add `ui/src/video.ts` and `ui/src/video.test.ts`, per [the screen](design.md#the-make-a-video-screen). Its
  tests bind the `ui:make-video:*` keys.
  Verify: `uv run python -m tools.test_ui ui/src/video.test.ts` exits `0`.
- [x] 3.5 Add `ui/src/views/MakeVideo.vue`, its routes `make-video` and `make-video-bake` in `ui/src/routes.ts` and
  `HUB_SCREENS`, its styles in `ui/src/css/large.css`, and a `heading` prop, its `aria-label` too, on `LeaveDialog.vue`.
  *Queue* returns to the source's large view. Verify: `git grep -q "make-video-bake" -- ui/src/routes.ts` exits `0`.
- [x] 3.6 Offer *Make a video* on `ui/src/views/RenderLarge.vue`, its button and `shifted('KeyV')`, on a render and a
  baked bake.
  Verify: `git grep -q "KeyV" -- ui/src/views/RenderLarge.vue` exits `0`.

## 4 — ② the chain's video rows, `j k` on the chain, the queued video's view with *Take back*

- [ ] 4.1 Add `listed` to `isekai/interface/ui/videos.py`, and `videos` to the render's detail in `routes/images.py`
  and `shapes.py`. Tests `test_listed_*` bind `ui:videos:the-detail-lists-the-videos` and
  `ui:videos:a-damaged-record-marks-its-row`. Verify: `uv run pytest tests/test_ui_videos.py -k listed` exits `0`.
- [ ] 4.2 Add the read and *Take back* [routes](design.md#the-routes) to `routes/videos.py`, with their rows in
  `shapes.py` and `CALLS` of `tests/record.py`; rerun the record and wire derivers. A test `test_read_video_*` binds
  `ui:videos:a-queued-video-shows-its-record`. Verify: `uv run pytest tests/test_ui_videos.py -k read_video` exits `0`.
- [ ] 4.3 Give `chainRows` (`ui/src/bakes.ts`) the videos and draw them in `BakeChain.vue` ([D24](design.md#d24)); a test
  in `ui/src/bakes.test.ts` binds `ui:videos:the-chain-nests-each-video`.
  Verify: `git grep -q "ui:videos:the-chain-nests-each-video" -- ui/src/bakes.test.ts` exits `0`.
- [ ] 4.4 Add the walk over the chain to `ui/src/video.ts`, and `j` `k` to `RenderLarge.vue`. A test in
  `ui/src/video.test.ts` binds `ui:videos:j-and-k-walk-the-views`.
  Verify: `git grep -q "ui:videos:j-and-k-walk-the-views" -- ui/src/video.test.ts` exits `0`.
- [ ] 4.5 Add `videoDetail` and `takeBack` to `ui/src/api.ts`, and the route `video` to `routes.ts` and `HUB_SCREENS`.
  `RenderLarge.vue` draws the queued video's view ([D24](design.md#d24)), and shows the chain for a video alone.
  Verify: `git grep -q "takeBack" -- ui/src/views/RenderLarge.vue` exits `0`.
- [ ] 4.6 `offered` (`ui/src/bakes.ts`) requires the video number at every gate of `RenderLarge.vue`; *Make a video* there
  opens its source. `bakes.test.ts` binds `ui:videos:a-videos-view-offers-no-writes`; `video.test.ts` adds a queued video.
  Verify: `git grep -q "ui:videos:a-videos-view-offers-no-writes" -- ui/src/bakes.test.ts` exits `0`.
- [ ] 4.7 Make *Queue* in `MakeVideo.vue` open the queued video's view, the route `'video'`.
  Verify: `git grep -q "'video'" -- ui/src/views/MakeVideo.vue` exits `0`.

## 5 — ⑥ the Hub's badge and the cell modal's count; `isekai show` lists videos; `0206·S3` proved and closed

- [ ] 5.1 Add `videos` to `Rendered` in `ui/library.py`, carry it in `routes/common.py` and `shapes.py`, and rerun the
  record and wire derivers. A test `test_videos_*` in `tests/test_ui_library.py` binds
  `ui:videos:a-render-carries-its-count`. Verify: `uv run pytest tests/test_ui_library.py -k test_videos` exits `0`.
- [ ] 5.2 Add `videoCount` to `ui/src/video.ts`, its test binding `ui:videos:the-badge-reads-the-count`, and draw it in
  `Hub.vue` and `CellModal.vue`. `Hub.vue` stays within its 600 lines.
  Verify: `git grep -q "videoCount" -- ui/src/views/Hub.vue` exits `0`.
- [ ] 5.3 Move `_numbered` to `numbered_videos` in `isekai/foundation/layout.py`; print videos in
  `isekai/interface/run_view.py`. Its `test_show_lists_each_video` binds `video:files:show-lists-each-video`, and `test_show_reads_a_videos_files` gains a line.
  Verify: `uv run pytest tests/test_run_view.py -k lists_each_video` exits `0`.
- [ ] 5.4 Make `publish` look for the image again after the link ([D26](design.md#d26)). Add
  `test_video_request_of_an_image_deleted_as_the_record_lands` in `tests/test_video.py`, bound to its key.
  Verify: `uv run pytest tests/test_video.py -k the_record_lands` exits `0`.

## 6 — the documents: J10's queue part in `ui/design/spec.md`, the decisions, the operator's pages

- [ ] 6.1 Write `### J10 · A video`, its queue part, in `ui/design/spec.md`, with its routes in §4 and its keys in §7,
  at the backend's figures ([D4](design.md#d4)). Verify: `git grep -q "J10" -- ui/design/spec.md` exits `0`.
- [ ] 6.2 Edit [D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children) and [D78](../../../docs/decisions.md#d78--a-video-is-requested-free-and-lives-and-dies-with-its-render):
  the app runs `video` and `discard`, and `motions.json` is outside the digest.
  Verify: `git grep -q "motions.json" -- docs/decisions.md` exits `0`.
- [ ] 6.3 State the digest's scope in `docs/pins.md`, and the app's queue in `docs/data-flow.md` and `docs/modules.md`.
  Verify: `git grep -q "motions.json" -- docs/pins.md` exits `0`.
- [ ] 6.4 Give `README.md`'s video section the app's way, and its `videos/loop-wan/` line `motions.json`.
  Verify: `git grep -q "motions.json" -- README.md` exits `0`.
