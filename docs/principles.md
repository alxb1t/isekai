# Principles

The general rules this system is built on. Each is the rule, why it holds, and what holds it: a test,
review, or *not yet* — with what will hold it.

## Words

- **Component** — a part of the system with a contract: the caption stage, the run directory, the review
  UI. Not a Vue component: the frontend's own components are pieces of the review UI.
- **Module** — a Python file.
- **Layer** — one directory of the package: `foundation`, `shared`, `boundary`, `pipeline`, `interface`.
- **Sub-system** — a set of components with one boundary of its own, such as evaluation.
- **Refusal** — an expected failure: the work is declined, with what went wrong and what to do next. The
  CLI prints it as `refused: …`. A crash is not a refusal; it is a defect.

## The product

### A person approves every sheet

**A person approves every sheet before it is rendered.** Approving is its own act and writes its own
file; saving a draft never approves it, so a sheet can be left half-edited. Nothing renders from a sheet
no person approved.

- **Why:** the review step is where output quality is decided. A render from an unapproved sheet is a
  different product, not a shortcut.
- **Held by:** `tests/test_review.py::test_a_draft_is_not_treated_as_complete`,
  `tests/test_generate.py::test_a_flow_with_no_approved_sheet_is_refused_naming_the_commands`,
  `tests/test_ui_api.py::test_a_stale_lower_draft_does_not_reopen_an_approved_input`.

## Composition

### A component is a contract

**A component is a facade with a contract: what it takes, what it produces — returned or written — and
how it fails. It has no effect outside that contract.**

It earns its place if something else could use it or replace it; otherwise it is internal to another
component. What it needs from outside — a model, the network, the GPU, randomness — is passed in, so
a test can pass a fake.

**In code, a component is one module, or one package whose `__init__.py` is its front door.** The front
door is the contract: other components import only it, and it assembles the package's own modules.

Everything else in the package is private — only the component's own tests reach inside. One module is
the default; a package earns its place when the contract needs more than one file. In `pipeline/`, a stage is the first segment under `isekai.pipeline` — one module, or one package. A package's modules import each other; no stage imports another, and a package's front door is as much another stage's as any of its modules is ([D55](decisions.md#d55--a-stage-may-be-a-package)).

- **Why:** a contract is what lets a part be tested alone and swapped without its callers noticing. A
  component that nothing could use or replace is indirection, not structure. The same rule holds at
  both scales: a front end composes components, and a front door composes its own modules.
- **Held by:** review. The suite passes fakes through those parameters — `FakeReader`,
  `FakeComfyClient`.
- **Known breaks:** a module global the suite patches is not a parameter, so two roots in one process
  means patching global state. Each module `PATCHED_MODULES` of `tests/test_ratchets.py` lists stays for
  one reason:
  - **a failure or a race a test injects:** `pipeline/edit.py`, `pipeline/generate.py`,
    `pipeline/importing.py`, `pipeline/review/records.py` and `pipeline/tattoos.py` — a write that fails, a rival
    that takes a name, a read held open;
  - **a recording spy:** `interface/ui/events.py`, `interface/ui/library.py` and `shared/ink.py` — a
    wrapper that counts a call or signals when it ran — and `shared/chain.py`'s `_kernel`;
  - **a constant:** `shared/chain.py`'s `CHUNK`, `interface/render.py`'s session id and timing, and
    `pipeline/importing.py`'s upload limit;
  - **the runs root:** `foundation/run.py`'s `RUNS_ROOT`, and `interface/cli.py`'s `RUNS_ROOT` and
    `wiring`, which a test points at a temporary library;
  - **the server's start:** `interface/ui/__init__.py`'s `serve`, which a test replaces with a recorder of
    its port;
  - **a runtime or an opener a test stands in for:** `evaluation/face.py`'s `_import`, and
    `boundary/wd14.py`'s `_require`, `import_module` and `open_session`;
  - **the Ollama safety net:** `boundary/ollama.py`'s `MODEL_RECORDS`, `_verified_build` and `OPENER`,
    which keep a test from reaching a daemon or a home directory;
  - **the frozen `boundary/provision.py`:** the image copies it, so its import-time tripwires and its
    recording spy are patched, not parameters.

### Only a front end composes

**Only a front end composes.** The CLI and the review UI are siblings, and each calls the stage
directly. The CLI builds the components through `wiring.py` and hands them to the review UI when its
`ui` verb starts it; the UI never imports the CLI, and runs a stage only as the CLI's own verb, a
child process — save the sheet a draft from another flow fills, through the sequence `draft --flow`
runs too ([D4](decisions.md#d4--the-ui-runs-stages-only-as-the-clis-children)).

**Composing is all a front end does** — a rule about the work itself, such as how a failure is
classified or what state a sheet is in, belongs to the component that owns that work.

- **Why:** logic in the wiring runs only on the path one front end takes, and nothing else can test it
  or reuse it.
- **Held by:** review.
- **Known breaks:** `interface/wiring.py`'s `load_vocabulary` classifies a failure — it turns a missing,
  undeclared or altered vocabulary into a refusal — which is the provisioning component's work.
  `interface/ui/routes/reviewing.py` and `interface/ui/routes/common.py` decide what makes a draft, an
  approved sheet, a caption or a tag list damaged, and which remedy each names — work that belongs to the review, caption and tagging stages that own
  those files. `once` of `interface/verbs/common.py` decides that a transient transport failure is not kept for
  the session — the render stage's rule. `interface/ui/library.py`'s `stage` ranks a run's stages and
  decides which damaged file marks a cell — the run directory's and the stages' work.
  `interface/plan.py`'s `short` decides what each approval lacks of its count and its `estimate`
  prices a session, which `interface/render.py`'s `quote` reaches; the review UI imports `short`, `quote` and `run_ids` —
  the render stage's work, shared between front ends. `interface/ui/library.py`'s `_origin` decides
  whether a version is a revision or a re-roll by its own comparison of fields rather than the review
  stage's `same_fields`. Its `paired` decides which older version a seed compares with, and
  `interface/ui/routes/reviewing.py`'s `_revision` decides which image a draft revises — the review stage's work,
  needing the rendered seeds the render stage lists, which the review stage may not import.
  `interface/ui/library.py`'s `stage` decides that an unapproved or damaged flow lacks no image, and
  `interface/ui/library.py`'s `_images` decides by the time each was written which image is a
  cell's newest — the render stage's work. `interface/cli.py`'s `_refuse_bad_source` decides that a flow
  is not its own source, the review stage's rule. `interface/wiring.py`'s `proposer_of` turns a placement
  model's digest mismatch into a refusal, as `load_vocabulary` does for the vocabulary.

### The code is layered

**The code is layered, and imports point only down:** `interface → pipeline → boundary → shared →
foundation`. A layer imports from itself and from the layers below it, never from above. Inside a
layer, modules may import each other, but never in a cycle.

Each layer has one role:

- **interface** — the front ends, the CLI and the review UI. They compose, and they serve and build
  themselves.
- **pipeline** — the stages.
- **boundary** — every way to a model, the GPU or the network: Ollama, the ComfyUI transport, the WD14
  session, the pose finder, the segmenter, the pod's start, downloads.
- **shared** — what the stages share: the vocabulary, the field map, image headers, and
  the placement's maths: the ink, the tattoo, the chain and the proposal's geometry.
- **foundation** — the run directory, the flow and the refusal, and what rides with them: the artifacts'
  contract, the edit registry, the video recipe registry, the caption config, the migration, the command text a refusal prints, the stage record, and the library's collection names and its session records' read side.

A layer's `__init__.py` holds only a docstring: a layer is a folder, not a front door. Evaluation is a
separate sub-system beside the code it measures: it may import isekai, and isekai never imports it.

- **Why:** a layer can be read, tested and changed knowing only what is below it. A cycle means neither
  side can be understood alone.
- **Held by:**
  - `tests/test_layers.py::test_every_import_points_down`
  - `tests/test_layers.py::test_nothing_in_the_package_imports_evaluation`
  - `tests/test_layers.py::test_no_stage_imports_another`
  - `tests/test_layers.py::test_no_import_cycle_inside_a_layer`
  - `tests/test_layers.py::test_a_layer_init_holds_only_a_docstring`
  - `tests/test_layers.py::test_a_subpackage_is_reached_only_through_its_front_door`

## Invocation

### A failure refuses one input, never the batch

**A failure refuses one input, never the batch, and never silently.** Every failure an operator can
cause is a named refusal; the batch collects them and reports them together at the end.

Nothing is guessed to avoid a refusal — a value that cannot be read or derived refuses its input
rather than defaulting. A traceback is a defect.

**Every failure is recorded in the run, with its kind.** A permanent one is never retried — it would
fail the same way. A transient one is retried up to the stage's budget, and a paid stage is never
retried on its own.

Deleting the record is how an operator tries again: no flag, no decay.

**Every refusal ends with a fix that works** — a command this build has, complete enough to paste, that
succeeds in the state the refusal leaves behind; or the file to delete, by its full path or by its path
in the run after the run's id.

- **Why:** one bad photograph must not cost the others their session, and on the metered stage that
  costs money. A failure reported mid-batch scrolls away before the batch ends. A default hides the
  failure inside the output. A retry that cannot succeed is waste, and on the paid stage it is spend. A
  fix that parses and does nothing sends the operator in a circle.
- **Held by:** `tests/test_run_directory.py::test_one_photographs_failure_does_not_cost_the_others_their_turn`,
  `tests/test_generate.py::test_one_batch_survives_a_bad_sheet_an_unreadable_header_and_a_photograph_past_the_bound`,
  `tests/test_run_directory.py::test_a_permanent_failure_is_refused_without_attempting_the_work`,
  `tests/test_run_directory.py::test_a_stage_at_its_budget_refuses_naming_the_photograph_and_the_record`,
  `tests/test_run_directory.py::test_a_stage_below_its_budget_is_allowed_to_attempt_again`,
  `tests/test_run_directory.py::test_a_deleted_record_is_never_overwritten`,
  `tests/test_run_directory.py::test_a_record_that_refuses_the_next_run_names_its_deletion`,
  `tests/test_resume.py::test_no_refusal_offers_a_command_this_build_does_not_have`,
  `tests/test_resume.py::test_every_command_a_refusal_prints_is_one_this_build_accepts` — these last
  check that a printed stage command parses and names a run, not that it succeeds.
- **Known breaks:** `pipeline/edit.py` records no failure for a failed sampling and keeps no retry
  budget. The request stays pending, so a later session samples it again, and the refusal names the
  discard.

### Free work first

**Nothing metered starts until all the free work of the batch has succeeded.** Everything a paid call
needs is checked and written locally, for every input, before any endpoint is acquired — so a mistake
costs nothing instead of a boot.

- **Why:** the GPU is the only thing here that costs money, and an error found after acquiring it has
  already been paid for.
- **Held by:** `tests/test_generate.py::test_a_malformed_approved_sheet_is_caught_before_anything_is_rented`,
  `tests/test_generate.py::test_assembly_contacts_no_endpoint_and_writes_an_artifact`.
- **Known breaks:** `interface/render.py`'s `_session` and `_rendered` are the free pass
  and the paid loop, each a wide function, and `_session` a long one. The two differ in their wiring,
  their flags, where the server sits in the argv and what a failure does: the free pass
  stops at the first, the paid loop goes on. One helper for both would save a row and
  put the argv's bytes at risk, and a queue of work appended after each paid line would
  reshape the loop.

## Configuration

### Configuration is declared, never computed, and declared once

**Configuration is declared, never computed, and declared once.** A flow's manifest declares everything
that can differ between flows — nodes by role, dials, prompts, models, whether it is tagged — and the
code finds nothing by searching or guessing.

What cannot differ between flows is a constant in code that says it is not a manifest key. A fact
written twice is written once, or a test holds the two copies equal. **A derived file is such a copy:
a test re-derives it and expects the same bytes.**

- **Why:** a manifest that computes nothing can be checked without running anything, so a broken flow
  fails the test suite instead of a paid boot. Two copies of one fact drift apart silently.
- **Held by:** `tests/test_flow.py::test_no_value_in_a_manifest_is_derived_at_load_time`,
  `tests/test_flow.py::test_a_manifest_missing_a_dial_its_own_roles_read_is_refused_naming_it`,
  `tests/test_flow.py::test_every_dial_a_tracked_flow_declares_is_one_of_its_roles_reads`,
  `tests/test_flow.py::test_every_model_a_flow_declares_carries_the_manifests_digest_for_it`,
  `tests/test_field_map.py::test_the_committed_table_re_derives_without_reading_the_gitignored_runs`,
  `tests/test_docs.py::test_every_imported_by_table_is_the_one_the_deriver_writes`,
  `tests/test_derive_wire.py::test_the_committed_wire_is_the_one_the_tool_writes`.
- **Known breaks:** the sampling options do not say they are not manifest keys. The field map's
  re-derivation skips in CI, which declares the vocabulary absent, and the derivers that fetch from the
  network run weekly in `drift.yml`, outside the gate.

### Everything that shapes an output is pinned

**Everything that shapes an output is pinned** — a fetched file by its digest, an authored one by git, a
dependency by its exact version, an image by its digest, a flow by equality with its recorded digest. A
moving tag is not a pin.

A flow never changes silently: a variant gets a new identifier and the two are compared, never
migrated; a replaced one is re-pinned with what moved recorded. Where a pin is not yet possible, the
gap is recorded with its trigger, and every artifact it shapes says `pinned: false`.

- **Why:** an unpinned input can change between two runs of the same flow, and then no record can
  explain why their outputs differ.
- **Held by:** `tests/test_flow.py::test_every_model_a_flow_declares_carries_the_manifests_digest_for_it`,
  `tests/test_vocabulary_manifest.py::test_a_label_index_and_a_model_at_two_revisions_fail_the_check`,
  `tests/test_flow.py::test_every_tracked_flow_matches_its_committed_digest`,
  `tests/test_flow.py::test_a_re_pin_leaves_a_record_a_later_reader_can_find`,
  `tests/test_infra.py::test_every_git_clone_in_the_image_is_pinned_to_a_commit`,
  `tests/test_infra.py::test_the_base_and_the_build_tool_are_named_by_digest`,
  `tests/test_infra.py::test_the_environment_is_installed_from_the_committed_lock`,
  `tests/test_infra.py::test_the_session_boots_the_digest_the_image_config_pins`,
  `tests/test_caption.py::test_a_model_built_from_other_files_refuses_naming_both_digests`, and the
  gate's first command, which installs the Python dependencies from the lock file. Review holds the CI
  actions, pinned by commit.
- **Not yet held** for the image's system packages, which `apt-get` installs at build time with no
  version named, and for the edit's checkpoint and ControlNet, which `edits/tattoo-wai/edit.json` names by
  file name with no digest, as a flow pins each.
- **How:** [pins](pins.md) — where each pin is declared, when it is checked, and how it is moved.

### Hold a guarantee by construction, not by a filter

**Hold a guarantee by construction, not by a filter.** Prefer a source whose every output is already
valid — a tagger whose labels are the vocabulary — and a table over a model where the mapping is stable.
Where a model's output still needs narrowing, its answer is stored as it came and a later stage narrows
it: nothing is filtered on the way into storage.

- **Why:** a filter only catches what it anticipates, while a source that cannot produce an invalid
  value never needs one. A raw record is what lets the next source be measured against this one.
- **Held by:** `tests/test_tagging.py::test_every_tag_is_stored_exactly_as_it_came_including_the_unusable`,
  `tests/test_sheet_stage.py::test_the_stage_reads_the_tag_list_and_never_opens_the_caption`.

## State

### The run directory is the only channel between stages, and a run's only state

**A stage never imports or calls another; it reads the files it needs and writes its own.** The run
directory's contract names where every file lives and declares what every file holds, each kind with its
own version — stages depend on that contract, never on each other. What is done and what failed is read
from filenames, never from a status file.

**Every file in it is written whole, numbered, and never changed** — a draft is the one file edited in
place, and an edit's request record is the one completed in place, by its sampling. A stage whose file already exists does nothing unless asked for a new version.

- **Why:** stages can run days apart, be tested alone and resume from disk. A failure in one cannot
  reach into another. A human's correction survives beside the machine's draft, so the two can be
  compared.
- **Held by:**
  - `tests/test_run_directory.py::test_deciding_approval_reads_no_file`
  - `tests/test_run_directory.py::test_a_failed_rename_leaves_neither_the_artifact_nor_its_temporary`
  - `tests/test_review.py::test_an_approved_artifact_is_never_overwritten`
  - `tests/test_resume.py::test_without_the_flag_no_next_version_appears_for_any_stage`
  - `tests/test_layers.py::test_no_stage_imports_another`
  - `tests/test_artifact_bytes.py::test_each_kind_is_written_byte_for_byte`
  - `tests/test_artifact_bytes.py::test_only_the_contract_writes_a_run_file`
  - `tests/test_review.py::test_approving_an_approved_flow_writes_nothing`
- **Known breaks:** `isekai/pipeline/video.py`'s `again` rewrites a failed video's record in place, queued once more.
  The session of `isekai/interface/video_session.py` rewrites a video's record in place too, through that module:
  what shaped the clip as the raw file lands, then `made`, or `failed` with its reason.
  `isekai/foundation/discard.py`'s `discard_render` deletes a render's image, record and every edit and video of its
  seed, and the outputs group it leaves empty or holding failure records alone, those with it, when the operator
  discards that render: a render, its edits and its videos are likenesses, so they leave the run rather than being
  hidden. Its `discard_edit` deletes an edit and every edit made from it, with their records and videos. Its
  `discard_video` deletes one video's files. Its `withdraw` deletes the prompts, failure records and render groups of
  failure records alone the generate stage wrote, numbered for each approval it deletes, and, once the flow holds no
  approval, the sheets the sheet stage wrote, the flow's emptied `outputs/`, and the flow's own caption and tag lists
  from before D17, each kind where `photo/` holds it.

### Every artifact records what shaped it

**Every artifact records everything that shaped it** — the models, the prompt, the tables, the dials,
the flow — by digest where one exists, and the version of the file it came from, so any output can be
walked back to its photograph. What is not pinned says so, and nothing unpinned may look pinned.

- **Why:** an output that cannot be traced to its inputs cannot be compared with another or re-run.
- **Held by:** `tests/test_run_directory.py::test_the_link_between_stages_is_the_producer_record`,
  `tests/test_run_directory.py::test_an_unpinnable_producer_says_so_rather_than_claiming_a_pin`,
  `tests/test_run_directory.py::test_a_producer_names_the_upstream_version_it_came_from`,
  `tests/test_generate.py::test_the_provenance_records_the_flow_the_seed_the_version_and_the_graph`,
  `tests/test_generate.py::test_a_prompt_and_a_render_record_the_flow_digest_and_the_sheet`,
  `tests/test_generate.py::test_a_render_on_a_pinned_pod_records_its_image_and_runtime`,
  `tests/test_caption.py::test_the_caption_records_the_options_the_reader_sent`,
  `tests/test_tagging.py::test_the_hosted_tagger_records_its_options_and_the_local_its_floor`.

## Privacy

### Privacy wins a trade

**Privacy is ensured as far as is in our hands.** Where a choice trades privacy against cost or convenience,
privacy wins. Where privacy depends on a party we cannot control, that dependency is named rather than
assumed away.

- **Why:** the product works on a person's likeness. A dependency assumed away is one nobody checks.
- **Held by:** the tests the two principles below name, and
  [D35](decisions.md#d35--the-pods-operator-is-a-trust-boundary-accepted-knowingly) naming the boundary.

### A photograph leaves only to be rendered

**A photograph leaves this machine only to be rendered, and carries only its pixels.** Tagging and
captioning run here; the upload carries what decodes the image and its orientation, nothing more.

- **Why:** a photograph's metadata can say where, when and on what it was taken, and the render needs
  none of it.
- **Held by:** `tests/test_generate.py::test_the_endpoint_receives_no_metadata`,
  `tests/test_image.py::test_a_kept_header_keeps_its_fixed_fields_alone`,
  `tests/test_image.py::test_the_orientation_survives_the_strip`,
  `tests/test_image.py::test_the_pixels_are_unchanged_by_the_strip`,
  `tests/test_image.py::test_no_colour_profile_leaves`.

### The rented machine is proved, and forgets

**The rented machine keeps nothing, reports to no one, and proves who it is before it receives anything.**
The photograph and the render live in its memory, every usage report or update check its libraries can be
told not to send is switched off, and its host key is checked against the fingerprint it printed.

- **Why:** a disk outlives the pod that wrote it, a report tells a third party that a machine is rendering,
  and a tunnel that trusts the first key it sees trusts whatever machine answers.
- **Held by:**
  - `tests/test_pod_start.py::test_comfyui_writes_to_memory`
  - `tests/test_pod_start.py::test_too_little_memory_holds_the_pod`
  - `tests/test_pod_start.py::test_comfyui_spools_uploads_to_memory`
  - `tests/test_pod_start.py::test_a_shm_that_is_not_memory_holds_the_pod`
  - `tests/test_pod_start.py::test_the_type_is_read_from_the_memory_directorys_device`
  - `tests/test_pod_start.py::test_an_unread_figure_holds_the_pod`
  - `tests/test_pod_start.py::test_no_line_for_the_memory_mount_holds_the_pod`
  - `tests/test_infra.py::test_the_image_carries_no_host_key`
  - `tests/test_infra.py::test_each_boot_runs_gpunits_boot_script_at_its_pin`
  - gpunit's `session:hostkey:*` scenarios, in its own suite: the host key is checked before anything connects
  - `tests/test_infra.py::test_the_pod_is_created_with_telemetry_off`
  - `tests/test_infra.py::test_the_session_spec_sets_no_telemetry_switch`

## Measurement

### Identity is a cohort measurement

**Whether a render is its person is counted over a cohort whose people are known, never scored alone.**
Each render ranks every cohort photograph; the counts are how often its own photograph, and its own person
with that photograph set aside, comes first — each beside the hits chance gives, with no cosine, mean or
percentage.

- **Why:** a similarity between a photograph and a drawing has no scale, and a count with its chance line
  can be checked by a reader. Setting the source aside is what keeps a copied pixel from counting.
- **Held by:** `tests/test_cohort.py::test_a_render_nearest_its_own_photograph_is_one_photograph_level_hit`,
  `tests/test_cohort.py::test_the_person_level_hit_looks_past_the_render_s_own_photograph`,
  `tests/test_cohort.py::test_each_count_carries_its_denominator_and_the_hits_chance_gives`,
  `tests/test_cohort.py::test_neither_record_nor_table_carries_a_cosine_a_mean_or_a_percentage`.

### Every render is a row

**Every cohort photograph has a row in every flow — a hit, a miss, no face found, unreadable, not rendered — and no
render's outcome ends the scoring of another.**

- **Why:** a table that shows only its wins is not evidence, and a failure reported mid-batch scrolls away.
- **Held by:** `tests/test_evaluation_cli.py::test_a_render_with_no_face_and_an_unrendered_photograph_are_rows`.

### A published number ships with the code that computes it

**A figure the repository publishes is re-derived by its code from a committed record, and a test expects
the same bytes.**

- **Why:** a number computed off-tree cannot be checked or re-run, and drifts from the code that claims it.
- **Held by:** `tests/test_cohort.py::test_the_committed_table_re_derives_from_its_record`.
