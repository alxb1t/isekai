# Video request — tasks

The request half of the video backend: each phase is free, and none rents a GPU.

## Progress

- [x] 1 — the recipe, its digest pinned, and its model list, derived and bound to the graph · moderate
- [x] 2 — a video's file names, its record and the run view that knows them · moderate
- [x] 3 — `isekai video`: the request, its refusals and `--again`, free and local · hard
- [x] 4 — the delete: a video alone, and every video of a render or an edit that goes · hard
- [ ] 5 — the documents: the decision, the modules, how to make a video · moderate

## 1 — the recipe, its digest pinned, and its model list, derived and bound to the graph

- [x] 1.1 Write `videos/loop-wan/graph.json`, the block under **The graph** of [brief](brief.md) as it stands, and
  `videos/loop-wan/video.json` of [The recipe](design.md#the-recipe).
  Verify: `uv run python -m json.tool videos/loop-wan/graph.json` exits `0`.
- [x] 1.2 Add `isekai/foundation/video.py`, its `ANCHORS` row in `tests/test_package_paths.py`, and load tests in
  `tests/test_video.py`: `test_video_recipe_*`, keyed `a-tracked-recipe-loads` and `a-wrong-key-is-refused`.
  Verify: `uv run pytest tests/test_video.py -k recipe` passes.
- [x] 1.3 Add a `video.py` row to both tables of `isekai/foundation/README.md`, then run
  `uv run python -m tools.derive_imported_by`. Verify: `uv run pytest tests/test_docs.py` passes.
- [x] 1.4 Add `VIDEO_PINNED` to `tests/test_flow.py`; `test_video_pinned_*`, keyed `a-changed-file-fails-the-pin`, and
  `test_video_changelog_*`, keyed `the-digest-is-recorded`. The latter needs this phase's changelog entry to name it.
  Verify: `uv run pytest tests/test_flow.py -k video_pinned` passes.
- [x] 1.5 Write `config/video_models.json`, **The model list** of [brief](brief.md), and `tools/derive_video_models.py`
  in `derive_placement`'s shape, importing nothing of `isekai`; add it to `DERIVERS` of `tests/test_derivation.py`.
  Verify: `git grep -n "derive_video_models" -- tests/test_derivation.py` prints a line.
- [x] 1.6 Add `test_video_manifest_*` to `tests/test_video.py`, keyed `video:models:*`: the graph's files against both
  manifests (`graph_model_files`, `undeclared_files`), and `derive()` with `published_digest` replaced.
  Verify: `uv run pytest tests/test_video.py -k video_manifest` passes.
- [x] 1.7 Add to the `drift` recipe of `Makefile`, after `tools.derive_placement`, the line below, tab-indented as its
  neighbours; `gate` is unchanged.
  ```diff
  + uv run python -m tools.derive_video_models
  ```
  Verify: `grep -c "tools.derive_video_models" Makefile` prints `1`.
- [x] 1.8 Leave the image's manifest and record as they are.
  Verify: `git diff --exit-code main -- config/models.json config/image.json` exits `0`.

## 2 — a video's file names, its record and the run view that knows them

- [x] 2.1 Add to `isekai/foundation/layout.py` the names of [The files](design.md#the-files-and-the-record), all but
  `delete_videos`, re-exported by `isekai/foundation/run.py`; `test_video_files_*`, one keyed
  `video:files:a-video-is-no-render`. Verify: `uv run pytest tests/test_video.py -k video_files` passes.
- [x] 2.2 Add `VideoOutcome`, `VideoRecord` and `VIDEO_FILE` to `isekai/foundation/artifacts.py`, and `publish` to
  `isekai/pipeline/video.py`; `test_video_number_*`, keyed `video:files:a-number-is-never-taken-twice`.
  Verify: `uv run pytest tests/test_video.py -k number` passes.
- [x] 2.3 Add a `video` kind to `KINDS` of `tests/test_artifact_bytes.py`, writing through `publish`, with its golden
  `tests/golden/video.json`. Verify: `uv run pytest tests/test_artifact_bytes.py` passes.
- [x] 2.4 Add `is_video_file` to `unread` of `isekai/interface/run_view.py` and its docstring; in
  `tests/test_run_view.py` add `test_show_reads_a_videos_files`, keyed `video:files:show-reads-a-videos-files`.
  Verify: `uv run pytest tests/test_run_view.py -k videos_files` passes.
- [x] 2.5 Add a `video.py` row to both tables of `isekai/pipeline/README.md`, then run
  `uv run python -m tools.derive_imported_by`. Verify: `uv run pytest tests/test_docs.py` passes.

## 3 — `isekai video`: the request, its refusals and `--again`, free and local

- [x] 3.1 Add `request` of [The request](design.md#the-request) to `isekai/pipeline/video.py`; test it in
  `tests/test_video.py`, `test_video_request_*`, keyed `video:request:*` and `video:refusals:*`.
  Verify: `uv run pytest tests/test_video.py -k request` passes.
- [x] 3.2 Add `again` to `isekai/pipeline/video.py`; `test_video_again_*` in `tests/test_video.py`, keyed
  `video:again:*`. Verify: `uv run pytest tests/test_video.py -k again` passes.
- [x] 3.3 Move the `video` kind of `tests/test_artifact_bytes.py` onto `request`, imported as `request_video`, rewrite
  `tests/golden/video.json`, and have `held` hold its `source_sha256`.
  Verify: `git grep -n "request_video" -- tests/test_artifact_bytes.py` prints a line.
- [x] 3.4 Add `isekai/interface/verbs/videos.py` of [The verb](design.md#the-verb), its export in
  `isekai/interface/verbs/__init__.py`, and `ROWS` and the docstring of `isekai/interface/cli.py`.
  Verify: `uv run python -m isekai video --help` exits `0`.
- [x] 3.5 Add `video` to `EXPECTED_VERBS` and to `own` of `tests/test_pipeline_cli.py`.
  Verify: `uv run pytest tests/test_pipeline_cli.py -k "reachable or verbs_are"` passes.
- [x] 3.6 Test the verb through `dispatch` in `tests/test_video.py`, `test_video_verb_*`: the lines it prints and each
  refusal of its arguments. Verify: `uv run pytest tests/test_video.py -k verb` passes.
- [x] 3.7 Regenerate `tests/record/verbs.json` with `uv run python -m tests.record`, no other record changing.
  Verify: `uv run pytest tests/test_record.py` passes.
- [x] 3.8 Add `video` to the verbs line of `isekai/pipeline/README.md` and a `verbs/videos.py` row to
  `isekai/interface/README.md`; re-derive the tables. Verify: `uv run pytest tests/test_docs.py` passes.

## 4 — the delete: a video alone, and every video of a render or an edit that goes

- [x] 4.1 Add `delete_videos` to `isekai/foundation/layout.py` and `isekai/foundation/run.py`, and `discard_video` and
  `delete_video` to `isekai/foundation/discard.py`; `test_video_discard_*`, keyed `video:discard:a-video-alone`.
  Verify: `uv run pytest tests/test_video.py -k discard` passes.
- [x] 4.2 Have `discard_render`, `discard_edit` and `delete_edit` of `isekai/foundation/discard.py` take videos, as
  [The delete](design.md#the-delete) states; `test_video_discard_takes_*`, keyed to the other `video:discard:*`.
  Verify: `uv run pytest tests/test_video.py -k discard_takes` passes.
- [x] 4.3 Have `run_discard` of `isekai/interface/verbs/drafts.py` take a video's path, its help texts saying so;
  `test_discard_of_a_videos_path_*` in `tests/test_pipeline_cli.py`, keyed `cli:discard:a-videos-path-discards-the-video`.
  Verify: `uv run pytest tests/test_pipeline_cli.py -k videos_path` passes.
- [x] 4.4 Extend `test_discard_of_a_path_naming_no_render_is_refused` to the video's form; name `discard_video` in the
  `discard.py` row of `isekai/foundation/README.md`, and re-derive the tables.
  Verify: `uv run pytest tests/test_pipeline_cli.py tests/test_docs.py` passes.

## 5 — the documents: the decision, the modules, how to make a video

- [ ] 5.1 Add D78 to `docs/decisions.md`, under *Stages and verbs*: a video is requested free with `isekai video`, kept
  beside its render and deleted with it, made by `0206`.
  Verify: `git grep -n "isekai video" -- docs/decisions.md` prints a line.
- [ ] 5.2 Say in `docs/data-flow.md` how to make a video with `isekai video`: request, `--again`, discard, its files,
  and that it waits for a video session. Verify: `git grep -n "isekai video" -- docs/data-flow.md` prints a line.
- [ ] 5.3 Add *The video's pieces* to `docs/modules.md`, naming `foundation/video.py` and `pipeline/video.py`.
  Verify: `git grep -n "pipeline/video.py" -- docs/modules.md` prints a line.
- [ ] 5.4 Add to `README.md` a short section on a video of a render, and `videos/loop-wan/` and the video's manifest
  to its layout. Verify: `git grep -n "videos/loop-wan" -- README.md` prints a line.
- [ ] 5.5 Add to `docs/pins.md` the video's manifest `video_models`, its deriver and the recipe's pin.
  Verify: `git grep -n "video_models" -- docs/pins.md` prints a line.
- [ ] 5.6 Name in *Known breaks* of *State*, in `docs/principles.md`, the record `--again` rewrites and `discard_video`.
  Verify: `git grep -n "discard_video" -- docs/principles.md` prints a line.
