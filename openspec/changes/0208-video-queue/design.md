# Video queue — design

The app gets the free half of video: compose a prompt, queue through `isekai video`, list, count and take back.
Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

- `isekai video` queues a record beside a render, and `isekai render --videos` makes it
  ([D78](../../../docs/decisions.md#d78--a-video-is-requested-free-and-lives-and-dies-with-its-render)).
- `--motion` is a free label, no motion list exists, and the app shows no video.
- The design's journey J10 splits into video queue, video view and video session. This change is the first.

```
render view ──⇧V──▶ make a video ──Queue──▶ server ──child──▶ isekai video ──▶ record: queued
     ▲                                                                              │
     └────────────── chain: video n · queued ◀──────────────────────────────────────┘
                              └──▶ queued video's view ──Take back──▶ child: isekai discard
```

## Goals / Non-Goals

**Goals**: queue a video from the app, see which renders have videos, take a queued one back, close `0206·S3`.

**Non-goals**: playing a clip, deleting a made video, comparing videos, running a session, quoting its price.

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
| [D17](#d17) | the recipe's digest covers `video.json` and `graph.json`, never `motions.json` | a retuned motion must not make a queued video stale, and the committed pin stays | hashing every file; motions outside `videos/` |
| [D18](#d18) | the sentence and the pronoun follow the table in [the sentence](#the-sentence-about-the-still) | one reading of D3, D11 and D12 | a sentence written by a model |
| [D19](#d19) | `isekai/pipeline/video.py` makes the offer: each motion's composed prompt, size, 32 fps, 160 frames and a drawn seed | the page composes nothing, and the request's own size rule refuses early | composing in the page |
| [D20](#d20) | the app runs `isekai video` and `isekai discard` as short children it waits for, apart from the job slots | D4: the CLI is the one path, and neither rents anything | calling `request` in the server's process; a job slot |
| [D21](#d21) | the routes are those in [the routes](#the-routes) | a video hangs off its render's address, as a bake does | routes per bake |
| [D22](#d22) | *Take back* takes only a queued video with no raw clip, with no confirm | it costs nothing to queue again; a raw clip is money | a confirm dialog; taking a failed one |
| [D23](#d23) | the make-a-video screen holds an edit per motion while it stays, and its keys are `j` `k` `↑` `↓`, `⇧R`, `⇧N`, `Mod+↵`, `Esc` | edits are work; a command is `⇧` and a letter | one prompt box that a motion change overwrites |
| [D24](#d24) | the queued video's view is the large view at `…/video/<n>`; the chain nests each video under its image; `j` `k` walk rows that have a view | one view family, as a bake's is | a screen of its own |
| [D25](#d25) | the Hub tile and the cell modal count every video of the render's seed, whatever its state or source image | the tile is the render's, and a video is numbered per seed | counting made videos alone |
| [D26](#d26) | `publish` looks for the image again once the record is linked, and unlinks the record when it is gone | the card `0206·S3` is open at this commit: a delete between the check and the link still publishes | closing the card with a test alone |
| [D27](#d27) | `sheet:schema:field-order-is-declared-once` holds the render prompt alone: the video sentence keeps D12's order, and `test_no_second_ordering_is_defined_anywhere_else` exempts `isekai/pipeline/video.py` from its `hair_silhouette` text check alone | the sentence is prose about the still, in the brief's order; `field_name_literals` still holds the module to no literal ordering | the schema's order in the sentence, which D12's example rules out; hiding the field name from the test |

### D1

This change is **video queue**. The view and session versions are not cut here.

### D2

`motions.json` is read by `load_motions` in `isekai/foundation/video.py`:

```
{"motions_version": 1,
 "prefix": "Anime illustration, Live2D style, very limited motion.",
 "motions": [{"name": "breathing", "text": "{She} {breathes|breathe} slowly …"}, …]}
```

A key it does not read, or one it lacks, is refused, naming it, at the top level and in each motion.

### D3

The fields are the approval's, as `_approved` in `isekai/interface/ui/routes/common.py` returns them. A bake's image
takes its render's approval.

### D4

The size line reads `416×608 · 32 fps · 160 frames · 5 s`. `FRAMES = 160` sits beside `FPS` in
`isekai/pipeline/video.py`, and a test holds it to the `kept` node's `length` in `videos/loop-wan/graph.json`.

### D5

The session version's. Nothing here.

### D6

The session version's. Nothing here.

### D7

See [show](#show-and-the-counts).

### D8

This change takes `⇧V`, `j` `k` and `↵` opening the still, which the cell modal already does. *Delete this render?*
naming bakes and videos is the view version's.

### D9

The view version's. Nothing here.

### D10

The card is closed by the fix of [D26](#d26) and its test.

### D11

`motions.json` holds these texts with pronoun tokens: `{She}`, `{she}`, `{Her}`, `{her}`, and `{breathes|breathe}`,
whose first form is for *she* and *he* and second for *they*. e.g. `{She} {tilts|tilt} {her} head very slightly`.

### D12

See [the sentence](#the-sentence-about-the-still).

### D13

The view version's. Nothing here.

### D14

The session version's. Nothing here.

### D15

Each phase ends green; `make e2e` is CI's.

### D16

The run's models. Nothing in the tree.

### D17

`recipe_digest` skips the name `motions.json`. `VIDEO_PINNED` in `tests/test_flow.py` does not change.

### D18

See [the sentence](#the-sentence-about-the-still).

### D19

`offer(image, fields, rng)` returns the motions' names and prompts, the size from `_size`, and a seed drawn as
`request` draws one. It writes nothing.

### D20

`isekai/interface/ui/videos.py` holds `queue` and `take_back`. Each runs `sys.executable -m isekai …` with
`cwd=REPOSITORY`, waits, and raises `Refusal` with the child's `refused:` line.

Values go as `--prompt=…` and `--motion=…`, so a prompt opening with `-` is no flag. `queue` reads the number from
the child's `video wrote <path>` line.

### D21

See [the routes](#the-routes).

### D22

`take_back` reads the record first. The page sends the prompt, seed and source edit its view showed, and a record
holding others is refused, naming a reload, as a freed number goes to the next video. Its other refusals name the next
step:

| the video | refused, naming |
|---|---|
| made or failed | `isekai discard <clip>` |
| queued with a raw clip | `isekai render --videos`, which finishes it free |
| a record that cannot be read | `isekai discard <clip>` |

The `discard` child refuses on its own beside a render or a video session.

### D23

See [the screen](#the-make-a-video-screen).

### D24

See [the chain](#the-chain-and-the-queued-videos-view).

### D25

See [show and the counts](#show-and-the-counts).

### D26

In `publish`, after `create` succeeds: `if not image.is_file()`, `path.unlink(missing_ok=True)` and raise the same
refusal, as a delete may take the record first. A render's delete and an edit's each unlink the images before they
list the videos, so neither leaves one.

### D27

The change's `sheet` delta restates *A schema is a declared field list inside its flow*: the one ordering is the
render prompt's, and the video sentence's is its own. In `tests/test_sheet_schema.py`,
`test_no_second_ordering_is_defined_anywhere_else` leaves `isekai/pipeline/video.py` out of the `carriers` it builds
from the text `hair_silhouette`, and its comment says why; `field_name_literals`, `ORDERING_CARVE_OUT` and the second
assertion do not change.

## The sentence about the still

| part | from the sheet's | written as |
|---|---|---|
| head | `framing`, `count` | the framing tags joined by `, `, then ` of ` and the subject; no framing → the subject alone. Capitalised |
| hair | `hair_silhouette`, then `hair_colour` | ` with <adjectives> hair`, each adjective a tag ending ` hair` less that word; other tags follow, comma-joined |
| clothes | `clothes` | `, in ` and each tag with `a` or `an`, none before a plural; joined as `x, y and z` |
| pose | `pose` | `, ` and the tags, comma-joined |
| background | `background` | `, on a <adjectives> background` from tags ending ` background`; other tags comma-joined |

The sentence ends with `.`. A **plural** ends in `s` and not in `ss`: `jeans`, not `dress`. Hair with no adjective reads `with <tags>`.

| `count` less `solo` | subject | pronouns |
|---|---|---|
| `1girl` alone | a woman | she, her |
| `1boy` alone | a man | he, his |
| girls only, `2girls` or `multiple girls` | women | they, their |
| boys only, `2boys` or `multiple boys` | men | they, their |
| anything else, or empty | a person | they, their |

A composed prompt is `<prefix> <sentence> <motion text>`.

## The routes

All under `/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}`, in `isekai/interface/ui/routes/videos.py`.

| route | does |
|---|---|
| `GET …/videos/offer?edit=<k>` | the offer, for the render or for baked edit `k` |
| `POST …/videos` | body `motion`, `prompt`, `edited`, `seed`, `edit`; queues, answers `k` |
| `GET …/videos/{n}` | one video: state, motion, prompt, edited, seed, size, source edit, `at`, reason |
| `DELETE …/videos/{n}` | *Take back* |

`videos/offer` is registered before `videos/{n}`. A seed travels as a decimal string. The render's detail gains
`videos`: number, state, source edit, motion and refusal of each.

## The make-a-video screen

`ui/src/views/MakeVideo.vue`, at `…/<seed>/video` and `…/<seed>/edit/<k>/video`. Its state is plain functions in
`ui/src/video.ts`, which vitest reads.

```
┌──────────────┬───────────────────────────────────┐
│              │ motions        j k                │
│  the still   │ prompt         (textarea)         │
│              │ Use the composed prompt      ⇧R   │
│              │ seed           New seed      ⇧N   │
│              │ 416×608 · 32 fps · 160 frames · 5 s│
│              │ Queue ⌘↵       Back esc           │
└──────────────┴───────────────────────────────────┘
```

- A text equal to the composed one is no edit, and `edited` is sent only for an edit.
- *New seed* asks the offer again and takes its seed alone.
- Leaving with an edit held opens the Leave dialog, headed *Leave the video?*. *Queue* leaves with no question.
- The dialog names the edited motions over *nothing is queued*: *Your prompt for breathing is edited*, or with more
  than one, joined by `, `, *Your prompts for breathing, camera only are edited*.

## The chain and the queued video's view

```
the render · seed 42
  ↳ video 1 · breathing · queued          opens …/42/video/1
  ↳ edit 1 · baked 21:52:40               opens …/42/edit/1
      ↳ video 2 · hair in a breeze · made
```

The render's videos come first, then each bake by number with its videos under it. A video whose edit is not listed
stands one level in from the render. `j` goes down the rows with a view, `k` up, replacing the address.

On a video's view the media is the image it is made from, and the render's writes are not offered. *Make a video*
there opens the source's screen: `…/video`, or `…/edit/<k>/video` for a bake's video.

A video with no motion, as the terminal may make one, leaves the motion out of its row and view.

## show and the counts

`numbered_videos(group)` moves to `isekai/foundation/layout.py`, beside the other listings. `report` prints each
video under its seed:

```
  summon/outputs/001
     42
       video 1  queued  breathing  from 42.png
       video 2  <why its record cannot be read>
```

A video with no motion prints `-`. `library.Rendered` gains `videos: int`, from `video_numbers`.

## Tests

Tests live at the lowest layer that can fail: pytest and vitest. No test is removed or merged.

| file | binds |
|---|---|
| `tests/test_video.py` | the motions, the sentence, the pronoun, the offer, the image deleted as the record lands |
| `tests/test_flow.py` | a retuned motion keeps the digest |
| `tests/test_sheet_schema.py` | the one ordering, the video sentence's module exempt from its text check ([D27](#d27)) |
| `tests/test_ui_videos.py` (new) | the served offer, queue, the verb's refusal, take back, the detail's list, a damaged record, a video read |
| `tests/test_run_view.py` | `show` lists each video |
| `tests/test_ui_library.py` | a render's count |
| `ui/src/video.test.ts` (new) | the make-a-video screen's state, `j` `k`, the badge's words |
| `ui/src/bakes.test.ts` | the chain's nesting, the writes a video's view hides |
| `ui/src/api.test.ts` | the new request body |

- `test_show_reads_a_videos_files` changes: `show` now prints a line for its unreadable record.
- `tests/record.py` gains the new routes' calls, and `tests/record/` is regenerated.
- End-to-end runs added: none. A browser cannot run in the build's sandbox ([D15](#d15)).

## Dependencies

None.

## Risks / Trade-offs

- The screens are cut from the brief and the app's rules, not from the design's frames, which were not read.
- An edit's delete lists its videos before it unlinks. A request finishing in between leaves a record;
  `discard` takes it.
- `isekai video` as a child costs a Python start on each *Queue*.
- A browser test sees none of the new screens until a later change adds one.

## Verdict

Ready to build.
