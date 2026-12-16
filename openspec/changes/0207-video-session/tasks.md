# Video session — tasks

From the codec to the documents; [design](design.md) says how each part is built. Nothing here rents a GPU.

## Progress

- [ ] 1 — `ffmpeg` checked, read and written; the colour match and the loop's blend · hard
- [ ] 2 — `video/gpunit.toml`, a session on it, and the models landed over SSH · hard
- [ ] 3 — one video made: the still scaled, the graph run, the clip kept raw, then finished or failed · hard
- [ ] 4 — `render --videos`: the free pass, the quote, the limit, the records, the steps, `--without`, the guards on a delete · hard
- [ ] 5 — the documents: D26, D27 and D36 amended, the threat model, the operator's pages · moderate

## 1 — `ffmpeg` checked, read and written; the colour match and the loop's blend

- [ ] 1.1 Add `isekai/shared/finish.py` per [the codec](design.md#the-codec-and-the-finish), and `tests/test_video_finish.py`,
  new, binding the `video:finish:*` keys on small arrays. Verify: `uv run pytest tests/test_video_finish.py` passes.
- [ ] 1.2 Add `isekai/boundary/ffmpeg.py`, `Codec` and `Ffmpeg`; bind the `video:ffmpeg:*` keys as `test_ffmpeg_*`, with a
  fake `run` and `which`. Verify: `uv run pytest tests/test_video_finish.py -k ffmpeg` passes.
- [ ] 1.3 Add each new module's row to `isekai/shared/README.md`, `isekai/boundary/README.md` and `isekai/README.md`, and
  run `uv run python -m tools.derive_imported_by`. Verify: `uv run pytest tests/test_docs.py` passes.

## 2 — `video/gpunit.toml`, a session on it, and the models landed over SSH

- [ ] 2.1 Write `video/gpunit.toml` per [the pod](design.md#the-pod-and-the-models). New `tests/test_video_session.py` binds
  `the-spec-states-the-pod`, `the-ceiling-ends-inside-the-window`, the pinned digest as `test_spec_*`. Verify: `uv run pytest tests/test_video_session.py -k spec` passes.
- [ ] 2.2 Add `land_models`, `LAND_SCRIPT`, `Seams.codec`, `ssh_run`, `retry_s` to `isekai/boundary/gpu.py`; `test_models_*` bind
  `a-failed-try-is-tried-again`, hold the lines and `Dockerfile` paths. Verify: `uv run pytest tests/test_video_session.py -k models` passes.
- [ ] 2.3 Extract `in_runs` and `in_pod` in `isekai/interface/render.py` ([D16](design.md#d16)); update `tests/test_ratchets.py`.
  Verify: `git grep -n "in_pod" isekai/interface/render.py` prints a line; `uv run pytest tests/test_render.py tests/test_ratchets.py` passes.
- [ ] 2.4 Add `isekai/interface/video_session.py` with `VIDEO_PORT` and `video_pod`, landing before the body; bind
  `the-manifest-is-landed-first` as `test_the_manifest_is_landed_first`, `three-failures-end-the-session` as `test_three_failed_landings`.
  Verify: `uv run pytest tests/test_video_session.py -k "landed_first or three_failed"` passes.
- [ ] 2.5 Add the rows to `isekai/interface/README.md` and `isekai/README.md`, and rerun
  `uv run python -m tools.derive_imported_by`. Verify: `uv run pytest tests/test_docs.py` passes.

## 3 — one video made: the still scaled, the graph run, the clip kept raw, then finished or failed

- [ ] 3.1 Add `Video`, `videos_of(runs)` and `source_of` to `isekai/pipeline/video.py`, per [the session](design.md#the-session),
  tested as `test_found_*`. Verify: `uv run pytest tests/test_video_session.py -k found` passes.
- [ ] 3.2 Add `sample` and `keep` there, per [making](design.md#making-a-video); bind
  `the-raw-clip-is-written-first` as `test_raw_*`, one holding the atomic write. Verify: `uv run pytest tests/test_video_session.py -k raw` passes.
- [ ] 3.3 Add `finish` and `fail` there, and correct the docstring; bind `a-video-is-made` as `test_a_video_is_made`, and test the
  refusal of too few frames as `test_few_frames_are_refused`. Verify: `uv run pytest tests/test_video_session.py -k "is_made or few_frames"` passes.
- [ ] 3.4 Add `make_videos` to `isekai/interface/video_session.py`, `video_pod`'s body; bind `a-fault-on-the-mac-keeps-the-clip`, `a-failed-video-records-why`,
  `a-silent-endpoint-ends-the-session` as `test_a_fault_*`, `test_a_failed_*`. Verify: `uv run pytest tests/test_video_session.py -k "test_a_fault or test_a_failed"` passes.
- [ ] 3.5 Update `isekai/pipeline/README.md`'s `video.py` row, and rerun `uv run python -m tools.derive_imported_by`.
  Verify: `uv run pytest tests/test_docs.py` passes.

## 4 — `render --videos`: the free pass, the quote, the limit, the records, the steps, `--without`, the guards on a delete

- [ ] 4.1 [The limit](design.md#the-limit-and-the-price): `config/render.json`, `isekai/interface/plan.py`, `_limit` in `render.py`,
  `TIMING` in `tests/test_render.py`; tests `test_estimate_*`. Verify: `uv run pytest tests/test_video_session.py -k estimate` passes.
- [ ] 4.2 `--videos` (`isekai/interface/verbs/session.py`, `isekai/interface/requests.py`, `isekai/interface/cli.py`), checks, free finish; `video_hold` in `isekai/foundation/library.py`, `VIDEO_SESSIONS` added to `isekai/foundation/artifacts.py` ([D23](design.md#d23)).
  `test_free_pass_*` bind `a-left-clip-is-finished-free`, `a-failed-free-finish-rents-nothing`, `a-stale-record-refuses`, `a-wrong-argument-is-refused`, `nothing-queued-rents-nothing`, `a-failed-video-is-not-taken`, `a-busy-port-is-refused`.
  Verify: `uv run pytest tests/test_video_session.py -k free_pass` passes.
- [ ] 4.3 The rented half in `video_session.py`; `test_rented_*` bind the `video:limit:*`, `video:record:*` keys, `queued-videos-alone`,
  `without-takes-a-video-out` and `every-exit-closes-the-session`. Verify: `uv run pytest tests/test_video_session.py -k rented` passes.
- [ ] 4.4 Regenerate `tests/record/verbs.json` with `uv run python -m tests.record`. Verify: `uv run pytest tests/test_record.py` passes.
- [ ] 4.5 [The guards](design.md#the-guards): `isekai/foundation/library.py`, `isekai/foundation/discard.py`, `isekai/interface/verbs/drafts.py`,
  `isekai/interface/verbs/runner.py`; `test_held_*`, the free finish's hold among them. Verify: `uv run pytest tests/test_video_session.py -k held` passes.
- [ ] 4.6 Guard `isekai/interface/ui/surface.py`, `isekai/interface/ui/routes/images.py`, `isekai/interface/ui/routes/reviewing.py`; bind the app key as
  `test_the_app_refuses_beside_a_video_session` in `tests/test_ui_api.py`. Verify: `uv run pytest tests/test_ui_api.py -k video_session` passes.
- [ ] 4.7 Say the new functions and `--videos` in `isekai/foundation/README.md` and `isekai/interface/README.md`, and
  rerun `uv run python -m tools.derive_imported_by`. Verify: `uv run pytest tests/test_docs.py` passes.

## 5 — the documents: D26, D27 and D36 amended, the threat model, the operator's pages

- [ ] 5.1 Amend [D23](../../../docs/decisions.md#d23--system-dependencies-refuse-rather-than-being-assumed), D26, D27, D36, D74 and D78 in `docs/decisions.md` for `render --videos`, per
  [the documents](design.md#the-documents). Verify: `git grep -n "render --videos" -- docs/decisions.md` prints a line.
- [ ] 5.2 Add `render --videos`, its pod, the SSH fetch and `ffmpeg` to `THREAT_MODEL.md`.
  Verify: `git grep -n "render --videos" -- THREAT_MODEL.md` prints a line.
- [ ] 5.3 Add the video pod's guardrails to `AGENTS.md`, naming `gpunit-isekai-video`.
  Verify: `git grep -n "gpunit-isekai-video" -- AGENTS.md` prints a line.
- [ ] 5.4 Say how to make videos in `README.md`: `brew install ffmpeg`, the volume from `video/`, the session, `volume down`.
  Verify: `git grep -n "install ffmpeg" -- README.md` prints a line.
- [ ] 5.5 Name `video/gpunit.toml`'s digest in `docs/pins.md`, and `render --videos` in `docs/data-flow.md`.
  Verify: `git grep -n "video/gpunit.toml" -- docs/pins.md` prints a line; `git grep -n "render --videos" -- docs/data-flow.md` prints a line.
- [ ] 5.6 Name `video_session.py` in `docs/modules.md`, and in `docs/principles.md` as the record rewrite it is.
  Verify: `git grep -n "video_session.py" -- docs/modules.md` prints a line; `git grep -n "video_session.py" -- docs/principles.md` prints a line.
