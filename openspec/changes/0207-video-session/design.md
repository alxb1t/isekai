# Video session — design

`isekai render --videos` rents a pod of its own, makes each queued video, and finishes it on the Mac. Verdict: build it;
the build rents nothing.

## Context

`0206-video-request` leaves queued records, the recipe `videos/loop-wan/` and `config/video_models.json`; its names are
in its [delta](../0206-video-request/specs/video/spec.md). The image session is `isekai/interface/render.py` over
`isekai/boundary/gpu.py`, and the prototype's graph, finish, pod and fetch are in [brief](brief.md), under
**The recipe, whole**.

## Goals / Non-Goals

- **Goals:** every queued video made or left in a state that says why, no paid clip lost, no delete under a running
  session, from the terminal.
- **Non-Goals:** the app's video screens, a video's row in the app's billing, an image rebuild.

## Decisions

This change is the session half of [D9](#d9). Rows [D16](#d16) to [D23](#d23) are the cut's, inside the brief's.

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `isekai render --videos <runs>…` renders the queued videos alone, on a pod and volume of their own; the operator opens and closes the volume, as for images | a pod stays made only by `isekai render` (D28), and the session's log, watchdog and teardown are reused | — |
| [D2](#d2) | Wan's manifest goes over SSH after the boot and the image's own fetcher lands it; no image rebuild | the prototype did exactly this; a rebuild and its proof cost more than the 2 minutes of image models | — |
| [D3](#d3) | Wan and the smoothing run in one graph on the pod; the colour match and the loop's blend run last, on the Mac | the order is free by measure, and one trip to the pod is enough | — |
| [D4](#d4) | the Mac's `ffmpeg` reads and writes h264, a system dependency as Ollama and node are: missing, or without `libx264`, the session refuses before it rents, naming `brew install ffmpeg` | the operator has it installed; [D23](../../../docs/decisions.md#d23--system-dependencies-refuse-rather-than-being-assumed) is the precedent; no package is added | — |
| [D5](#d5) | the request takes the whole prompt, with the motion's name kept as a label; the list of motions and the sentence about the still belong to the UI's version | the operator: the motions come from the UI; the design writes the prompt there | — |
| [D6](#d6) | `<seed>.video-<k>.mp4` and its record beside the render, `k` per seed, several a render, made from the render or a baked edit, deleted with its source | an edit's rule (D51, D50); no delete leaves a likeness behind | — |
| [D7](#d7) | one image session and one video session may run at once, the video's on its own local port; D36's *one session at a time* becomes one of each kind | the operator's; the design draws both | — |
| [D8](#d8) | cards of 32 GB and up, at most $1.10 an hour | clips peaked at 25.0 to 27.4 GB, and no 24 GB card was tried | — |
| [D9](#d9) | two minors: the request, then the session | one diff would be too large to review; the edit was 6 207 lines | — |
| [D10](#d10) | a video that fails on the pod stays failed, with its reason in its record, until `isekai video --again <video>` queues it; no session takes it by itself | the paid stage is never retried on its own (D21); the design draws it so | — |
| [D11](#d11) | the pod's clip is written as `<seed>.video-<k>.raw.mp4` before anything touches it, and deleted once the finished video is written; a session that finds one finishes it without renting | a fault on the Mac must not cost a paid clip | — |
| [D12](#d12) | `video/gpunit.toml`: ceiling 2 h, volume 70 GB for 4 h. The estimate is boot 480 s, models 360 s, each video its recorded median and never below 360 s, teardown 120 s; the limit is 1.5 times it. The models always count | 2 videos: 28 min, limit 42 min, about $0.52, at most $0.77. The ceiling: about 10 videos, at most $2.21. A bound that never runs short is worth a quote a little high | — |
| [D13](#d13) | a video, or an image with videos, cannot be deleted, and no approval cancelled, while a video session holds its run's root | as beside a live render (D74) | — |
| [D14](#d14) | the card `0190·S1` stays open | low priority, and its fix is a design of its own | — |
| [D15](#d15) | five phases each, none metered | the operator's first session, after the release, is the first proof of Wan and the smoothing in one graph | — |
| [D16](#d16) | the session is `isekai/interface/video_session.py`; `render.py`'s front and its pod block become `in_runs` and `in_pod`, which both sessions call | one teardown, one set of gpunit refusals, one log | a copy of the pod block; a video branch inside `_session` |
| [D17](#d17) | a clip is read as the `mp4` form over the `file` protocol alone | the clip is a rented machine's bytes (D35), and a guessed form can name other files on the Mac | the bare read command |
| [D18](#d18) | each video is finished as its clip lands, with the pod up | the record and the terminal report as the session goes; a finish is about 20 s of a clip's minutes | finishing after the teardown |
| [D19](#d19) | a free finish that fails stops the session before it rents, and the refusal names `--without` first, then deleting the raw file | a Mac that cannot finish one clip would pay for more it cannot finish, and `--without` keeps the paid clip | renting anyway; naming the delete alone |
| [D20](#d20) | a video record that cannot be read refuses the whole session, and a session that rents nothing writes no session record | nobody can say whether an unread video is queued; a record tells of a pod | skipping it |
| [D21](#d21) | the models land after the endpoint answers and before the step `pod` `ready`, under no step of their own | the app's job loop reads `pod` and `teardown` alone | a `models` step |
| [D22](#d22) | the free checks refuse a port 8189 that answers before anything is finished | a second session must not touch the first's raw clips | the check beside the rent alone |
| [D23](#d23) | a session locks each runs root's `video-sessions/hold.lock` from before it finds its videos until it ends | a delete during a free finish would be followed by the written video, a likeness left behind | the session record's lock alone, which opens at the rent |

### D1

Built in [The verb](#the-verb) and [The session](#the-session).

### D2

Built in [The pod and the models](#the-pod-and-the-models).

### D3

The graph is the recipe's, from `0206-video-request`. The finish is [The codec and the finish](#the-codec-and-the-finish).

### D4

Built in [The codec and the finish](#the-codec-and-the-finish).

### D5

The request's, done in `0206-video-request`. A session patches the record's `prompt` whole.

### D6

The files are `0206-video-request`'s. A session writes the raw clip and the video.

### D7

The port is `VIDEO_PORT`, 8189, in `video_session.py`, held equal to `video/gpunit.toml` by a test.

### D8

In `video/gpunit.toml`.

### D9

This change is the second, the session.

### D10

Built in [Making a video](#making-a-video). A transient failure of the transport is not a failure on the pod: the video
stays queued for a new session.

### D11

Built in [Making a video](#making-a-video) and [The session](#the-session). A disk fault while the clip or a failure is
written ends the session, refused, naming the retry.

### D12

Built in [The limit and the price](#the-limit-and-the-price). An estimate above the limit is said after the price.

### D13

Built in [The guards](#the-guards). An image **has videos** when its delete would take one.

### D14

No task opens it.

### D15

This change's phases are the session's, in [tasks](tasks.md).

### D16

`in_runs(args, wired, retry, body)` checks the runs roots, refuses one named twice with `retry`'s command, tees to each
`log.txt`, makes the `Steps` and prints a `Refusal`.

`in_pod(folder, *, limit, gpunit_cli, failed, body, wired, seams, steps, record)` is `_rendered`'s block: record,
session, endpoint, `body(session, client, server)`, teardown, and every `except`.

`_session` and `_rendered` keep their signatures. The `except` lines keep their indentation, so `tests/mutants.json`'s
needles still match.

### D17

`-protocol_whitelist file -f mp4` before `-i`. After it, `-vf scale=<w>:<h> -frames:v 321` bounds the decoded bytes,
and a clip of more than 320 frames is refused.

### D18

Built in [Making a video](#making-a-video).

### D19

The refusal names `--without <video>`, which keeps the clip for later, and then the raw file, whose delete lets a
session render the video again.

### D20

The refusal names `isekai discard <video>`.

### D21

The lines of the fetcher reach the log with their printable characters alone.

### D22

Built in [The session](#the-session).

### D23

`library.video_hold(folder)` is a context manager taking the exclusive lock, and refuses when it is held: a video session
is running. It also refuses on a filesystem with no locks (`UNSUPPORTED`), as `Record.open` does.

A session's id is a start in UTC, so no record takes the name `hold`.

## The modules

```
  cli._render ──┬──▶ render.run_session ────────────┐
                └──▶ video_session.run_video_session ┴──▶ render.in_runs, render.in_pod
                              │
        ┌─────────────────────┼────────────────────────┐
        ▼                     ▼                        ▼
  pipeline/video.py     boundary/gpu.py          boundary/ffmpeg.py
   find · sample ·       land_models ·            Codec · Ffmpeg
   finish · fail         Seams
        │
        ▼
  shared/finish.py
```

## The verb

`render_arguments` of `verbs/session.py` adds `--videos`. Under it:

- a request is refused, before anything;
- `--without` takes a video's clip path, `…/<seed>.video-<k>.mp4`;
- `--session` names `<collection>/video-sessions/<ID>.json`;
- the command named for the rest, and for a runs root named twice, is
  `uv run python -m isekai render --videos <runs>… [--without <video>]…`, from `again(…, videos=True)` of
  `isekai/interface/requests.py`.

## The session

```
  8189 free? ─▶ ffmpeg? ─▶ --limit in bounds? ─▶ hold each root ─▶ find videos, less --without
      ─▶ check records, sources, recipes ─▶ finish every raw clip ─▶ nothing queued? say so, exit 0
      ─▶ limit, price ─▶ records, watchdog ─▶ pod ─▶ land models ─▶ each video ─▶ teardown
```

- **Find:** every video of every run under the named roots, by run, flow, group, seed, `k`.
- **To finish:** a video whose raw file is on disk, whatever its outcome. **To make:** a `queued` one with no raw file.
- **Checks:** every record is read. A video to finish or make whose source is gone, or whose bytes are not
  `source_sha256`, is refused; one to make whose recipe's digest is not `recipe_digest` is refused. Every refusal is
  printed before the exit.
- **`--without`:** compared resolved against each found clip; one that names no video to finish or make is refused.
- **Record:** `asked` counts the videos to make by flow, and `planned` holds `{digest, flow, images}` per run and flow,
  as a render's does.
- **Messages:** `nothing queued; nothing was rented`, or `nothing left to render; nothing was rented` after a free finish.

## The codec and the finish

`isekai/boundary/ffmpeg.py`, stdlib only: a protocol `Codec` and `Ffmpeg(run=subprocess.run, which=shutil.which)`.

| method | runs |
|---|---|
| `check()` | refuses when `which("ffmpeg")` finds nothing, or `ffmpeg -hide_banner -encoders` lists no `libx264`; both name `brew install ffmpeg` |
| `read(clip, width, height) -> bytes` | `ffmpeg -v error -protocol_whitelist file -f mp4 -i <clip> -f rawvideo -pix_fmt rgb24 -`; refuses a failed run, and output that is empty or no multiple of `width × height × 3` |
| `write(path, frames, width, height, fps)` | `ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s <w>x<h> -r <fps> -i - -an -c:v libx264 -crf 14 -pix_fmt yuv420p -f mp4 <temp>`, frames on stdin, then `os.replace`; the temp `.<name>.partial` goes on any failure |

`isekai/shared/finish.py` holds the block under **The finish, on the Mac** of [brief](brief.md) as it stands, and
`finish(frames, still) = close(match(frames, still))`. numpy and Pillow are imported inside its functions, as
`shared/chain.py` does.

## The pod and the models

`video/gpunit.toml` states the brief's **The pod** in the keys `gpunit.toml` uses, its port a table
`ports = [{ remote = 8188, local = 8189 }]`. gpunit keeps its records in the folder it runs in, so the video's verbs run
there: `uv run --directory video --env-file ../.env gpunit volume up --yes`, and likewise `status`, `down` and
`volume down`. `.gitignore`'s `.gpunit/` already covers `video/.gpunit/`.

`land_models(ssh, manifest, say, *, run, pause_s)` in `isekai/boundary/gpu.py`:

- the argv is `[ssh[0], "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", *ssh[1:], LAND_SCRIPT]`, the brief's script;
- the manifest is `config/video_models.json`'s bytes on standard input, through `subprocess.run`, which kills the child
  when the watchdog interrupts;
- up to three tries, `pause_s` apart, then a `Refusal`.

`Seams` gains `codec`, `ssh_run` (`subprocess.run`) and `retry_s` (15).

## Making a video

`isekai/pipeline/video.py`, whose module docstring stops saying it uses no endpoint:

```
  read_runtime ─▶ upload the stripped still ─▶ patch ─▶ submit, wait ≤ 1800 s
      ─▶ write raw ─▶ record graph_sha256, runtime, duration ─▶ read raw ─▶ finish ─▶ write video
      ─▶ record made ─▶ delete raw
```

- The raw file is written with `write_atomically`, so no session finds half a clip.
- `finish` refuses a clip of fewer than 13 frames with a `Refusal`, before the brief's block, whose `close` needs them.
- A made video is reported by `steps.image({"run", "digest", "flow", "version", "seed"}, total, runs)`, the seed a
  string; it records and prints it.
- `total` is the videos to finish and the videos to make. A free finish reports its line the same way, before the
  records open, so no record holds it.

- The patch sets `still`'s `image`, `half`'s and `loop`'s `width` and `height`, `positive`'s `text`, `noise_seed` of
  `sample_high` and `sample_low`, and `save`'s `filename_prefix`.
- `read_runtime` is asked outside the failure guard: no answer ends the session, the video still queued.
- A `Refusal` from the upload, the graph or the wait records `failed` with its `reason`. The report is asked again; no
  answer ends the session.
- A `Refusal` or `OSError` from the finish is printed, counts as a failure and leaves the raw file and `queued`.
- The scaled still is `upright_image(source)` resized to the record's `size` by lanczos.

## The limit and the price

`config/render.json` gains `models_s` 360 and `per_video_s` 360, and `Timing` of `plan.py` both fields.

```
  seconds = boot_s + models_s + Σ videos × max(median(recorded), per_video_s) + teardown_s
  limit   = min(video ceiling, max(FLOOR_S, ceil(seconds × limit_factor)))
```

- `recorded` is the `duration` of the newest `made` records of the videos' own runs root, `RECENT` of them.
- The price is `gpu.bounds(REPOSITORY / "video").max_hourly + volume_rate`, times `seconds` (about) and the limit
  (at most).
- Standard error gets `session limit <n>s`, then `<n> video(s), about <m> min and $<x>, at most $<y>`.
- `_limit` takes the spec's name, so its refusal says `video/gpunit.toml`.

## The guards

`artifacts.py` adds `VIDEO_SESSIONS = "video-sessions"`; `library.py` adds `video_hold(folder)`, `video_held(folder)`,
true while any `*.lock` of that folder is held, and `video_running(run)`; `discard.py` adds `takes_videos(image)`.

| act | refused while held |
|---|---|
| `discard` (`verbs/drafts.py`) | when `takes_videos` says the path takes one |
| the app's delete of a render (`ui/routes/images.py`) | when `takes_videos` says so |
| `approve --cancel` (`verbs/runner.py`) | always |
| the app's cancel, and the review's reason for it (`ui/routes/reviewing.py`) | always |

`takes_videos` is true for a video's clip; for a render, when its seed has a video; for an edit, when a video was made
from an image of its chain. The app asks `Surface.filming(collection)`, beside `rendering`.

## The documents

| page | says |
|---|---|
| `docs/decisions.md` | [D23](../../../docs/decisions.md#d23--system-dependencies-refuse-rather-than-being-assumed): `ffmpeg` a system dependency · D26: the video session's limit and price · D27: a video volume holds the image's manifest and the video's · D36: one image session and one video session · D74: a video session's hold · D78: a session makes the video, raw clip first, a failed one waits |
| `docs/principles.md` | **State**'s known breaks: a session rewrites a video's record |
| `THREAT_MODEL.md` | the video pod and its volume, the fetch over SSH, `ffmpeg` decoding a pod's bytes |
| `AGENTS.md` | the video pod's guardrails: `gpunit-isekai-video`, commands from `video/` |
| `README.md`, `docs/data-flow.md`, `docs/modules.md`, `docs/pins.md` | how to make videos, the flow, the modules, the second pinned digest |

## Tests

Unit tests alone, so no end-to-end run is added; no test is removed. Each scenario of the video delta gets a test at
least: `grep -c '^#### Scenario:' openspec/changes/0207-video-session/specs/video/spec.md` prints `36`.

| file | adds or changes |
|---|---|
| `tests/test_video_finish.py`, new | `Ffmpeg`'s checks and commands, the finish on arrays |
| `tests/test_video_session.py`, new | the spec file, the landing, making and failing, the verb, the limit, the record, the guards |
| `tests/test_render.py` | `TIMING` gains `models_s` and `per_video_s` |
| `tests/test_ratchets.py` | `_rendered` leaves `LONG_FUNCTIONS`, and `FUNCTION_ROWS` drops |
| `tests/test_ui_api.py` | the app's refusals beside a video session |
| `tests/record/verbs.json` | `render`'s arguments, regenerated |

- No test runs `ffmpeg`, `ssh` or a pod: the codec, `ssh_run`, the session and the client are `Seams`'.
- The modified requirements keep their scenarios, so their tests stand. `tests/test_video_session.py` binds
  `pod-image:boot:the-pinned-digest-is-booted` again, for `video/gpunit.toml`.

## Dependencies

None.

## Risks / Trade-offs

- Wan and the smoothing have not run joined on a GPU; the operator's first session is the proof ([D15](#d15)).
- The app's billing reads `.gpunit/` of the repository alone, so it shows no video pod or volume.
- A general prompt, one that does not name what is in the picture, was never tried.
- A raw clip that can never be finished stops every session over its root until `--without` keeps it out or someone
  deletes it ([D19](#d19)).

## Verdict

Build it: the session reuses the render's teardown and record, the paid clip is on disk before anything can fail it, and
nothing in the build rents.
