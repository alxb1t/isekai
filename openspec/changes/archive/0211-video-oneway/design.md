# Video oneway — design

A second recipe, `oneway-wan`, for motions that end in a new pose; the motion chosen picks the recipe.
Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

Every request is made under `RECIPE = "loop-wan"` of `isekai/pipeline/video.py`: `request`, `offer` and `finish` know
no other. `loop-wan`'s graph pins the still as the first and the last frame, and its finish fades the clip's end into
its start.

`_patched` already patches a graph by role, from the record's recipe, and `isekai/interface/video_session.py` reaches
every graph through it. So the session takes a second recipe with no edit; a test proves it.

The pod image holds the models and the pinned ComfyUI, which has `WanImageToVideo`. A graph is uploaded per video, so
nothing is rebuilt.

## Goals / Non-Goals

**Goals:** a one-way recipe; its motions as a second group of buttons; `--recipe` for a prompt of one's own; a finish
that fades a loop alone.

**Non-goals:** a clip's seconds, chained segments and the quote by length, which are a change of their own after this
one; any change to `videos/loop-wan/`.

## Decisions

The ids D1 to D15 follow the Q numbers of [the brief](brief.md), which also holds the rows for the seconds setting.

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The motion picks the recipe: the screen shows a *loop* group and a *one-way* group of buttons; no recipe switch | The operator's, 2026-12-17: one choice, nothing to get wrong | a recipe switch |
| [D2](#d2) | The one-way motions are walks away, turns around, raises both hands, hands on the head, waves and walks toward the camera, each ending in its new pose, under their own prefix | The operator's, 2026-12-17: the motions asked for, and "very limited motion" would hold them back | the loop's prefix |
| [D5](#d5) | This change holds the recipe, its motions and the grouped buttons; the seconds, the chain and the quote come after it | The operator's, 2026-12-17: each diff reviewable | one change for both |
| [D6](#d6) | The one-way recipe is `videos/oneway-wan/` | The operator's, 2026-12-17: named for what it is, beside `loop-wan` | — |
| [D7](#d7) | `oneway-wan`'s graph pins the first frame alone, keeps every sampled frame, and its finish fades nothing; the record's recipe decides whether the loop is closed | The operator's, 2026-12-17: nothing to close; the colour curve falls back to a plain shift when few pixels stay still | a ring of frames |
| [D8](#d8) | The one-way motions' texts are those of `motions.json` under [The one-way recipe](#the-one-way-recipe) | The operator's, 2026-12-17 | — |
| [D14](#d14) | A request with no motion takes `loop-wan`; `isekai video` gains `--recipe` for a one-way prompt of one's own; the screen always sends a motion | The operator's, 2026-12-17: today's calls keep their meaning | — |
| [D15](#d15) | `loop-wan`'s bytes move with the seconds setting, not here | The operator's, 2026-12-17: a moved digest strands each queued loop video | a re-pin here |
| [D18](#d18) | `oneway-wan`'s manifest declares `loop-wan`'s roles; `loop` names its `WanImageToVideo` node, `first_frame` | the session patches by role, and a new role would move `loop-wan`'s digest | renaming the role; an optional manifest key |
| [D19](#d19) | A named recipe that is not the one holding the named motion is refused | a clip of the wrong shape is paid for | `--recipe` winning silently; refusing a motion no recipe holds |
| [D20](#d20) | `pipeline/video.py` declares the recipes a request can take, in the offer's order | a tuple is read in one place, and tests hold it to the tracked directories | listing `videos/` |
| [D21](#d21) | The offer adds `recipes`, motion to recipe; `prompts` stays one ordered map | `j` `k`, the edits and *Make another* key by motion name | groups nested in the offer |
| [D22](#d22) | `shared/finish.py`'s `finish` takes `loop`, and the pipeline reads it from the record's recipe | a manifest key would move `loop-wan`'s digest | a manifest key; a second finish |
| [D23](#d23) | `motionGroups` of `ui/src/video.ts` groups the offer's motions for the screen | the grouping is a plain function a unit test reads | grouping in the template |

### D1

The screen has no recipe control. The chosen motion names the recipe through `isekai video --motion`, per [D19](#d19).

### D2

The names and the prefix are in `motions.json` under [The one-way recipe](#the-one-way-recipe).

### D5

The seconds setting is cut after this change ships. Nothing here adds `seconds` to a record.

### D6

The directory holds `video.json`, `graph.json` and `motions.json`, as `videos/loop-wan/` does.

### D7

The graph is described under [The one-way recipe](#the-one-way-recipe), and the finish under [D22](#d22).

### D8

The texts are copied into `motions.json` byte for byte; the brief's table escapes each `|` of a verb token.

### D14

`request` takes `recipe`, which defaults to None, so a caller that names none keeps its call. The app sends `--motion`
and never `--recipe`.

### D15

`videos/loop-wan/video.json` and `videos/loop-wan/graph.json` stay as they are, so `VIDEO_PINNED["loop-wan"]` stays.

### D18

`REQUIRED_NODES` of `isekai/foundation/video.py` stays. The role `loop` means the node that takes the clip's size.

### D19

The recipe of a request is resolved before anything is read or written:

```
--recipe given?  ── no ──▶ a recipe holds --motion? ── yes ──▶ that recipe
      │                                            └─ no ───▶ loop-wan
      yes ──▶ another recipe holds --motion? ── yes ──▶ refused
                                             └─ no ───▶ the named recipe
```

The refusal names the motion, both recipes and the fix: drop `--recipe`, or give another `--motion`. A name no
`videos/` directory has is refused by `load_recipe`, which lists the tracked ones.

### D20

`RECIPE = "loop-wan"` stays as the default, beside `ONE_WAY = "oneway-wan"` and `RECIPES = (RECIPE, ONE_WAY)`. The
offer states one size and one frame count, so a test holds the size rule and the kept length equal across the recipes,
and that a motion name belongs to one of them. The offer's test holds `RECIPES` to the tracked directories.

### D21

`Offer` and `shapes.VideoOffer` gain `recipes: dict[str, str]`, after `prompts`. `prompts` holds `loop-wan`'s motions
and then `oneway-wan`'s, each composed under its own recipe's prefix.

### D22

`finish(frames, still, *, loop)` matches the colours, then closes the clip only when `loop`. `finish` of
`pipeline/video.py` passes `loop=body["recipe"] != ONE_WAY`, so every older record is still closed. `FEWEST` holds for
both recipes: a shorter clip is broken either way.

### D23

`motionGroups(offer)` returns `{ label, motions }` for each recipe holding a motion, in the offer's order; the labels
are `loop` for `loop-wan` and `one-way` for `oneway-wan`. `stepped` keeps walking `offer.prompts`, so `j` and `k` cross
from one group into the next.

## The one-way recipe

The files of `videos/oneway-wan/`. `video.json`:

```json
{
  "video": "oneway-wan",
  "manifest_version": 1,
  "size": {"divisor": 2, "multiple": 16},
  "nodes": {"still": "still", "half": "half", "loop": "first_frame", "positive": "positive",
            "sample_high": "sample_high", "sample_low": "sample_low", "save": "save"}
}
```

`graph.json` is `videos/loop-wan/graph.json` with these edits and no other:

- The node `loop` is replaced by `first_frame`, on one line, with no `end_image`:
  `"first_frame": {"class_type": "WanImageToVideo", "inputs": {"positive": ["positive", 0], "negative":
  ["negative", 0], "vae": ["vae", 0], "width": 768, "height": 1152, "batch_size": 1, "start_image": ["half", 0],
  "length": 81}},`
- Each link to `loop` in `sample_high` and `sample_low` names `first_frame`, with the same output number.
- The nodes `unseamed`, `first` and `ring` are removed.
- `double` takes `"images": ["decode", 0]`.
- `kept` stays at length 160: RIFE turns 81 frames into 161, and the last is dropped.

`motions.json`:

```json
{
  "motions_version": 1,
  "prefix": "Anime illustration, smooth natural motion.",
  "motions": [
    {"name": "walks away", "text": "{She} {turns|turn} and {walks|walk} away from the camera with natural steps. The camera does not move."},
    {"name": "turns around", "text": "{She} slowly {turns|turn} around in place until {her} back faces the camera. The camera does not move."},
    {"name": "raises both hands", "text": "{She} {raises|raise} both hands above {her} head and {holds|hold} them there. The camera does not move."},
    {"name": "hands on the head", "text": "{She} {lifts|lift} both hands and {rests|rest} them on top of {her} head. The camera does not move."},
    {"name": "waves", "text": "{She} {raises|raise} one hand and {waves|wave} at the camera, smiling. The camera does not move."},
    {"name": "walks toward the camera", "text": "{She} {walks|walk} toward the camera with natural steps. The camera does not move."}
  ]
}
```

## Tests

No end-to-end test is added, so no end-to-end run is added, and no test is deleted or merged. Each test is at the
lowest layer that can fail for it.

| test | file | layer | what it holds |
|---|---|---|---|
| `test_video_pinned_*`, a row for `oneway-wan` | `tests/test_flow.py` | unit | the pin |
| `test_video_recipe_reads_the_values_the_manifest_states`, over every tracked recipe | `tests/test_video.py` | unit | each manifest loads |
| `test_video_oneway_graph_starts_at_the_still_alone` | `tests/test_video.py` | unit | the graph of [D7](#d7) |
| `test_video_oneway_motions_load_in_the_files_order` | `tests/test_video.py` | unit | [D2](#d2) and [D8](#d8) |
| `test_video_motions_each_name_belongs_to_one_recipe` | `tests/test_video.py` | unit | [D20](#d20) |
| `test_video_request_takes_the_recipe_its_motion_names` | `tests/test_video.py` | unit | [D14](#d14), [D19](#d19) |
| `test_video_request_refuses_a_recipe_that_is_not_the_motions` | `tests/test_video.py` | unit | [D19](#d19) |
| `test_video_verb_takes_a_named_recipe` | `tests/test_video.py` | unit | `--recipe` through the verb |
| `test_finish_a_one_way_clip_is_not_faded` | `tests/test_video_finish.py` | unit | [D22](#d22), on arrays |
| `test_video_finish_follows_the_records_recipe` | `tests/test_video.py` | unit | [D22](#d22), from a record |
| `test_raw_clip_is_on_disk_before_its_record_moves`, over both recipes | `tests/test_video_session.py` | unit | patched by role |
| `ui:make-video:the-motions-are-grouped` | `ui/src/video.test.ts` | unit | [D23](#d23) |

The offer's tests in `tests/test_video.py` and `tests/test_ui_videos.py` take a step each for `recipes`, the first
also holding [D20](#d20)'s tuple and every recipe's kept length, and `tests/record/` is written again.

## Dependencies

None.

## Risks / Trade-offs

- A one-way motion may drift from the person's likeness more than a subtle loop does. It is judged by eye, on a video
  session the operator starts.
- *Make another* of a video whose motion is not offered, or has none, opens on the first motion, a loop one, as the
  screen already does. The group it stands in shows which recipe a queue takes.
- The player repeats a one-way clip too, so it jumps back to the still at its end.
- Each graph is checked against the pinned ComfyUI only on a pod. A refused graph leaves its video `failed`, with the
  endpoint's reason.

## Verdict

`feasible`: the same models and image, one new directory, and code that already patches by role.
