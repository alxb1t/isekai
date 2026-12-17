# video motion · a minor · hard · 2026-12-17

**A one-way video recipe for larger motions, with its own motion buttons, and a setting for how many seconds a clip runs.**

At 62e7322c, 2026-12-17.

## Facts

- Every request is made under one recipe, `loop-wan`; the module names it once, and its clip is 160 frames at 32 frames a second, whose fade needs at least `FADE + 1` frames (`isekai/pipeline/video.py:71-81` at `62e7322c`)
- The recipe's graph pins the still as both the first and the last frame through `WanFirstLastFrameToVideo`, at 81 frames (`videos/loop-wan/graph.json:14` at `62e7322c`)
- After sampling, the graph keeps 80 frames, appends the first, doubles them by RIFE and keeps 160 at 32 frames a second (`videos/loop-wan/graph.json:18-24` at `62e7322c`)
- The models are Wan 2.2's image-to-video high and low noise 14B, each with the four-step LightX2V LoRA (`videos/loop-wan/graph.json:2-7` at `62e7322c`)
- A graph is patched by role, from the manifest's `nodes`: the still, the half-size scale, the `loop` node's size, the prompt, both samplers' seed and the save's name; length is not patched (`isekai/pipeline/video.py:198-213`, `videos/loop-wan/video.json:5-6` at `62e7322c`)
- The record holds the recipe and its digest, the source, size, prompt, motion, edited mark, seed and outcome, but no length (`isekai/foundation/artifacts.py:391-416` at `62e7322c`)
- A request writes `recipe: RECIPE` and its digest; `--again` refuses a video whose recipe's digest changed (`isekai/pipeline/video.py:359-365`, `isekai/pipeline/video.py:397-399` at `62e7322c`)
- The finish matches each frame to the still's colours by a curve fitted on the pixels that did not move, then fades the last 12 frames into the first (`isekai/shared/finish.py:1-27`, `isekai/pipeline/video.py:259-288` at `62e7322c`)
- The offer composes every motion of `loop-wan`'s `motions.json`, and states 32 frames a second and 160 frames (`isekai/pipeline/video.py:422-451` at `62e7322c`)
- `motions.json` holds a prefix, "Anime illustration, Live2D style, very limited motion.", and five motions, each written to come back to the first pose (`videos/loop-wan/motions.json:1-10` at `62e7322c`)
- The Make a video screen lists the offer's motions as buttons and shows the size, frames a second, frames and seconds, with no length control (`ui/src/views/MakeVideo.vue:158-196` at `62e7322c`)
- A recipe is one flat directory pinned by its digest, which the changelog carries; `motions.json` is left out of the digest (`openspec/specs/video/spec.md:10-50` at `62e7322c`)
- An offer's scenario holds 160 frames as the length the recipe's graph keeps (`openspec/specs/video/spec.md:630-635` at `62e7322c`)
- D78 makes a video's shape a pinned flat directory under `videos/`, and its session a session of its own (`docs/decisions.md:122-135` at `62e7322c`)
- The video estimate takes each video at `per_video_s`, 360 s, or its recorded median, whichever is higher (`config/render.json:1-10`, `isekai/interface/plan.py:162-180` at `62e7322c`)
- The video project's cards are the 32 GB RTX PRO 4500 and three 48 GB cards, its `vram_gb` 32, because a clip peaks at 25 to 27.4 GB (`video/gpunit.toml:6-14` at `62e7322c`)
- The image's ComfyUI is pinned to a commit that holds `WanFirstLastFrameToVideo` and `FrameInterpolate`; `WanImageToVideo`, the first-frame-only node, is older in the same file (`./Dockerfile:25-33` at `62e7322c`)
- The pod image is not rebuilt for a new graph: a recipe is uploaded per video, and the same model files are used (`isekai/pipeline/video.py:216-237`, `config/image.json:1-15` at `62e7322c`)

From the prototype (the operator's notes): an 81-frame clip took 210–220 s after the first, 248 s with the models' load, on
the RTX PRO 4500 at $0.72/h; peak memory 25.0–27.4 GB. Wan 2.2's 14B models are trained on 81 frames at 16 a second, 5 s;
past that a single pass tends to repeat its motion or drift.

Checks: **debt** 11 cards, past the paydown line, and the operator set the order on 2026-12-17: this version, a paydown,
then parallel downloads; 0207·R6 is triggered by the chain's byte writes. **Bump** minor. **Decisions touched** D78.
**Packages** none. **Image** no rebuild: same models, same ComfyUI.

## Decisions
| # | decision | the reason that settled it |
|---|---|---|
| Q1 | The motion picks the recipe: the screen shows two groups of buttons, *loop* (today's five) and *one-way*; no recipe switch | The operator's, 2026-12-17: one choice, nothing to get wrong |
| Q2 | Six one-way motions, each ending in its new pose: walks away, turns around, raises both hands, hands on the head, waves, walks toward the camera; the one-way prefix is "Anime illustration, smooth natural motion." | The operator's, 2026-12-17: the motions asked for, and "very limited motion" would hold them back |
| Q3 | A clip runs a whole number of seconds, 2 to 10, default 5; up to 5 s in one pass of 16 × s + 1 frames, past 5 s as chained segments of at most 5 s, each started from the last frame of the one before, the same pinned graph run again, then joined | The operator's, 2026-12-17: Wan's 14B is trained on 5 s; a chain keeps memory and the 32 GB card; the face may drift a little at each join |
| Q4 | A loop runs 2 to 5 s, in one pass | The operator's, 2026-12-17: a subtle loop gains nothing from more, and a chained loop must pin its last segment to the still |
| Q5 | Two minors: `video-oneway` (the recipe, its motions, the grouped buttons), then `video-length` after it (the seconds, the chain, the record's length, the quote) | The operator's, 2026-12-17: each diff reviewable; one-way motions can be tried before the chain lands |
| Q6 | The one-way recipe is `videos/oneway-wan/` | The operator's, 2026-12-17: named for what it is, beside `loop-wan` |
| Q7 | `oneway-wan`'s graph pins the first frame alone through `WanImageToVideo` at 81 frames, keeps all 81 with no ring, and doubles them by RIFE to 160 at 32 frames a second; its finish matches the still's colours and fades nothing; the record's recipe decides whether the loop is closed | The operator's, 2026-12-17: nothing to close; the colour curve falls back to a plain shift when few pixels stay still |
| Q8 | The one-way motions read: walks away "{She} {turns\|turn} and {walks\|walk} away from the camera with natural steps. The camera does not move."; turns around "{She} slowly {turns\|turn} around in place until {her} back faces the camera. The camera does not move."; raises both hands "{She} {raises\|raise} both hands above {her} head and {holds\|hold} them there. The camera does not move."; hands on the head "{She} {lifts\|lift} both hands and {rests\|rest} them on top of {her} head. The camera does not move."; waves "{She} {raises\|raise} one hand and {waves\|wave} at the camera, smiling. The camera does not move."; walks toward the camera "{She} {walks\|walk} toward the camera with natural steps. The camera does not move." | The operator's, 2026-12-17 |
| Q9 | The record gains `seconds`, a whole number, a record without it read as 5; `isekai video --seconds N` refuses outside 2 to 10, and more than 5 for a loop; `--again` keeps the record's length; D78 amended | The operator's, 2026-12-17: old records stay readable |
| Q10 | A chain's segments run in turn; each segment's clip is kept as `<seed>.video-<k>.raw-<n>.mp4` before anything reads it; its last frame is read on this machine and uploaded as the next segment's start; a session that stops mid-chain resumes from the last segment kept; the finish drops each later segment's first frame and matches the whole clip to the still; every segment takes the video's seed; card 0207·R6 is taken | The operator's, 2026-12-17: D78's keep-before-read holds per segment, and a stop wastes at most one segment |
| Q11 | The CLI's progress names a chain's segment, `segment 2/2`, and the drawer's tile reads `running 2/2`; a one-pass clip shows none | The operator's, 2026-12-17 |
| Q12 | A video is quoted as ⌈seconds ÷ 5⌉ segments, each at the higher of `per_video_s` and the recorded median a segment; a clip under 5 s counts one segment | The operator's, 2026-12-17: the quote stays a bound |
| Q13 | ① gets a seconds field with − and + beside the seed, keys `-` and `=`; a loop motion caps it at 5 and choosing one clamps it; the shape line reads e.g. `… · 32 fps · 320 frames · 10 s` | The operator's, 2026-12-17 |
| Q14 | A request with no motion takes `loop-wan`; `isekai video` gains `--recipe oneway-wan` for a one-way prompt of one's own; the screen always sends a motion | The operator's, 2026-12-17: today's calls keep their meaning |
| Q15 | `video-length` adds roles to `loop-wan`'s manifest, so its digest moves and the changelog carries the new one; a loop video queued before it is refused by a session, as the spec says, and is queued again | The operator's, 2026-12-17: the operator makes or takes back queued loop videos before it releases |
| Q16 | The phases below | The operator's, 2026-12-17 |
| Q17 | The models below: hard phases built on Opus 5.5 high, moderate on Sonnet 5.5 high, adversarial on Opus 5.5 high, the rest Sonnet; Acceptance: `make gate` and `openspec validate <id> --strict` at every phase, the frozen image files unchanged, and the commands below | The operator's, 2026-12-17: 0210's setup, which shipped |
| C1 | decided by the cutter: `request` takes `recipe`, defaulting to None | a caller that names no recipe, `tests/test_artifact_bytes.py` among them, keeps its call |
| C2 | decided by the cutter: the offer's test holds `RECIPES` to the tracked recipe directories | a recipe added under `videos/` and not declared would never be offered |
| C3 | decided by the cutter: a request is refused only for a motion that another recipe than the named one holds | a motion no recipe holds is a label, and today's calls keep their meaning |
| C4 | decided by the cutter: the task for J10 names the one-way `motions.json` path | its check searches for that path |
| C5 | decided by the cutter: the help of `--motion` says the motion picks the recipe | the old help calls it a label alone |
| C6 | decided by the cutter: the tasks name the looping line of `README.md` and the loop drawing of `docs/data-flow.md` | a one-way clip makes both false |
| C7 | decided by the cutter: the offer's test holds `FRAMES` to each recipe's graph | the offer's scenario says each recipe keeps that length |
| C8 | decided by the cutter: the check of the image's files is a `**HALT CHECK**` | it holds before the phase's edits, and a failure means the plan is wrong |
| C9 | decided by the cutter: that check keeps comparing with `main`, not with the branch's base | it is the acceptance command as settled, and it differs only if `main` changes an image file while this version is built |

## Dependencies

None.

## Phases

**video-oneway**

1  the recipe `oneway-wan`: graph, manifest, motions, its digest pinned and in the changelog · moderate
2  two recipes: each motion names its recipe, `--recipe`, the offer groups both, the request records the chosen one · hard
3  the finish by recipe, no fade for one-way; the session patches either graph by role · moderate
4  ① two groups of motion buttons, `j k` across them · moderate
5  the documents: D78, J10 in `ui/design/spec.md`, the operator's pages · moderate

**video-length**

1  `seconds` in the record, `--seconds` and its refusals, `--again` keeps it, the offer carries it · moderate
2  the graph's length by role in both recipes; `loop-wan` re-pinned · hard
3  the chain: segments in turn, each kept as `raw-<n>`, the last frame uploaded, resume, the join and its finish · hard
4  progress by segment, the quote by segments · moderate
5  ① the seconds field and its clamp, the shape line; the drawer's `running n/m` · moderate
6  the documents: D78, J10 in `ui/design/spec.md`, the operator's pages · moderate

## Not in this
- Parallel downloads; the paydown.
- Sound, frame-rate or size controls; upscaling.
- An image rebuild or new models.

## For the cut

1. **video-oneway** · minor · after: none · beside: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 1 `test -f videos/oneway-wan/graph.json` exits 0; phase 3 `uv run pytest tests/test_video.py -k finish` passes; phase 5 `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits 0.
2. **video-length** · minor · after: video-oneway · beside: none · debt: [0207·R6] · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-opus-5-5 high · fix claude-sonnet-5-5 medium
   - **Acceptance:** `make gate` exits 0 and `openspec validate <id> --strict` passes at every phase; phase 3 `uv run pytest tests/test_video_session.py -k chain` passes; phase 6 `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits 0.
