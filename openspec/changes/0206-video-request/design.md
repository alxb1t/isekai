# Video request — design

A video is a second kind of thing beside a render, built the way an edit is: a pinned recipe, a free request, files in
the render's group, gone with its source. Verdict: build it; nothing here rents a GPU.

## Context

The edit ([D51](../../../docs/decisions.md#d51--an-edit-is-one-flat-directory-pinned-by-its-digest)) already has each
piece: `isekai/foundation/edit.py` loads a pinned directory, `isekai/pipeline/edit.py` requests for free,
`isekai/foundation/layout.py` names the files and `isekai/foundation/discard.py` deletes them. The prototype's graph,
models and figures are in [brief](brief.md), under **The recipe, whole**.

## Goals / Non-Goals

- **Goals:** a recipe read and pinned, its models declared, a video requested, queued again and deleted, from the
  terminal.
- **Non-Goals:** rendering a video, `ffmpeg`, a pod, a session record, the guards beside a video session, the app.

## Decisions

This change is the request half of [D9](#d9). Rows [D1](#d1) to [D4](#d4), [D7](#d7), [D8](#d8), [D12](#d12) and
[D13](#d13) bind the video session, the next change. Rows [D16](#d16) to [D20](#d20) are the cut's, inside the brief's.

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `isekai render --videos <runs>…` renders the queued videos alone, on a pod and volume of their own; the operator opens and closes the volume, as for images | a pod stays made only by `isekai render` (D28), and the session's log, watchdog and teardown are reused | — |
| [D2](#d2) | Wan's manifest goes over SSH after the boot and the image's own fetcher lands it; no image rebuild | the prototype did exactly this; a rebuild and its proof cost more than the 2 minutes of image models | — |
| [D3](#d3) | Wan and the smoothing run in one graph on the pod; the colour match and the loop's blend run last, on the Mac | the order is free by measure, and one trip to the pod is enough | — |
| [D4](#d4) | the Mac's `ffmpeg` reads and writes h264, a system dependency as Ollama and node are: missing, or without `libx264`, the session refuses before it rents, naming `brew install ffmpeg` | the operator has it installed; D23 is the precedent; no package is added | — |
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
| [D16](#d16) | a record's `outcome` is `queued`, `made` or `failed`; a video whose file is gone is `made` with no clip on disk | *failed*, *queued* and *file gone* are read from the outcome and the disk | a stored `gone`, which goes stale |
| [D17](#d17) | `--again` takes a failed video alone, and keeps its number, prompt and seed | [D10](#d10) names a failed one; a gone one is discarded and requested again | queueing a made video again |
| [D18](#d18) | `isekai video` prints no render command | `isekai render --videos` does not exist in this build, and a printed command has to run | naming it now |
| [D19](#d19) | `video.json` holds the size rule and the nodes' ids, and the graph holds the rest | every value a request or a session patches is declared, none computed | the rule as a constant in code |
| [D20](#d20) | `isekai discard` of a video is refused beside a render session, as of any path | one check for one verb | a guard per kind of path |

### D1

The video session's, the next change.

### D2

The video session's.

### D3

This change holds the graph, in [The recipe](#the-recipe). The finish is the session's.

### D4

The video session's.

### D5

The record keeps `prompt`, `motion` and `edited`: [The files and the record](#the-files-and-the-record).

### D6

Built in [The files and the record](#the-files-and-the-record) and [The delete](#the-delete).
Fix note (2026-12-16, S1): an edit's delete also refuses beside a video with a clip and no record, its source unknown.

### D7

The video session's.

### D8

The video session's.

### D9

This change is the first, the request.

### D10

Built as `--again`, in [The request](#the-request).

### D11

This change names, shows and deletes `<seed>.video-<k>.raw.mp4`. A session writes it.

### D12

The video session's.

### D13

The video session's: nothing holds a run's root for a video yet.

### D14

No task opens it.

### D15

This change's phases are the request's, in [tasks](tasks.md).

### D16

`VideoOutcome` of `isekai/foundation/artifacts.py`.

### D17

Built in [The request](#the-request).
Fix note (2026-12-16, S4): `--again` also refuses a failed video whose recipe digest has changed since its request.

### D18

Built in [The verb](#the-verb).

### D19

Built in [The recipe](#the-recipe).

### D20

Built in [The delete](#the-delete).

## The recipe

`videos/loop-wan/` holds `graph.json`, the brief's block as it stands, and `video.json`:

```json
{
  "video": "loop-wan",
  "manifest_version": 1,
  "size": {"divisor": 2, "multiple": 16},
  "nodes": {"still": "still", "half": "half", "loop": "loop", "positive": "positive",
            "sample_high": "sample_high", "sample_low": "sample_low", "save": "save"}
}
```

`isekai/foundation/video.py` mirrors `isekai/foundation/edit.py`, with the same refusals: `VIDEOS_DIR`,
`MANIFEST_VERSION`, `MANIFEST_NAME`, `GRAPH_NAME`, `REQUIRED`, `KNOWN`, `REQUIRED_SIZE`, `REQUIRED_NODES`, a frozen
`Recipe(id, path, size, nodes)` with `graph()`, `digest` and `node(role)`, and `tracked_recipes`, `recipe_digest` and
`load_recipe(name, videos_dir)`.

The pins live in `tests/test_flow.py`, beside the edit's, as `VIDEO_PINNED`: the changelog may be cited from there.

## The files and the record

```
  <run>/<flow>/outputs/<NNN>/
      <seed>.video-<k>.json      the record, written by the request
      <seed>.video-<k>.raw.mp4   the pod's clip, a session's
      <seed>.video-<k>.mp4       the video, a session's
```

`layout.py` adds, and `run.py` re-exports:

- `VIDEO_STEM`, `VIDEO_CLIP`, `VIDEO_RAW`, `VIDEO_RECORD`, and `VIDEO_SUFFIXES` in delete order: clip, raw, record.
- `is_video_file`, `video_stem`, `video_file(group, seed, k, suffix)`, `video_numbers`, `next_video`,
  `delete_videos`.
- `VideoRef(run, flow, version, seed, k)` and `video_at(clip)`, which takes `<seed>.video-<k>.mp4` when the clip or its
  record is on disk, in a group laid out as a render's.

`artifacts.py` adds `VideoOutcome`, `VideoRecord` and `VIDEO_FILE`, version 1. The record's keys, in this order:

| key | holds | written by |
|---|---|---|
| `schema` | the kind and version | request |
| `recipe`, `recipe_digest` | what shapes the clip | request |
| `source`, `source_sha256` | the group's image it is made from | request |
| `size` | the video's width and height | request |
| `prompt`, `motion`, `edited` | the whole prompt, the motion's name or `null`, whether a person edited it | request |
| `seed` | the sampling seed | request |
| `outcome` | `queued`, `made`, `failed` | request, `--again`, a session |
| `at` | when the outcome was set, `2026-12-16T09:12:00Z` | request, `--again`, a session |
| `reason`, `graph_sha256`, `runtime`, `duration` | `NotRequired`: a session's account | a session |

`publish(group, seed, record)` in `isekai/pipeline/video.py` creates the record under `next_video`'s number with
`create`, and takes the next one when a rival took it.

## The request

`request(image, prompt, *, motion, edited, seed, rng, now)` in `isekai/pipeline/video.py` returns
`Queued(record, number, seed)`. It checks, then writes one record:

```
  prompt blank? ─▶ image a render or an edit's? ─▶ edit with no image? ─▶ each side % 32?
      ─▶ seed, drawn when none ─▶ same source, prompt and seed? ─▶ publish
```

The side rule is `divisor × multiple` of the recipe, and `size` is each side over `divisor`. The header is read by
`dimensions_or_refuse`. The duplicate's refusal names that video, and names `isekai video --again` when it failed.

`again(video, *, now)` reads the record, refuses any outcome but `failed`, and writes it back with `replace`: outcome
`queued`, a new `at`, no `reason`, `graph_sha256`, `runtime` or `duration`.

The suite patches no module of `isekai`: the seed's generator and the time are arguments.

## The verb

`isekai/interface/verbs/videos.py` holds `VIDEO_ROW`, `run_video` and `video_arguments`: `image` optional, `--prompt`,
`--motion`, `--edited`, `--seed`, `--again VIDEO`. A missing `--prompt` reads as empty. `--again` beside any of the
others, and neither an image nor `--again`, are refused. It prints `video wrote <record>` or
`video queued again <record>`, each path from the runs root.

## The delete

```
  discard_video ─▶ that video
  discard_edit  ─▶ the chain's edits ─▶ the videos whose source is one of their images
  discard_render ─▶ image, record ─▶ the seed's edits ─▶ the seed's videos ─▶ the group, if failures alone
```

- `discard_video(clip)` returns the paths gone; `delete_video(clip)` returns them as `Deleted`, with no thumbnail.
- `discard_edit` and `delete_edit` read every video record of the seed before anything goes, so an unreadable one
  refuses first.
- `run_discard` takes a path whose stem matches `VIDEO_STEM` to `delete_video`, and its refusal names the form of each kind of path.

## Tests

Unit tests alone: nothing a browser shows changes, so the change adds no end-to-end run and removes no test.

| file | adds |
|---|---|
| `tests/test_video.py`, new | the recipe's loading, the manifest, the numbers, the request, `--again`, the delete |
| `tests/test_flow.py` | the recipe's pin and its changelog check |
| `tests/test_run_view.py` | `show` reading a video's files |
| `tests/test_pipeline_cli.py` | the verb's reachability and the discard of a video |
| `tests/test_artifact_bytes.py`, `tests/golden/video.json` | the record's bytes |
| `tests/test_derivation.py`, `tests/test_package_paths.py` | the new deriver and the new anchor, as rows |
| `tests/record/verbs.json` | the new verb's arguments, regenerated |

## Dependencies

None.

## Risks / Trade-offs

- Wan and the smoothing have not run joined on a GPU; the first session is the proof ([D15](#d15)). A changed graph
  then re-pins `loop-wan` with a changelog entry.
- The manifest's digests are the brief's: the build reaches no model host, and the weekly drift run re-derives them.
- A queued video waits until the video session exists. The documents say so.
- `tests/test_flow.py` reads `CHANGELOG.md` for the recipe's digest, so the recipe's phase carries it in its entry.

## Verdict

Build it: each piece copies one the edit proved, and the irreversible act, a delete, takes only what a path names and
what was made from it.
