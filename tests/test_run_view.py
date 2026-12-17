"""The inspection command: what a person reads to answer "where is this run".

Every fact here comes out of a file, which is the opposite rule from the
completion tests -- control flow uses listings, and people get the whole record.
"""

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from isekai.foundation.artifacts import VIDEO_FILE, VideoRecord, create
from isekai.foundation.flow import Schema, load_flow
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    OUTPUTS,
    PHOTO,
    WD14,
    Run,
    assign,
    open_run,
    record_failure,
)
from isekai.interface.run_view import (
    FailureRecord,
    listings,
    render_failures,
    rendered,
    report,
    unread,
)
from isekai.pipeline import sheet as sheet_stage
from isekai.pipeline.caption import FakeReader
from isekai.pipeline.generate import prepare
from isekai.pipeline.review import approve, review
from isekai.pipeline.tagging import FakeTagger, tag_hosted, tag_wd14
from isekai.shared.vocabulary import Vocabulary
from tests.fakes import FakeComfyClient
from tests.images import jpeg_bytes
from tests.stages import FIELD_MAP, caption, fake_tagger, render, sheet

FLOW = "summon-anime-wai"


@pytest.fixture
def run(tmp_path: Path, schema: Schema, vocabulary: Vocabulary) -> Run:
    """Return a run carried to an approved sheet, with a second draft waiting."""
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    caption(made, FakeReader(implementation="fake-reader", models=("m1", "m2")))
    sheet(made, schema, vocabulary)
    review(made, FLOW)
    approve(made, FLOW, schema, vocabulary)
    review(made, FLOW, new_version=True)
    return made


@pytest.mark.spec("cli:show:active-version-is-marked")
def test_each_stage_lists_its_versions_and_marks_the_active_one(run: Run) -> None:
    by_name = {(item.stage, item.flow): item for item in listings(run)}

    assert by_name[("captions", PHOTO)].versions == [1]
    assert by_name[("captions", PHOTO)].active == 1
    assert by_name[("review", FLOW)].versions == [1, 2]
    # 002 is a draft; the active one is the highest *approved*, because that is
    # what a downstream stage may proceed from.
    assert by_name[("review", FLOW)].active == 1


@pytest.mark.spec("cli:show:active-version-is-marked")
def test_approval_is_shown_where_the_concept_applies(run: Run) -> None:
    by_name = {(item.stage, item.flow): item for item in listings(run)}

    assert by_name[("review", FLOW)].approved == [1]
    assert by_name[("sheets", FLOW)].approved == []


@pytest.mark.spec("cli:show:active-version-is-marked")
def test_the_report_marks_the_active_version_for_each_stage(run: Run) -> None:
    lines = list(report(run))

    assert any(line.strip().startswith("* 001 approved") for line in lines)
    assert any(line.strip().startswith("002") for line in lines)
    assert "* marks the active version for each stage" in lines[-1]


@pytest.mark.spec("cli:show:producers-are-reported")
def test_each_artifacts_producer_is_shown(run: Run, vocabulary: Vocabulary) -> None:
    by_name = {(item.stage, item.flow): item for item in listings(run)}

    assert "fake-reader" in by_name[("captions", PHOTO)].producers[1]
    assert "m1+m2" in by_name[("captions", PHOTO)].producers[1]
    assert "unpinned" in by_name[("captions", PHOTO)].producers[1]
    assert "wd14" in by_name[("sheets", FLOW)].producers[1]
    assert "unedited" in by_name[("review", FLOW)].producers[1]

    # A first sheet a draft wrote names the photograph's list by its number alone.
    target = load_flow("conjure-anime-wai")
    sheet_stage.sheet(
        run,
        target.id,
        target.schema,
        vocabulary,
        FIELD_MAP,
        tagged=target.tagger,
        flow_digest=target.digest,
        drafted_from=FLOW,
    )
    by_name = {(item.stage, item.flow): item for item in listings(run)}
    assert "from 001" in by_name[("sheets", FLOW)].producers[1]
    assert "from 001" in by_name[("sheets", target.id)].producers[1]
    assert FLOW not in by_name[("sheets", target.id)].producers[1]


@pytest.mark.spec("cli:show:producers-are-reported")
def test_artifacts_from_different_implementations_are_distinguishable(
    run: Run, schema: Schema, vocabulary: Vocabulary
) -> None:
    caption(run, FakeReader(implementation="other-reader"), new_version=True)

    captions = next(item for item in listings(run) if item.stage == "captions")

    assert "fake-reader" in captions.producers[1]
    assert "other-reader" in captions.producers[2]
    assert captions.producers[1] != captions.producers[2]


@pytest.mark.spec("cli:show:producers-are-reported")
def test_the_report_names_the_photograph_and_its_digest(run: Run) -> None:
    lines = list(report(run))

    assert lines[0] == run.id
    assert run.frame["photo"]["sha256"] in "\n".join(lines)
    assert "image/jpeg" in "\n".join(lines)


@pytest.mark.spec("cli:show:active-version-is-marked")
def test_a_stage_with_nothing_in_it_says_so(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "bare.jpg"
    photo.write_bytes(jpeg_bytes(800, 600))
    bare = open_run(photo, tmp_path / "runs")
    # A flow's directory exists as soon as it is assigned; the stages it has not
    # reached yet are the ones that say "(none)".
    caption(bare, FakeReader())
    assign(bare, FLOW)

    lines = list(report(bare))

    assert any("sheets" in line and "(none)" in line for line in lines)


@pytest.mark.spec("cli:show:producers-are-reported")
def test_renders_are_listed_under_the_approval_they_came_from(
    run: Run, schema: Schema
) -> None:
    flow = load_flow(FLOW)
    prepare(run, {FLOW: flow})
    render(run, flow, FakeComfyClient(), seeds=[42], poll=0)

    assert rendered(run) == [(FLOW, 1, [42])]
    assert any(line.strip() == "42" for line in report(run))
    assert any(line.strip() == f"{FLOW}/outputs/001" for line in report(run))


@pytest.mark.spec("run-directory:provenance:artifact-declares-its-schema")
@pytest.mark.parametrize(
    ("body", "shown"),
    [
        ("{ not json", "unreadable"),
        ('["a list"]', "unreadable"),
        (
            '{"schema": {"name": "caption", "version": 2}, "producer": {}}',
            "declares version 2; this build reads 1",
        ),
        (
            '{"schema": {"name": "novel", "version": 1}, "producer": {}}',
            "declares kind 'novel', which this build does not read",
        ),
        (
            '{"schema": {"version": 1}, "producer": {}}',
            "declares no kind, which this build does not read",
        ),
        (
            '{"schema": {"name": "caption", "version": 1}, "producer": {"from": "x"}}',
            "unreadable",
        ),
    ],
)
def test_show_marks_a_file_it_cannot_read(run: Run, body: str, shown: str) -> None:
    (run.directory(PHOTO, "captions") / "002.json").write_text(body)

    captions = next(item for item in listings(run) if item.stage == "captions")

    assert captions.producers[2] == shown
    assert "fake-reader" in captions.producers[1]


# --- the two tagging stages ---------------------------------------------------


@pytest.mark.spec("run-directory:layout:stage-artifacts-live-under-the-flow")
def test_show_reports_both_tagging_stages_for_a_run_that_has_them(
    tmp_path: Path,
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    tag_wd14(made, fake_tagger)
    tag_hosted(made, FakeTagger())
    assign(made, FLOW)

    by_name = {(item.stage, item.flow): item for item in listings(made)}

    assert by_name[("wd14", PHOTO)].versions == [1]
    assert by_name[("tags", PHOTO)].versions == [1]
    # And in the order a run passes through them, between the caption and the
    # sheet the two of them feed a human's reading of: the photograph's, then
    # the flow's.
    assert [(item.flow, item.stage) for item in listings(made)] == [
        (PHOTO, "captions"),
        (PHOTO, "wd14"),
        (PHOTO, "tags"),
        (FLOW, "sheets"),
        (FLOW, "review"),
        (FLOW, "prompts"),
    ]


@pytest.mark.spec("run-directory:layout:stage-artifacts-live-under-the-flow")
def test_show_does_not_refuse_for_a_run_captioned_before_these_stages_existed(
    run: Run,
) -> None:
    # An old run simply lacks the two directories, which is the same state as a
    # run whose tag lists have not been produced, and nothing to detect.
    #
    # `wd14/` is removed rather than never written: a sheet cannot be filled
    # without a tag list, so the fixture has one -- and a run older than the
    # tagging stages has a sheet and neither list, which is exactly this state on
    # disk.
    for path in run.directory(PHOTO, WD14).iterdir():
        path.unlink()
    by_name = {(item.stage, item.flow): item for item in listings(run)}

    assert by_name[("wd14", PHOTO)].versions == []
    assert by_name[("tags", PHOTO)].versions == []
    assert any("wd14" in line for line in report(run))


@pytest.mark.spec("tagging:provenance:the-local-tagger-declares-its-pin")
def test_show_prints_the_wd14_artifact_without_the_word_unpinned(
    tmp_path: Path,
) -> None:
    # `run_view` appends "unpinned" for `pinned is False`. A WD14 artifact is one
    # `show` can report as pinned, which is the field doing its job rather than a
    # surprise.
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    tag_wd14(made, fake_tagger)
    tag_hosted(made, FakeTagger())

    by_name = {(item.stage, item.flow): item for item in listings(made)}

    assert "unpinned" not in by_name[("wd14", PHOTO)].producers[1]
    assert by_name[("wd14", PHOTO)].producers[1].startswith("wd14")
    # The hosted one still is unpinned, so the absence above means something.
    assert "unpinned" in by_name[("tags", PHOTO)].producers[1]


@pytest.mark.spec("cli:show:the-description-is-listed-once")
def test_the_description_is_listed_once(run: Run) -> None:
    other = "control-anime-wai"
    assign(run, other)
    left = run.directory(FLOW, "captions")
    left.mkdir()
    (left / "001.json").write_bytes(
        (run.directory(PHOTO, "captions") / "001.json").read_bytes()
    )

    lines = report(run)

    for stage in ("captions", "wd14", "tags"):
        assert sum(line.startswith(f"  {PHOTO}/{stage}") for line in lines) == 1
    first_flow = min(
        index
        for index, line in enumerate(lines)
        if line.startswith((f"  {FLOW}/", f"  {other}/"))
    )
    assert (
        max(index for index, line in enumerate(lines) if line.startswith(f"  {PHOTO}/"))
        < first_flow
    )
    assert f"  not read  {FLOW}/captions/" in lines


# --- the injected flows root, and where the refusal lands ---------------------


@pytest.mark.spec("run-directory:inspection:the-injected-flows-root-is-used")
def test_show_reads_the_flows_root_it_is_given(run: Run, tmp_path: Path) -> None:
    """`Wiring` has a `flows_dir` seam, and this reader must not ignore it.

    Were `rendered()` to call `load_flow` with the module default, `show` against
    an injected flows root would go to `flows/` regardless of what was passed.
    """
    scratch = tmp_path / "scratch-flows" / FLOW
    scratch.mkdir(parents=True)
    source = load_flow(FLOW).path
    for item in source.iterdir():
        if item.is_file():
            (scratch / item.name).write_bytes(item.read_bytes())

    lines = list(report(run, scratch.parent))

    assert any(line.strip() == run.id for line in lines)
    # And a root that does not hold the flow refuses, which is what proves the
    # argument reached `load_flow` at all rather than being accepted and dropped.
    with pytest.raises(Refusal):
        list(report(run, tmp_path / "empty-flows"))


@pytest.mark.spec("run-directory:inspection:an-unanswerable-directory-refuses-first")
def test_a_directory_no_flow_answers_for_refuses_before_any_line_is_printed(
    run: Run,
) -> None:
    """`report` is a generator, so a lazy `load_flow` would refuse mid-stream.

    `run.flows` is an unfiltered listing of the run's subdirectories, so a
    stray directory becomes a flow the report tries to load -- and lines of
    record would already have streamed to the terminal above the refusal.
    """
    (run.path / "not-a-flow").mkdir()
    printed: list[str] = []

    with pytest.raises(Refusal):
        for line in report(run):
            printed.append(line)

    assert printed == []


def _without_photo_field(frame: str, key: str) -> str:
    """Return the frame's text with one field of its photograph's record removed."""
    body = json.loads(frame)
    del body["photo"][key]
    return json.dumps(body)


@pytest.mark.spec("cli:show:an-unreadable-frame-is-marked")
@pytest.mark.parametrize(
    ("damage", "shown"),
    [
        (lambda frame: "{ not json", "run.json"),
        (lambda frame: frame.replace('"version": 1', '"version": 99'), "99"),
        (lambda frame: frame.replace('"photo"', '"elsewhere"'), "`photo`"),
        (lambda frame: _without_photo_field(frame, "name"), "`name`"),
        (lambda frame: _without_photo_field(frame, "bytes"), "`bytes`"),
    ],
    ids=["unreadable", "unknown-version", "no-photo", "no-name", "no-bytes"],
)
def test_an_unreadable_frame_is_marked(
    run: Run, damage: Callable[[str], str], shown: str
) -> None:
    run.frame_path.write_text(damage(run.frame_path.read_text()))

    lines = report(run)

    assert lines[0] == run.id
    assert lines[1].startswith("  photo    ") and shown in lines[1]
    assert "delete" in lines[1]
    assert f"  {PHOTO}/captions" in lines
    assert f"  {FLOW}/sheets" in lines
    assert "* marks the active version for each stage" in lines[-1]


@pytest.mark.spec_exempt(
    "structural: a readable frame prints its photograph, not a refusal"
)
def test_a_readable_frame_prints_its_photograph(run: Run) -> None:
    lines = report(run)

    assert "delete" not in lines[1]
    assert run.frame["photo"]["name"] in lines[1]


# --- failure records, and the names show does not read ------------------------


def _rendered(run: Run) -> Run:
    """Return `run` with its approved sheet assembled and rendered at seed 42."""
    flow = load_flow(FLOW)
    prepare(run, {FLOW: flow})
    render(run, flow, FakeComfyClient(), seeds=[42], poll=0)
    return run


def _below(lines: list[str], header: str) -> list[str]:
    """Return the lines under `header`, up to the next header or the legend."""
    start = lines.index(header) + 1
    end = next(
        (i for i in range(start, len(lines)) if not lines[i].startswith("   ")),
        len(lines),
    )
    return lines[start:end]


@pytest.mark.spec("cli:show:failure-records-are-listed")
def test_failure_records_are_listed_under_their_stage(run: Run) -> None:
    captions = run.directory(PHOTO, "captions")
    record_failure(captions, 2, "transient", {"stage": "caption", "detail": "x"})
    record_failure(captions, 2, "permanent", {"stage": "caption", "detail": "x"})

    listing = next(item for item in listings(run) if item.stage == "captions")
    lines = report(run)

    assert listing.failures == [
        FailureRecord(2, 1, "transient"),
        FailureRecord(2, 2, "permanent"),
    ]
    assert _below(lines, f"  {PHOTO}/captions")[1:] == [
        "   ! 002  failed · attempt 1 · transient",
        "   ! 002  failed · attempt 2 · permanent",
    ]
    assert not any("not read" in line for line in lines)
    assert "! marks a failure record" in lines[-1]


@pytest.mark.spec("cli:show:failure-records-are-listed")
def test_a_stage_holding_only_failures_is_not_reported_empty(run: Run) -> None:
    tags = run.directory(PHOTO, "tags")
    record_failure(tags, 1, "permanent", {"stage": "tags", "detail": "x"})

    lines = report(run)

    assert not any(f"{PHOTO}/tags" in line and "(none)" in line for line in lines)
    assert _below(lines, f"  {PHOTO}/tags") == [
        "   ! 001  failed · attempt 1 · permanent"
    ]


@pytest.mark.spec("cli:show:failure-records-are-listed")
def test_render_failures_are_listed_under_their_group(run: Run) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    record_failure(group, 1, "permanent", {"stage": "render", "seed": 7, "detail": "x"})

    lines = report(run)

    assert render_failures(run) == {(FLOW, 1): [FailureRecord(1, 1, "permanent")]}
    assert _below(lines, f"  {FLOW}/outputs/001") == [
        "     42",
        "   ! 001  failed · attempt 1 · permanent",
    ]
    assert not any("not read" in line for line in lines)


@pytest.mark.spec("edit:listing:show-reads-an-edits-files")
def test_show_reads_the_files_an_edit_writes_beside_its_render(run: Run) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    for name in ("42.edit-1.png", "42.edit-1.json", "42.edit-1.composite.png"):
        (group / name).write_bytes(b"x")

    lines = report(run)

    assert unread(run) == []
    assert not any("not read" in line for line in lines)
    assert _below(lines, f"  {FLOW}/outputs/001") == ["     42"]


@pytest.mark.spec("tattoo:placement-file:the-listings-skip-the-placement")
def test_placement_listing_show_names_no_placement_record_unread(run: Run) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    for name in ("42.edit-1.json", "42.edit-1.placement.json"):
        (group / name).write_bytes(b"x")

    lines = report(run)

    assert unread(run) == []
    assert not any("not read" in line for line in lines)
    assert _below(lines, f"  {FLOW}/outputs/001") == ["     42"]


@pytest.mark.spec("edit:listing:show-reads-an-edits-files")
@pytest.mark.parametrize(
    "name",
    [
        "42.edit-0.png",
        "42.edit-1.placement.png",
        "x.edit-1.placement.json",
        "x.edit-1.json",
        "42.edit-1.txt",
        "042.edit-1.png",
        "42.edit-1.composite.json",
    ],
)
def test_show_still_names_a_file_that_is_no_edits(run: Run, name: str) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    (group / name).write_bytes(b"x")

    assert unread(run) == [f"{FLOW}/outputs/001/{name}"]


@pytest.mark.spec("video:files:show-reads-a-videos-files")
def test_show_reads_a_videos_files(run: Run) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    for name in ("42.video-1.json", "42.video-1.mp4", "42.video-1.raw.mp4"):
        (group / name).write_bytes(b"x")

    lines = report(run)

    assert unread(run) == []
    assert not any("not read" in line for line in lines)
    seed, video = _below(lines, f"  {FLOW}/outputs/001")
    assert seed == "     42"
    assert video.startswith("       video 1  42.video-1.json: is not valid JSON")

    (group / "42.video-0.mp4").write_bytes(b"x")

    assert unread(run) == [f"{FLOW}/outputs/001/42.video-0.mp4"]


@pytest.mark.spec("video:files:show-lists-each-video")
def test_show_lists_each_video_under_its_seed(run: Run) -> None:
    group = _rendered(run).directory(FLOW, OUTPUTS, "001")
    queued: VideoRecord = {
        "schema": VIDEO_FILE.schema,
        "recipe": "loop-wan",
        "recipe_digest": "a" * 64,
        "source": "42.png",
        "source_sha256": "b" * 64,
        "size": [416, 608],
        "prompt": "she turns her head",
        "motion": "breathing",
        "edited": False,
        "seed": 5,
        "outcome": "queued",
        "at": "2026-12-16T09:12:00Z",
    }
    create(group / "42.video-1.json", VIDEO_FILE, queued)
    (group / "42.video-2.json").write_text("x")
    # A video the terminal queued has no motion, and one may outlive its render.
    unworded: VideoRecord = {**queued, "motion": None}
    create(group / "42.video-3.json", VIDEO_FILE, unworded)
    orphaned: VideoRecord = {**queued, "source": "7.png"}
    create(group / "7.video-1.json", VIDEO_FILE, orphaned)

    orphan, under_it, seed, first, damaged, unnamed = _below(
        report(run), f"  {FLOW}/outputs/001"
    )

    assert (orphan, under_it) == (
        "     7  (no render)",
        "       video 1  queued  breathing  from 7.png",
    )
    assert (seed, first) == (
        "     42",
        "       video 1  queued  breathing  from 42.png",
    )
    assert damaged.startswith("       video 2  42.video-2.json: is not valid JSON")
    assert unnamed == "       video 3  queued  -  from 42.png"


@pytest.mark.spec("cli:show:an-unread-name-is-named")
@pytest.mark.parametrize(
    ("place", "name", "is_directory"),
    [
        ("", "notes.txt", False),
        ("", "stray", True),
        ("", "captions.bak", True),
        ("sheets", "001.json.bak", False),
        ("review", "old", True),
        ("outputs", "notes.txt", False),
        ("outputs", "latest", True),
        ("outputs/001", "42.json", False),
        ("outputs/001", "thumbs", True),
        ("sources", "notes.txt", False),
    ],
    ids=[
        "flow-file",
        "flow-directory",
        "flow-near-stage",
        "stage-file",
        "stage-directory",
        "outputs-file",
        "outputs-directory",
        "group-file",
        "group-directory",
        "sources-file",
    ],
)
def test_a_name_show_does_not_read_is_named(
    run: Run, place: str, name: str, is_directory: bool
) -> None:
    _rendered(run)
    copy = run.directory(FLOW, "sources", "001.png")
    copy.parent.mkdir()
    copy.write_bytes(b"png")
    # Every name a stage writes is read, which is what makes the stray one news.
    assert unread(run) == []
    target = run.directory(FLOW, *filter(None, place.split("/")), name)
    if is_directory:
        target.mkdir()
        (target / "inside.txt").write_text("x")
    else:
        target.write_text("x")
    shown = "/".join(filter(None, (FLOW, place, name))) + ("/" if is_directory else "")

    lines = report(run)

    assert unread(run) == [shown]
    assert f"  not read  {shown}" in lines
    assert lines.index(f"  not read  {shown}") == len(lines) - 2
    assert "     42" in lines
    assert any(line.strip().startswith("* 001 approved") for line in lines)
