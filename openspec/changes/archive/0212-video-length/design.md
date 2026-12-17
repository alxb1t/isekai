# Video length — design

A video gains `seconds`, and a clip past 5 s is a chain of segments of one pinned graph, each kept before it is read. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`video-oneway` is released: both recipes, `loop-wan` and `oneway-wan`, are pinned at a pass of 81 sampled frames, doubled by RIFE to 160 at 32 frames a second. A record holds no length, the offer holds a fixed frame count, and `keep` writes one raw clip (D78).

Wan's 14B is trained on 5 s, so a longer clip cannot be one pass. The brief settled the chain; this design places it on the code at `HEAD`.

```
seconds ──▶ segments = ⌈seconds ÷ 5⌉
              │
   segment 1: the still ─▶ sample ─▶ keep raw-1
   segment 2: last frame of raw-1 ─▶ sample ─▶ keep raw-2
              │
   finish:    read each raw ─▶ join (drop each later first frame) ─▶ match to the still ─▶ .mp4
```

## Goals / Non-Goals

- Goals: a whole number of seconds from 2 to 10 on the verb, in the record, in the quote and on the screen; a chain that keeps every paid segment and resumes after a stop.
- Non-Goals: parallel downloads, the paydown, sound, frame-rate or size controls, upscaling, an image rebuild or new models. See `## Not in this change` in [proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | A request carries `seconds`, a whole number 2 to 10, default 5; a loop runs 2 to 5; a record without it reads as 5; `--again` keeps it and `--seconds` beside it is refused | The brief's Q3, Q4, Q9: old records stay readable, and the checks come before anything is written | A format bump of the record: D32 holds, the key is optional |
| [D2](#d2) | A graph's length is set by role: `loop` takes the pass's frames plus one, `kept` twice the pass's frames, `unseamed` the pass's frames; both recipes gain the roles, both digests move, and a queued video of either is refused as stale and queued again | The brief's Q3, Q15: one pinned graph at any length, the committed values stay those of 5 s | A second graph per length: it pins a digest each |
| [D3](#d3) | A video is ⌈seconds ÷ 5⌉ segments of an equal split; a pass samples 16 frames a second; a later segment keeps one frame more, which the join drops | The brief's Q3 says "of at most 5 s" and no more; an equal split makes every seam alike, and the total is exactly 32 frames a second | Segments of 5 s and a short last one: its seam sits at a different pace |
| [D4](#d4) | A chain's segments run in turn; each clip is kept as `<seed>.video-<k>.raw-<n>.mp4` before anything reads it; the last frame of the one before is read here, encoded in memory and uploaded as the next start; a stopped session resumes at the first segment not kept; every segment takes the video's seed | The brief's Q10: D78's keep-before-read holds per segment, and a stop wastes at most one | Downloading segments in parallel: it is the paydown's |
| [D5](#d5) | The finish reads every raw clip, joins them, matches the whole to the still and deletes the raws; a one-pass clip keeps `<seed>.video-<k>.raw.mp4` and joins nothing | The brief's Q10: one match for the whole clip, so no colour jump at a seam | A match per segment: each seam would show |
| [D6](#d6) | A chain's progress names its segment: the CLI says `segment 2/2`, a `segment` line carries it, the drawer's tile reads `running 2/2`; a one-pass clip shows none | The brief's Q11 | A line per segment as an image: the total of the session would count segments |
| [D7](#d7) | A video is quoted as its segments, each at the higher of `per_video_s` and the recorded median a segment; a recorded duration is divided by the segments of its video; a clip of 5 s or less counts one | The brief's Q12: the quote stays a bound | A quote by seconds: `per_video_s` is the price of one pass |
| [D8](#d8) | The offer carries `seconds`, `least`, `most` and `loop_most` and no frame count; the screen holds no bound of its own, shows − and + beside the seed on keys `-` and `=`, caps a loop motion at 5 and clamps on choosing one; the shape line reads frames as fps × seconds | The brief's Q13: the server owns the bounds | A copy of the bounds in the UI: a second place to move |
| [D9](#d9) | Card 0207·R6 is taken: the byte-writer guard names the function allowed to write a clip's bytes in `isekai/pipeline/video.py`, and fails a call anywhere else in that module | The brief's Q10: a chain adds a second writer; the card asked for the guard to name it | A guard per module as today: a second writer would pass |

### D1

`seconds` is `NotRequired` in `VideoRecord`; a reader takes `record.get("seconds", SECONDS)`. `request` refuses before it writes anything: a value outside `LEAST` to `MOST`, and past `LOOP_MOST` when the recipe is `loop-wan`. The verb refuses `--seconds` beside `--again`, as it refuses `--motion` there: the length is the record's.

### D2

Roles in each `video.json`: `loop` (the sampling node), `kept` (the frames the clip keeps after RIFE) and, for `loop-wan` alone, `unseamed` (the frames before the ring). `kept` joins the roles a manifest must name; `unseamed` stays optional. At 5 s the committed values stay: 81, 160, 80. One-way has no ring.

The build's entry for the phase in `CHANGELOG.md` carries both new digests, which `test_video_changelog_carries_each_digest` reads.

### D3

The pass of a video of `s` seconds is `16 × s ÷ segments` frames; an integer for each `s` from 2 to 10. Segment 1 and a one-pass clip have `loop` at the pass plus 1 and `kept` at twice the pass. A later segment has `kept` one more, so its first frame, the start image again, is the one the join drops.

### D4

`sample` takes the segment and the start image. Segment 1 uploads the source with its metadata stripped, as today. A later segment uploads a PNG of the last frame of the clip before, read through `Codec.read`; nothing is written to disk for it. `keep` writes the raw clip whole or not at all and adds the segment's seconds to `duration`.

A failed segment fails the video and leaves the raws it holds; `--again` queues it, and the session resumes at the first segment not kept.

### D5

`join` in `isekai/shared/finish.py` drops the first frame of each clip after the first and concatenates. The total is `32 × seconds` frames. `finish` in the pipeline then refuses fewer than `FEWEST`, matches and closes as today.

### D6

The session prints `segment n/of` on stderr and, under `--progress json`, a line `{"step": "segment", "n", "of", "run", "digest", "flow", "version", "seed", "video"}`. The line has no `state`: `session_job.take` moves the running segment of the video it names and sets no step. A later image line for the video clears it.

### D7

`priced` takes each video with its record and weighs it per runs root: its seconds ÷ 5, and one for a video of 5 s or less (`weight_of`). `recent_videos` returns each made video's duration divided by its weight, so the median is a 5 s segment's, and a 6 s chain's two 3 s passes are not taken for two whole ones.

### D8

`seconds` and the bounds travel in the offer. The queue body gains `seconds`, `VIDEO_KEYS` names it, and the CLI's child gets `--seconds=N`. `VideoDetail` gains `recipe` and `seconds`: Make another opens on the video's seconds, and on the first motion of its recipe when its own motion is no longer offered.

### D9

The guard of `tests/test_artifact_bytes.py` keys a table by module to the one function that may call `write_atomically`; for `isekai/pipeline/video.py` that is `keep`. The twin test builds a source with the call in another function and expects the check to name it.

## Tests

No test is deleted or merged. No end-to-end test is added: no end-to-end run, since no browser alone shows a seconds field the unit tests of the screen's state do not (T1).

| layer | file | added | changed |
|---|---|---|---|
| unit | `tests/test_video.py` | `test_a_request_records_its_seconds`, `test_a_record_with_no_seconds_reads_as_five`, `test_a_request_refuses_seconds_outside_two_to_ten`, `test_a_loop_past_five_seconds_is_refused`, `test_again_keeps_its_seconds`, `test_a_pass_of_five_seconds_keeps_the_pinned_values`, `test_a_pass_sets_its_length_by_role`, `test_a_later_segment_keeps_one_frame_more`, `test_a_segments_clip_holds_its_videos_number`, `test_a_discard_takes_a_chains_raw_clips` | the offer test that holds a frame count |
| unit | `tests/test_flow.py` | none | `VIDEO_PINNED` holds both new digests |
| golden | `tests/golden/video.json` | none | the record holds `seconds` |
| unit | `tests/record.py` | none | the video body sends `seconds` |
| unit | `tests/test_video_finish.py` | `test_join_drops_each_later_segments_first_frame`, `test_a_chain_is_joined_then_matched` | none |
| integration | `tests/test_video_session.py` | `test_chain_starts_a_later_segment_from_the_last_frame`, `test_chain_keeps_each_segment_before_it_reads_it`, `test_chain_resumes_at_the_first_segment_not_kept`, `test_chain_a_failed_segment_fails_the_video`, `test_chain_of_five_seconds_is_one_pass`, `test_chain_a_short_chain_is_made`, `test_chain_reports_its_segment`, `test_a_long_video_is_quoted_by_its_segments` | none |
| unit | `tests/test_artifact_bytes.py` | `test_the_check_catches_a_byte_write_outside_its_function` | the table of `BYTE_WRITERS` |
| unit | `tests/test_progress.py` | `test_a_segment_line_names_its_place` | none |
| integration | `tests/test_ui_videos.py` | `test_queue_sends_seconds_to_the_verb`, `test_take_back_refuses_a_chain_holding_a_segment`, `test_a_session_lists_a_chains_segments` | the offer test, the queue payloads |
| integration | `tests/test_ui_jobs.py` | `test_video_job_a_segment_line_names_the_running_segment` | the rents test |
| unit | `ui/src/video.test.ts` | the seconds step, the loop clamp, the shape line | the offer fixture |
| unit | `ui/src/components/VideoDrawer.test.ts` | a chain's tile reads `running n/m`, a one-pass tile `running` | none |

## Dependencies

None.

## Risks / Trade-offs

- A later segment starts from a frame of the clip before it, so the face may drift a little at each seam. The brief accepted it.
- A session that stops mid-segment loses that segment: the clip is kept only when it lands.
- `VideoDetail` holds no seconds, so Make another of a 10 s video opens at 5 s. Debt card 0211·S1 holds the same screen; neither is taken here.
- A chain's finish holds up to 320 frames in memory, twice a one-pass clip. `Codec.read` bounds a raw clip, not the joined clip.
- A recorded duration that `--again` clears starts a resumed chain's median from the segments it runs again; the quote stays a bound.

## Migration Plan

Both recipes' digests move, so a queued video of either is refused by a session as stale and is queued again after a discard. Records made earlier read as 5 s and stay valid. Nothing is rewritten.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Each phase leaves the gate green, and the frozen image files stay as they are.
