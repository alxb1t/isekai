# Video oneway — tasks

The one-way recipe, then the choice of recipe, its finish, the screen's groups and the documents. No phase rents a GPU.

## Progress

- [x] 1 — the recipe `oneway-wan`: graph, manifest, motions, its digest pinned and in the changelog · moderate
- [x] 2 — recipes by motion: each motion names its recipe, `--recipe`, the offer groups both, the request records the chosen one · hard
- [x] 3 — the finish by recipe, no fade for one-way; the session patches either graph by role · moderate
- [x] 4 — ① the loop and one-way groups of motion buttons, `j k` across them · moderate
- [x] 5 — the documents: D78, J10 in `ui/design/spec.md`, the operator's pages · moderate

## 1 — the recipe `oneway-wan`: graph, manifest, motions, its digest pinned and in the changelog

- [x] 1.1 Write `videos/oneway-wan/video.json`, `graph.json` and `motions.json` as
  [The one-way recipe](design.md#the-one-way-recipe) states them.
  Verify: `test -f videos/oneway-wan/graph.json` exits `0`.
- [x] 1.2 Add `oneway-wan` to `VIDEO_PINNED` in `tests/test_flow.py`, at the digest `recipe_digest` of
  `isekai/foundation/video.py` gives; this phase's changelog bullet names it, which the pin's changelog test holds.
  Verify: `git grep -n "oneway-wan" -- tests/test_flow.py` prints a line; `uv run pytest tests/test_flow.py -k video_pinned` passes.
- [x] 1.3 In `tests/test_video.py`, run `test_video_recipe_reads_the_values_the_manifest_states` over
  `registry.tracked_recipes()`, and make `_graph_files` the sorted set of every tracked recipe's graph files.
  Verify: `git grep -n "tracked_recipes()" -- tests/test_video.py` prints a line; `uv run pytest tests/test_video.py -k video_recipe` passes.
- [x] 1.4 Add `test_video_oneway_graph_starts_at_the_still_alone` to `tests/test_video.py`, keyed
  `video:oneway:the-graph-starts-at-the-still-alone`, holding the graph of [D7](design.md#d7).
  Verify: `uv run pytest tests/test_video.py -k oneway_graph` passes.
- [x] 1.5 Add `test_video_oneway_motions_load_in_the_files_order` to `tests/test_video.py`, keyed
  `video:motions:the-one-way-motions-load-in-order`, holding the prefix and the names.
  Verify: `uv run pytest tests/test_video.py -k oneway_motions` passes.
- [x] 1.6 Add `test_video_motions_each_name_belongs_to_one_recipe`, keyed `video:motions:a-name-belongs-to-one-recipe`;
  it also holds the size rule and the `kept` length equal across the tracked recipes ([D20](design.md#d20)).
  Verify: `uv run pytest tests/test_video.py -k belongs_to_one_recipe` passes.

## 2 — recipes by motion: each motion names its recipe, `--recipe`, the offer groups both, the request records the chosen one

- [x] 2.1 In `isekai/pipeline/video.py`, add `ONE_WAY` and `RECIPES` beside `RECIPE` ([D20](design.md#d20)), and give
  `request` a keyword `recipe: str | None = None`, resolved and refused as [D19](design.md#d19) draws.
  Verify: `git grep -n "RECIPES" -- isekai/pipeline/video.py` prints a line.
- [x] 2.2 In `isekai/interface/verbs/videos.py`, add `--recipe`, pass it to `request`, name it among what `--again` refuses,
  and say in `--motion`'s help that it picks the recipe. Add a case to `test_video_verb_refuses_again_beside_a_requests_argument`.
  Verify: `git grep -n -e "--recipe" -- isekai/interface/verbs/videos.py` prints a line.
- [x] 2.3 In `tests/test_video.py`, give `_ask` a `recipe` of None, and add
  `test_video_request_takes_the_recipe_its_motion_names`, marked with each `video:choice:` key but the named recipe's.
  Verify: `uv run pytest tests/test_video.py -k takes_the_recipe` passes.
- [x] 2.4 Add `test_video_request_refuses_a_recipe_that_is_not_the_motions`, keyed
  `video:refusals:a-recipe-that-is-not-the-motions`, and `test_video_verb_takes_a_named_recipe`, keyed
  `video:choice:a-named-recipe-is-taken`. Verify: `uv run pytest tests/test_video.py -k "not_the_motions or named_recipe"` passes.
- [x] 2.5 Make `offer` of `isekai/pipeline/video.py` compose each recipe of `RECIPES` and state `recipes`
  ([D21](design.md#d21)); add the field to `Offer` and to `VideoOffer` of `isekai/interface/ui/shapes.py`.
  Verify: `git grep -n "recipes: dict" -- isekai/interface/ui/shapes.py` prints a line.
- [x] 2.6 Extend the offer tests of `tests/test_video.py` and `tests/test_ui_videos.py` to every motion and its recipe; the
  first also holds `FRAMES` to each recipe's graph and `sorted(RECIPES)` to `registry.tracked_recipes()`.
  Verify: `uv run pytest tests/test_video.py tests/test_ui_videos.py -k offer` passes.
- [x] 2.7 Run `uv run python -m tools.derive_wire`, and add `recipes`, each motion under `loop-wan`, to the `offer`
  fixture of `ui/src/video.test.ts`. Verify: `git grep -n "recipes" -- ui/src/wire.ts` prints a line;
  `uv run python -m tools.typecheck_ui` passes.
- [x] 2.8 Run `uv run python -m tests.record`, which writes `tests/record/verbs.json` and `tests/record/routes.json`
  again; the offer's keys then hold `walks away`. Verify: `git grep -n "walks away" -- tests/record/routes.json` prints a line;
  `uv run pytest tests/test_record.py` passes.

## 3 — the finish by recipe, no fade for one-way; the session patches either graph by role

- [x] 3.1 Give `finish` of `isekai/shared/finish.py` a keyword `loop: bool` ([D22](design.md#d22)) and say so in its module
  docstring; pass `loop=True` in the colour test of `tests/test_video_finish.py`.
  Verify: `git grep -n "loop: bool" -- isekai/shared/finish.py` prints a line.
- [x] 3.2 Add `test_finish_a_one_way_clip_is_not_faded` to `tests/test_video_finish.py`, keyed
  `video:finish:a-one-way-clip-is-not-faded`: with `loop=False` the frames are `match`'s, with `loop=True` closed.
  Verify: `uv run pytest tests/test_video_finish.py -k one_way` passes.
- [x] 3.3 In `finish` of `isekai/pipeline/video.py`, pass `loop=body["recipe"] != ONE_WAY`, and correct its docstring and
  the comments on `FRAMES` and `FEWEST`. Verify: `git grep -n "!= ONE_WAY" -- isekai/pipeline/video.py` prints a line.
- [x] 3.4 Add `test_video_finish_follows_the_records_recipe` to `tests/test_video.py`, keyed
  `video:finish:the-recipe-decides`, with a codec of its own whose first frame differs from the rest in a patch.
  Verify: `uv run pytest tests/test_video.py -k finish` passes.
- [x] 3.5 In `tests/test_video_session.py`, give `_video` a `recipe`; run `test_raw_clip_is_on_disk_before_its_record_moves`
  over both, nodes by role, keyed also `video:making:a-one-way-video-runs-its-own-graph`. Verify:
  `git grep -n "a-one-way-video-runs" -- tests/test_video_session.py` prints a line; `uv run pytest tests/test_video_session.py -k raw_clip` passes.

## 4 — ① the loop and one-way groups of motion buttons, `j k` across them

- [x] 4.1 Add `motionGroups` to `ui/src/video.ts` ([D23](design.md#d23)), and draw each group with its label in
  `ui/src/views/MakeVideo.vue`, the `motions` label and its key hints standing once above them.
  Verify: `git grep -n "motionGroups" -- ui/src/views/MakeVideo.vue` prints a line.
- [x] 4.2 Add `spec('ui:make-video:the-motions-are-grouped', …)` to `ui/src/video.test.ts`, over motions of both recipes:
  the groups, `stepped` crossing them, the screen's use. Verify: `git grep -n "the-motions-are-grouped" -- ui/src`
  prints a line; `uv run python -m tools.test_ui ui/src/video.test.ts` passes.

## 5 — the documents: D78, J10 in `ui/design/spec.md`, the operator's pages

- [x] 5.1 Amend D78 in `docs/decisions.md`: the motion picks the recipe, `loop-wan` by default; a loop's finish fades its
  end into its start and `oneway-wan`'s fades nothing. Add `0211` to its *Made by*.
  Verify: `git grep -n "oneway-wan" -- docs/decisions.md` prints a line.
- [x] 5.2 In `ui/design/spec.md`, J10: the loop motions and those of `videos/oneway-wan/motions.json` in their groups,
  and the J10·3 drawing with the *loop* and *one-way* labels. Verify: `git grep -n "videos/oneway-wan/motions.json" -- ui/design/spec.md` prints a line.
- [x] 5.3 In `docs/data-flow.md`, state `--recipe`, the recipe a motion picks and its refusal, both recipes'
  `motions.json`, and a finish that fades a loop alone, in its `loop blend` drawing too. Verify: `git grep -n -e "--recipe" -- docs/data-flow.md` prints a line.
- [x] 5.4 In `README.md`, a video is a loop or a one-way clip, the `short, silent and looping` line included; `--recipe` asks
  for a one-way prompt, and the layout names `videos/oneway-wan/`. Verify: `git grep -n "videos/oneway-wan" -- README.md` prints a line.
- [x] 5.5 In `docs/pins.md`, the video's models are held to each recipe's graph; in `isekai/pipeline/README.md` and
  `isekai/shared/README.md`, the finish closes a loop's clip alone. Verify: `git grep -n "each recipe's graph" -- docs/pins.md` prints a line.
- [x] 5.6 **HALT CHECK** The image's files stand as on `main`, and this phase leaves them so.
  Verify: `git diff --exit-code main -- Dockerfile config/image.json config/models.json isekai/boundary/pod_start.py isekai/boundary/provision.py` exits `0`.
