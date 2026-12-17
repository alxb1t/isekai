# Video length — tasks

The phases run from the record's seconds to the documents: the graph's length, the chain, progress and the quote, the screen. Each follows [design](design.md).

## Progress

- [x] 1 — `seconds` in the record, `--seconds` and its refusals, `--again` keeps it, the offer carries it · moderate
- [ ] 2 — the graph's length by role in both recipes; both recipes re-pinned · hard
- [ ] 3 — the chain: segments in turn, each kept as `raw-<n>`, the last frame uploaded, resume, the join and its finish · hard
- [ ] 4 — progress by segment, the quote by segments · moderate
- [ ] 5 — ① the seconds field and its clamp, the shape line; the drawer's `running n/m` · moderate
- [ ] 6 — the documents: D78, J10 in `ui/design/spec.md`, the operator's pages · moderate

## 1 — `seconds` in the record, `--seconds` and its refusals, `--again` keeps it, the offer carries it

- [x] 1.1 **HALT CHECK** `VideoRecord` in `isekai/foundation/artifacts.py` holds no `seconds` key yet.
  Verify: `git grep -c -F 'seconds: NotRequired' -- isekai/foundation/artifacts.py` exits `1`.
- [x] 1.2 Add `seconds: NotRequired[int]` to `VideoRecord` in `isekai/foundation/artifacts.py`, no format bump ([D1](design.md#d1)).
  Verify: `git grep -n -F 'seconds: NotRequired[int]' -- isekai/foundation/artifacts.py` prints the field's line.
- [x] 1.3 In `isekai/pipeline/video.py` add the constants `SECONDS`, `LEAST`, `MOST`, `LOOP_MOST` and `SEGMENT`, and `seconds_of`, which reads a record's seconds, 5 when it holds none. `request` takes `seconds` as a keyword defaulting to `SECONDS`, records it, and refuses before it writes a value outside `LEAST` to `MOST` and one past `LOOP_MOST` for `loop-wan`. Add to `tests/test_video.py` `test_a_request_records_its_seconds`, `test_a_record_with_no_seconds_reads_as_five`, `test_a_request_refuses_seconds_outside_two_to_ten` and `test_a_loop_past_five_seconds_is_refused`, each marked with its spec key.
  Verify: `uv run pytest tests/test_video.py -k "test_a_request_records_its_seconds or test_a_record_with_no_seconds_reads_as_five or test_a_request_refuses_seconds_outside_two_to_ten or test_a_loop_past_five_seconds_is_refused"` exits `0`.
- [x] 1.4 Add `--seconds` (an integer) to `isekai/interface/verbs/videos.py`, passed to `request`, and add it to the arguments `--again` refuses beside it. `tests/test_video.py` gains `test_again_keeps_its_seconds`, which also asserts `--again` beside `--seconds` is refused.
  Verify: `uv run pytest tests/test_video.py -k test_again_keeps_its_seconds` exits `0`.
- [x] 1.5 `Offer` in `isekai/pipeline/video.py` and `VideoOffer` in `isekai/interface/ui/shapes.py` gain `seconds`, `least`, `most` and `loop_most`; the frame count stays until phase 5. Run `uv run python -m tools.derive_wire`, give both `VideoOffer` literals of `ui/src/video.test.ts` the new fields, and have `tests/test_video.py` assert them in the offer test.
  Verify: `git grep -n -F 'loop_most' -- isekai/pipeline/video.py` prints the field's line.
- [x] 1.6 `tests/golden/video.json` gains `"seconds": 5` and `tests/test_artifact_bytes.py` keeps reading it byte for byte; rerun `uv run python -m tests.record` for the verb's new argument.
  Verify: `git grep -n -F '"seconds": 5' -- tests/golden/video.json` prints the field's line.

## 2 — the graph's length by role in both recipes; both recipes re-pinned

- [ ] 2.1 `REQUIRED_NODES` in `isekai/foundation/video.py` gains `kept`; `unseamed` stays an optional role ([D2](design.md#d2)).
  Verify: `git grep -n -F 'kept' -- isekai/foundation/video.py` prints the tuple's line.
- [ ] 2.2 `videos/loop-wan/video.json` names the roles `kept` and `unseamed`, and `videos/oneway-wan/video.json` the role `kept`, each at the node its graph holds; `videos/loop-wan/graph.json` and `videos/oneway-wan/graph.json` keep their lengths of 81, 160 and 80.
  Verify: `git grep -n -F 'unseamed' -- videos/loop-wan/video.json` prints the role's line.
- [ ] 2.3 `_patched` in `isekai/pipeline/video.py` takes the segment, and sets `loop` to the pass plus 1, `kept` to twice the pass and, for `loop-wan`, `unseamed` to the pass, by [D3](design.md#d3); add `pass_frames` and `segments_of`. `tests/test_video.py` gains `test_a_pass_of_five_seconds_keeps_the_pinned_values`, `test_a_pass_sets_its_length_by_role` and `test_a_later_segment_keeps_one_frame_more`, each marked with its spec key.
  Verify: `uv run pytest tests/test_video.py -k "test_a_pass_of_five_seconds_keeps_the_pinned_values or test_a_pass_sets_its_length_by_role or test_a_later_segment_keeps_one_frame_more"` exits `0`.
- [ ] 2.4 Set `VIDEO_PINNED` in `tests/test_flow.py` to the digests both changed manifests give, and rerun `uv run python -m tests.record`, which writes each recipe's digest.
  Verify: `uv run pytest tests/test_flow.py -k test_video_pinned_every_tracked_recipe_matches_its_committed_digest` exits `0`.

## 3 — the chain: segments in turn, each kept as `raw-<n>`, the last frame uploaded, resume, the join and its finish

- [ ] 3.1 **HALT CHECK** `isekai/foundation/layout.py` names no segment clip yet.
  Verify: `git grep -c -F 'segment_file' -- isekai/foundation/layout.py` exits `1`.
- [ ] 3.2 `isekai/foundation/layout.py` gains `segment_file`, the path `<seed>.video-<k>.raw-<n>.mp4`, and `video_segments`, which lists a video's; `is_video_file`, `video_numbers`, `numbered_videos` and `delete_videos` read and delete segment names, and `isekai/foundation/run.py` re-exports the new names; `VIDEO_SUFFIXES` stays as it is, and a segment name has a pattern of its own. `tests/test_video.py` gains `test_a_segments_clip_holds_its_videos_number`.
  Verify: `uv run pytest tests/test_video.py -k test_a_segments_clip_holds_its_videos_number` exits `0`.
- [ ] 3.3 `isekai/foundation/discard.py` names every raw clip a video holds in its remedy and deletes a chain's with it; `tests/test_video.py` gains `test_a_discard_takes_a_chains_raw_clips`.
  Verify: `uv run pytest tests/test_video.py -k test_a_discard_takes_a_chains_raw_clips` exits `0`.
- [ ] 3.4 In `isekai/pipeline/video.py` add `Video.raws`, the clips a record's seconds call for, and `last_frame`, which reads a segment's clip through `Codec.read` and returns its last frame as PNG bytes held in memory. `sample` takes the segment and uploads that start, else the source; `keep` writes the segment's raw clip and adds its seconds to `duration` ([D4](design.md#d4)); the one-pass wording of `whole_record`, `finish` and the session's refusals stays as it is. `tests/test_video_session.py` gains `test_chain_starts_a_later_segment_from_the_last_frame`.
  Verify: `uv run pytest tests/test_video_session.py -k test_chain_starts_a_later_segment_from_the_last_frame` exits `0`.
- [ ] 3.5 `join` in `isekai/shared/finish.py` drops the first frame of each clip after the first and joins the rest; `finish` in `isekai/pipeline/video.py` reads every raw clip, joins them, matches the whole to the still, writes the video and deletes every raw ([D5](design.md#d5)). `tests/test_video_finish.py` gains `test_join_drops_each_later_segments_first_frame` and `test_a_chain_is_joined_then_matched`.
  Verify: `uv run pytest tests/test_video_finish.py -k "test_join_drops_each_later_segments_first_frame or test_a_chain_is_joined_then_matched"` exits `0`.
- [ ] 3.6 `_found` and `make_videos` in `isekai/interface/video_session.py`: a video is finished when every raw clip it calls for is on disk, and made while it is queued and short of one; `make_videos` runs each segment from the first not kept, keeps each before it reads it, hands the record `keep` returned to the next segment so `duration` sums, and fails the video on a failed segment. `tests/test_video_session.py` gains `test_chain_keeps_each_segment_before_it_reads_it`, `test_chain_resumes_at_the_first_segment_not_kept`, `test_chain_a_failed_segment_fails_the_video`, `test_chain_of_five_seconds_is_one_pass` and `test_chain_a_short_chain_is_made`.
  Verify: `uv run pytest tests/test_video_session.py -k "test_chain_keeps_each_segment_before_it_reads_it or test_chain_resumes_at_the_first_segment_not_kept or test_chain_a_failed_segment_fails_the_video or test_chain_of_five_seconds_is_one_pass or test_chain_a_short_chain_is_made"` exits `0`.
- [ ] 3.7 `take_back` in `isekai/interface/ui/videos.py` refuses a video holding any raw clip; `tests/test_ui_videos.py` gains `test_take_back_refuses_a_chain_holding_a_segment`.
  Verify: `uv run pytest tests/test_ui_videos.py -k test_take_back_refuses_a_chain_holding_a_segment` exits `0`.
- [ ] 3.8 Take card 0207·R6 per [D9](design.md#d9): `tests/test_artifact_bytes.py` names `keep` as the one function of `isekai/pipeline/video.py` that may call `write_atomically`, the other modules of `BYTE_WRITERS` stay as they are, `json_writers` counts a call elsewhere in that module, and the twin `test_the_check_catches_a_byte_write_outside_its_function`, marked `spec_exempt` as its siblings are, builds one.
  Verify: `uv run pytest tests/test_artifact_bytes.py -k "test_the_check_catches_a_byte_write_outside_its_function or test_only_the_contract_writes_a_run_file"` exits `0`.

## 4 — progress by segment, the quote by segments

- [ ] 4.1 `isekai/interface/progress.py`: `StepName` gains `segment`, and `Steps.segment` prints the line of [D6](design.md#d6), whose keys are `n`, `of` and the video's names, with no `state`. `tests/test_progress.py` gains `test_a_segment_line_names_its_place`.
  Verify: `uv run pytest tests/test_progress.py -k test_a_segment_line_names_its_place` exits `0`.
- [ ] 4.2 `make_videos` in `isekai/interface/video_session.py` says `segment n/of` on stderr and calls `Steps.segment` before each segment of a chain, and none for a one-pass clip. `tests/test_video_session.py` gains `test_chain_reports_its_segment`.
  Verify: `uv run pytest tests/test_video_session.py -k test_chain_reports_its_segment` exits `0`.
- [ ] 4.3 `SessionVideo` in `isekai/interface/ui/shapes_video.py` gains optional `segments` and `segment`; `_listed` in `isekai/interface/ui/routes/video_sessions.py` sets `segments` from the record's seconds; `take` in `isekai/interface/ui/session_job.py` sets the segment of the first waiting video the line names, sets no step, and `moved` clears it; `_raw` and `rents` ask for every raw clip. Run `uv run python -m tools.derive_wire`. `tests/test_ui_jobs.py` gains `test_video_job_a_segment_line_names_the_running_segment`; `tests/test_ui_videos.py` gains `test_a_session_lists_a_chains_segments`.
  Verify: `uv run pytest tests/test_ui_jobs.py -k test_video_job_a_segment_line_names_the_running_segment` exits `0`.
- [ ] 4.4 `priced` in `isekai/interface/video_session.py` takes each video with its record and counts its segments per runs root, and `recent_videos` in `isekai/interface/plan.py` divides a made video's duration by its segments ([D7](design.md#d7)); its callers `quoted` and `_rented` pass the records. `tests/test_video_session.py` gains `test_a_long_video_is_quoted_by_its_segments`.
  Verify: `uv run pytest tests/test_video_session.py -k test_a_long_video_is_quoted_by_its_segments` exits `0`.

## 5 — ① the seconds field and its clamp, the shape line; the drawer's `running n/m`

- [ ] 5.1 `VIDEO_KEYS` in `isekai/interface/ui/routes/keys.py` gains `seconds`, `_asked` in `isekai/interface/ui/routes/videos.py` unpacks it and refuses one that is no whole number, `queue` in `isekai/interface/ui/videos.py` passes `--seconds=N`, and `ui/src/types.ts` gives `VideoAsk` the field; `ui/src/test/wire.json` lists the key. `tests/test_ui_videos.py` gains `test_queue_sends_seconds_to_the_verb`, and its queue payloads and `tests/record.py`'s video body send `seconds`; rerun `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_ui_videos.py -k test_queue_sends_seconds_to_the_verb` exits `0`.
- [ ] 5.2 `ui/src/video.ts` holds the screen's seconds from the offer's default, steps it within `least` and `most`, caps it at `loop_most` for a loop motion, clamps it when one is chosen, and sends it in `asked`; `ui/src/views/MakeVideo.vue` shows − and + beside the seed on keys `-` and `=`, and reads the shape line as fps × seconds ([D8](design.md#d8)). `ui/src/video.test.ts` tests the step, the clamp and the line.
  Verify: `npm --prefix ui run test -- src/video.test.ts` exits `0`.
- [ ] 5.3 Remove the constant `FRAMES = 160` and the offer's frame count from `isekai/pipeline/video.py` and `isekai/interface/ui/shapes.py`; run `uv run python -m tools.derive_wire`, and drop the count from the fixture of `ui/src/video.test.ts`, the offer assertion of `tests/test_ui_videos.py` and the offer test of `tests/test_video.py`, which holds the clip to `FRAMES`: it then holds each graph's `kept` to 2 × 16 × `SECONDS`.
  Verify: `git grep -n -w 'FRAMES' -- isekai tests` prints nothing.
- [ ] 5.4 `sessionGrids` in `ui/src/videoSession.ts` carries a running video's segment, and `ui/src/components/VideoDrawer.vue` reads its tile `running n/m` for a chain and `running` for a one-pass clip; `ui/src/components/VideoDrawer.test.ts` tests both.
  Verify: `npm --prefix ui run test -- src/components/VideoDrawer.test.ts` exits `0`.

## 6 — the documents: D78, J10 in `ui/design/spec.md`, the operator's pages

- [ ] 6.1 Amend D78 in `docs/decisions.md`: a chain keeps each segment as `<seed>.video-<k>.raw-<n>.mp4` before anything reads it, a video has a length in seconds, and the "Made by" line names 0212.
  Verify: `git grep -n -F '.raw-<n>.mp4' -- docs/decisions.md` prints the amended line.
- [ ] 6.2 J10 in `ui/design/spec.md`: the make-a-video diagram shows the seconds field, the clip's line reads fps and seconds, and the session's tile reads `running 2/2`.
  Verify: `git grep -n -F 'running 2/2' -- ui/design/spec.md` prints the tile's line.
- [ ] 6.3 `README.md`, `docs/data-flow.md` and `docs/pins.md` say a video runs 2 to 10 s as chained segments, show the segment files `raw-<n>` and the join in the finish diagram, and name both re-pinned recipes.
  Verify: `git grep -n -F 'raw-<n>' -- docs/data-flow.md` prints the file list's line.
- [ ] 6.4 The rows for `video.py` in `isekai/pipeline/README.md`, `finish.py` in `isekai/shared/README.md`, the layout in `isekai/foundation/README.md`, `plan.py` and the progress module in `isekai/interface/README.md`, and the video job in `isekai/interface/ui/README.md` name the segment clips, `last_frame`, `join`, `segment` and the quote by segments.
  Verify: `git grep -n -w 'join' -- isekai/shared/README.md` prints the row.
- [ ] 6.5 The frozen image files hold: `Dockerfile`, `config/image.json`, `config/models.json`, `isekai/boundary/pod_start.py` and `isekai/boundary/provision.py` match `main`.
  Verify: `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits `0`.
