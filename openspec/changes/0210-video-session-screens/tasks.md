# Video session screens — tasks

The progress lines first, then the job, the dialog, the drawer, the shell, billing and the documents.

## Progress

- [x] 1 — `render --videos --progress json`: a `models` step and each made video's number · moderate
- [x] 2 — the video job slot: the CLI's child, the video volume from `video/`, Stop · hard
- [x] 3 — the video quote and ③ the video dialog: rows, tiles with captions, take-out, the estimate, the price, the volume line · hard
- [ ] 4 — ④ the video session in the drawer, the switch when both run, Stop, done and failed · hard
- [ ] 5 — the shell: two clocks, the JobStrip's video item, the Hub bar's video group · moderate
- [ ] 6 — billing: the video pod and the video volume read from `video/.gpunit/`, the alert, the quiet item, the band, each holding the video slot · moderate
- [ ] 7 — the documents: J10's session part in `ui/design/spec.md`, rule 1.6's three slots, D36 in the app, the operator's pages · moderate

## 1 — `render --videos --progress json`: a `models` step and each made video's number

- [x] 1.1 `isekai/interface/progress.py`, per [the lines](design.md#the-lines): `StepName` gains `models`; `ImageLine` gains
  `NotRequired` `video` and `message`, its `state` `done` or `failed`; `Steps.image` prints `video`; add `unmade` to `Steps`.
  Verify: `git grep -q "unmade" -- isekai/interface/progress.py` exits `0`.
- [x] 1.2 `tests/test_progress.py`: `STEP_CASES` gains the `models` states `starting`, `done` and `failed`;
  `test_each_sample_line_is_the_shape_it_declares` holds an image line's keys as it holds an item line's.
  Verify: `uv run pytest tests/test_progress.py` exits `0`.
- [x] 1.3 `isekai/interface/video_session.py`: `_made` names `video`; `video_pod` and its docstring per [D17](design.md#d17);
  `make_videos` calls `unmade` in `not_sampled`, before `answered`, and where a finish fails ([D18](design.md#d18)).
  Verify: `git grep -q "unmade" -- isekai/interface/video_session.py` exits `0`.
- [x] 1.4 `tests/test_video_session.py`: `_made_line` names `video`; `test_the_manifest_is_landed_first`,
  `test_three_failed_landings` and every other exact `steps` of a video record gain `models`.
  Verify: `uv run pytest tests/test_video_session.py` exits `0`.
- [x] 1.5 Add there `test_progress_names_the_models_and_each_video` (`video:record:progress-is-reported`) and
  `test_progress_reports_a_video_left_unmade` (`video:record:an-unmade-video-is-reported`).
  Verify: `uv run pytest tests/test_video_session.py -k progress` exits `0`.

## 2 — the video job slot: the CLI's child, the video volume from `video/`, Stop

- [x] 2.1 `isekai/boundary/gpu.py`: `run_gpunit` takes `folder`, default the repository, its `.env` unchanged; add
  `VIDEO_PROJECT` and `video_volume()` ([D21](design.md#d21)). `video_session.VIDEO` reads `VIDEO_PROJECT`.
  Verify: `git grep -q "video_volume" -- isekai/boundary/gpu.py` exits `0`.
- [x] 2.2 `isekai/interface/wiring.py`: `Wiring.video_volume`. Give a double in `tests/stages.py`, `tests/e2e/wiring.py`,
  `tests/test_ui_api.py`, `tests/test_ui_placement.py`, `tests/test_ui_propose.py`, `tests/test_ui_tattoo.py`, `tests/test_propose.py`.
  Verify: `git grep -q "video_volume" -- tests/stages.py` exits `0`.
- [x] 2.3 New `isekai/interface/ui/session_job.py` ([D22](design.md#d22)): move `RenderCommand`, `render_command`, `refusal` and
  `VOLUME_DOWN` from `jobs.py`, which imports them; add `video_command`, `VIDEO_VOLUME_DOWN` and the line-to-video reading.
  Verify: `grep -q "video_command" isekai/interface/ui/session_job.py` exits `0`.
- [x] 2.4 New `isekai/interface/ui/shapes_video.py` with `SessionVideo`; `shapes.JobSession` gains `videos` and `since`
  ([the shapes](design.md#the-shapes)).
  Verify: `grep -q "SessionVideo" isekai/interface/ui/shapes_video.py` exits `0`.
- [x] 2.5 `tools/derive_wire.py` writes each class of `shapes_video.py`, `SessionVideo` first, to `ui/src/wireVideo.ts`,
  and `wire.ts` imports what it names; cover both in `tests/test_derive_wire.py`; run `uv run python -m tools.derive_wire`.
  Verify: `grep -q "SessionVideo" ui/src/wireVideo.ts` exits `0`.
- [x] 2.6 `ui/jobs.py`: `Kind` gains `video`, `Jobs` `video_volume`, `raise_video_volume`, `video` and `Jobs.video`, one loop
  for both rented kinds; `filming` of `ui/surface.py` reads it ([D19](design.md#d19)); run `uv run python -m tools.derive_wire`.
  Verify: `git grep -q "raise_video_volume" -- isekai/interface/ui/jobs.py` exits `0`.
- [x] 2.7 `Jobs.shutdown` waits for both rented kinds and names each unclosed volume's `volume down`;
  `ui/routes/rendering.py`'s `post_stop` refusal names `video`; `ui/app.py` passes `wired.video_volume`.
  Verify: `git grep -q "video_volume" -- isekai/interface/ui/app.py` exits `0`.
- [x] 2.8 `ui/src/types.ts` exports `SessionVideo`; `stores/live.ts`, `stores/live.test.ts` and
  `composables/useReviewActions.test.ts` hold `video: null`; so does the frame `tests/e2e/test_import.py` mocks.
  Verify: `uv run python -m tools.typecheck_ui` exits `0`.
- [x] 2.9 `tests/test_ui_jobs.py`: its snapshot asserts and `make_jobs` take the third slot; add `test_video_job_…` tests
  for every `ui:video-job:` scenario.
  Verify: `uv run pytest tests/test_ui_jobs.py -k video_job` exits `0`.
- [x] 2.10 Keep each `find` of `tests/mutants.json` that quotes `jobs.py` occurring once there, editing the entry where
  its lines move or change.
  Verify: `uv run python -c "import tools.mutate as m, pathlib as p; m.load_edits(p.Path('.'), 'tests/mutants.json')"` exits `0`.
- [x] 2.11 Add `ui/session_job.py` and `ui/shapes_video.py` rows to `isekai/interface/README.md`; run
  `uv run python -m tools.derive_imported_by`.
  Verify: `git grep -q "ui/session_job.py" -- isekai/interface/README.md` exits `0`.

## 3 — the video quote and ③ the video dialog

- [x] 3.1 `isekai/interface/video_session.py`: add `priced`, which `_rented` uses, and `quoted_videos`, which runs the
  verb's codec and port checks, `_found` and `priced` ([D20](design.md#d20)).
  Verify: `git grep -q "quoted_videos" -- isekai/interface/video_session.py` exits `0`.
- [x] 3.2 `ui/shapes_video.py` gains `VideoRow`, `VideoQuote`, `VideoEstimate`, `VideoPrice` and `VideoRunOffer`
  ([the shapes](design.md#the-shapes)); run `uv run python -m tools.derive_wire`.
  Verify: `git grep -q "VideoQuote" -- ui/src/wireVideo.ts` exits `0`.
- [x] 3.3 New `isekai/interface/ui/routes/video_sessions.py`: `VideoSessionRoutes` with those routes, disabled and
  refused as `ui:video-quote:` says; `ui/app.py` mounts it and lists them in its docstring.
  Verify: `grep -q "VideoSessionRoutes" isekai/interface/ui/routes/video_sessions.py` exits `0`.
- [x] 3.4 `tests/test_ui_api.py`: `test_video_quote_…` tests for `ui:video-quote:` `the-quote-is-the-verbs`,
  `a-video-taken-out-is-not-quoted`, `a-refused-video-disables` and `a-changed-quote-is-refused`.
  Verify: `uv run pytest tests/test_ui_api.py -k video_quote` exits `0`.
- [x] 3.5 New `ui/src/videoSessionApi.ts` (offer, `quoteVideos`, start), over the request helpers `ui/src/api.ts` then
  exports; new `ui/src/videoSession.ts` for the dialog's ticks, take-outs and confirmation.
  Verify: `grep -q "quoteVideos" ui/src/videoSessionApi.ts` exits `0`.
- [x] 3.6 New `ui/src/components/VideoDialog.vue`: 720 px, `Make N video(s)`, a row per collection, `all removed`, 96×128
  tiles with `×` and caption, estimate, price, *Keep the volume open*, `⌘↵`, `h j k l`, `⌫`, `esc`; `css/dialogs.css`.
  Verify: `grep -q "all removed" ui/src/components/VideoDialog.vue ui/src/videoSession.ts` exits `0`.
- [x] 3.7 `ui/src/stores/collection.ts` holds the video offer and dialog; new `ui/src/composables/useHubVideo.ts` declares
  `⇧V` `make videos` and closes the dialog on leaving; `views/Hub.vue`, near its cap, calls it and shows `VideoDialog`.
  Verify: `grep -q "make videos" ui/src/composables/useHubVideo.ts` exits `0`.
- [x] 3.8 New `ui/src/components/VideoDialog.test.ts` (`the-dialog-confirms-what-it-shows`,
  `an-emptied-row-reads-all-removed`) and, in `stores/collection.test.ts`, `the-dialog-opens-over-queued-videos`.
  Verify: `uv run python -m tools.test_ui ui/src/components/VideoDialog.test.ts` exits `0`.
- [x] 3.9 Name `video_sessions.py` in `isekai/interface/README.md`'s `ui/routes/` row; run
  `uv run python -m tools.derive_imported_by`.
  Verify: `git grep -q "video_sessions" -- isekai/interface/README.md` exits `0`.
- [x] 3.10 `ui/shapes.py`: `ANSWERS` names `video-offer` and `videos/quote`, `UNRECORDED` `videos/session`; in `tests/record.py`
  `CALLS` and `CHILD_ROUTES` take them alike; `tests/e2e/wiring.py`'s `SESSION` takes a codec double; run `uv run python -m tests.record`.
  Verify: `uv run pytest tests/test_record.py tests/test_ui_shapes.py` exits `0`.

## 4 — ④ the video session in the drawer

- [ ] 4.1 `ui/src/stores/drawer.ts`: the kind shown, `render` or `video`; `⌃;` opens on the kind shown last, else started
  last ([D24](design.md#d24)); a started video session opens on its kind.
  Verify: `git grep -q "video" -- ui/src/stores/drawer.ts` exits `0`.
- [ ] 4.2 New `ui/src/components/VideoDrawer.vue` as *A video session opens in the drawer* says, a stopped one's rest
  `queued again`; its logic in `videoSession.ts`, the player `VideoPlayer.vue`; styles in `css/session.css`.
  Verify: `grep -q "queued again" ui/src/components/VideoDrawer.vue ui/src/videoSession.ts` exits `0`.
- [ ] 4.3 New `ui/src/components/DrawerSwitch.vue`, in the head of `VideoDrawer.vue` and `SessionDrawer.vue` when both
  run, on `⇧G` and `⇧V`.
  Verify: `git grep -q "DrawerSwitch" -- ui/src/components/SessionDrawer.vue` exits `0`.
- [ ] 4.4 `ui/src/App.vue` shows `VideoDrawer` or `SessionDrawer` by the kind held, its label `the session drawer`;
  `VideoDialog.vue` opens it on confirm.
  Verify: `git grep -q "VideoDrawer" -- ui/src/App.vue` exits `0`.
- [ ] 4.5 New `ui/src/components/VideoDrawer.test.ts` for the `ui:video-drawer:` scenarios but
  `the-drawer-opens-on-the-last-shown`, which goes in `ui/src/stores/drawer.test.ts`.
  Verify: `uv run python -m tools.test_ui ui/src/components/VideoDrawer.test.ts` exits `0`.

## 5 — the shell: two clocks, the JobStrip's video item, the Hub bar's video group

- [ ] 5.1 `ui/src/stores/live.ts`: the running sessions' clocks, and the video job's strip totals
  (`video n of m · models · elapsed of ≤limit`) and idle receipt, `1 failed` included.
  Verify: `git grep -q "models" -- ui/src/stores/live.ts` exits `0`.
- [ ] 5.2 `ui/src/App.vue`: a clock per running session, the video one `data-filming`, and a strip item for the video
  job, an absent slot skipped.
  Verify: `git grep -q "data-filming" -- ui/src/App.vue` exits `0`.
- [ ] 5.3 New `ui/src/components/VideoGroup.vue` in a slot of `RenderBar.vue`, its progress line and one *Session* button;
  `Hub.vue` shows the bar for videos alone, its logic in `useHubVideo.ts`; the accent as *The shell shows both sessions* says.
  Verify: `git grep -q "VideoGroup" -- ui/src/views/Hub.vue` exits `0`.
- [ ] 5.4 New `ui/src/components/VideoGroup.test.ts` (`the-bar-holds-a-video-group`); `stores/live.test.ts` covers
  `each-running-session-has-a-clock` and `the-strip-reads-the-video-job`.
  Verify: `uv run python -m tools.test_ui ui/src/components/VideoGroup.test.ts` exits `0`.

## 6 — billing: the video pod and the video volume

- [ ] 6.1 `ui/billing.py` per [D23](design.md#d23), with `raise_video_volume`, wired by `ui/app.py`; `Billing` of `ui/shapes.py`
  gains `video`; run `uv run python -m tools.derive_wire` and `uv run python -m tests.record` (`tests/record/routes.json`).
  Verify: `git grep -q "raise_video_volume" -- isekai/interface/ui/billing.py` exits `0`.
- [ ] 6.2 `ui/routes/video_sessions.py` reads `billing.state()` and disables on the video pod alert and volume band, each
  with its sentence; `ui/routes/rendering.py` keeps reading the image project alone.
  Verify: `git grep -q "billing.state" -- isekai/interface/ui/routes/video_sessions.py` exits `0`.
- [ ] 6.3 The page reads both projects, each apart ([D23](design.md#d23)): `stores/live.ts`'s `alerting` and `billingState`,
  `App.vue`'s band (`gpunit-isekai-video`) and quiet item, `views/Billing.vue`'s `video/` commands, both drawers' quiet line.
  Verify: `git grep -q "gpunit-isekai-video" -- ui/src/App.vue` exits `0`.
- [ ] 6.4 `tests/test_ui_billing.py`: its exact states gain `video`; add `a-video-volume-is-quiet-then-banded`.
  `tests/test_ui_jobs.py`'s `make_jobs` takes `raise_video_volume`; `tests/e2e/test_import.py`'s frame gains `video`.
  Verify: `uv run pytest tests/test_ui_billing.py tests/test_ui_jobs.py` exits `0`.
- [ ] 6.5 `tests/test_ui_api.py`: `test_billing_video_pod_holds_video_alone` (`ui:billing:a-video-pod-holds-video-alone`).
  Verify: `uv run pytest tests/test_ui_api.py -k billing_video` exits `0`.
- [ ] 6.6 `stores/live.test.ts` holds `video` in its states. `views/Billing.test.ts` does too, and mounts `Billing.vue` and
  `App.vue` for `ui:billing:the-shell-names-the-video-project` and `ui:billing:a-running-session-hides-no-other-alert`.
  Verify: `git grep -q "the-shell-names-the-video-project" -- ui/src/views/Billing.test.ts` exits `0`.

## 7 — the documents

- [ ] 7.1 `ui/design/spec.md`: rule 1.6 (`**Three job slots`, an alert holds what it names), 1.7, 1.8, the shell, J10's
  session part for *The app runs no video session*, the keys, the states, §8's *both job slots*, a versions row.
  Verify: `git grep -q -F "**Three job" -- ui/design/spec.md` exits `0`.
- [ ] 7.2 `docs/decisions.md`: [D4](../../../docs/decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children) names both
  confirmations as the acts that spend; D36 the app's video session as a child; D67 `ui/src/wireVideo.ts`.
  Verify: `git grep -q "wireVideo.ts" -- docs/decisions.md` exits `0`.
- [ ] 7.3 `THREAT_MODEL.md`'s entry point for `render --videos`: the app starts it in its video slot.
  Verify: `git grep -q "video slot" -- THREAT_MODEL.md` exits `0`.
- [ ] 7.4 `README.md`: a video session runs from the app too, and the video dialog's confirmation spends money.
  Verify: `git grep -q "video dialog" -- README.md` exits `0`.
- [ ] 7.5 `docs/data-flow.md`, `docs/modules.md` (naming `video_sessions.py`) and `isekai/interface/ui/README.md`: the
  `video` slot, the routes, billing over both projects; `interface/README.md`'s `ui/jobs.py` and `ui/billing.py` rows.
  Verify: `git grep -q "video_sessions.py" -- docs/modules.md` exits `0`.
