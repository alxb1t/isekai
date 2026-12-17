"""The library and the hub, read from folders with no server involved."""

import fcntl
import hashlib
import json
import os
import struct
import zlib
from datetime import UTC, datetime
from pathlib import Path

import pytest
from PIL import Image

from isekai.foundation.artifacts import DRAFT_FILE, EDIT_FILE, read
from isekai.foundation.flow import FLOWS_DIR, load_flow
from isekai.foundation.library import (
    collection_held,
    file_digest,
    render_running,
    thumbnail_of,
)
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    OUTPUTS,
    REVIEW,
    Run,
    approval_of,
    edit_files,
    open_run,
    record_failure,
)
from isekai.interface.ui import library
from isekai.interface.ui.library import Cell, FlowCount, Rendered
from isekai.pipeline import generate
from isekai.pipeline.review import approve, review, save_draft
from isekai.pipeline.tattoos import cut, keep
from isekai.shared.vocabulary import Vocabulary
from tests.conftest import tree
from tests.images import jpeg_bytes, jpeg_with_header, photo_jpeg
from tests.stages import rendered_image, sheet, write_wd14

REPO = Path(__file__).resolve().parent.parent
SUMMON = "summon-anime-wai"
CONJURE = "conjure-anime-wai"
CONTROL = "control-anime-wai"
# The suite's own copy of the flows `config/ui.json` offers.
OFFERED = (SUMMON, CONJURE)


def _collection(lib: Path, name: str, *sources: str) -> Path:
    """Write a collection folder holding one distinct photograph per source name."""
    folder = lib / name
    (folder / "sources").mkdir(parents=True)
    for index, source in enumerate(sources):
        body = jpeg_bytes(600 + index, 800)
        (folder / "sources" / source).write_bytes(body)
    return folder


def _run(folder: Path, source: str) -> Run:
    """Open the run a source's bytes name, under the collection's runs root."""
    return open_run(folder / "sources" / source, folder / "runs")


def _approved(run: Run, vocabulary: Vocabulary) -> None:
    """Fill, review and approve `SUMMON`'s sheet for `run`."""
    schema = load_flow(SUMMON).schema
    sheet(run, schema, vocabulary)
    review(run, SUMMON)
    approve(run, SUMMON, schema, vocabulary)


@pytest.mark.spec("ui:library:an-absent-library-is-created")
def test_an_absent_library_is_created(tmp_path: Path) -> None:
    lib = tmp_path / "deep" / "isekai"
    assert library.open_library(lib) == lib.resolve()
    assert lib.is_dir()
    assert library.root({}) == Path("~/isekai").expanduser()
    assert library.root({"ISEKAI_LIBRARY": str(lib)}) == lib


@pytest.mark.spec("ui:library:a-library-git-can-reach-is-refused")
def test_a_library_inside_the_working_tree_is_refused(tmp_path: Path) -> None:
    inside = REPO / "library-in-the-tree"
    with pytest.raises(Refusal) as refused:
        library.open_library(inside)
    assert "ISEKAI_LIBRARY" in str(refused.value)
    assert not inside.exists()


@pytest.mark.spec("ui:batch-folder:a-folder-with-sources-is-a-batch")
def test_a_folder_with_sources_is_a_collection_and_one_without_is_not(
    tmp_path: Path,
) -> None:
    _collection(tmp_path, "2026-10-19", "ada.jpg")
    (tmp_path / "old exports").mkdir()

    rows = library.rows(tmp_path, OFFERED, FLOWS_DIR)

    assert [(row.name, row.collection) for row in rows] == [
        ("2026-10-19", True),
        ("old exports", False),
    ]
    assert library.collection(tmp_path, "2026-10-19") == tmp_path / "2026-10-19"
    with pytest.raises(Refusal, match="no collection named 'old exports'"):
        library.collection(tmp_path, "old exports")


@pytest.mark.spec("ui:batch-folder:a-dot-folder-is-not-listed")
def test_a_dot_folder_is_not_listed(tmp_path: Path) -> None:
    _collection(tmp_path, ".staging", "ada.jpg")
    _collection(tmp_path, "kept", "ada.jpg")

    assert [row.name for row in library.rows(tmp_path, OFFERED, FLOWS_DIR)] == ["kept"]
    with pytest.raises(Refusal):
        library.collection(tmp_path, ".staging")


@pytest.mark.spec("tattoo:library:the-library-lists-no-collection-from-it")
def test_tattoo_listing_a_library_holding_the_tattoos_lists_no_collection_from_it(
    tmp_path: Path,
) -> None:
    keep(tmp_path, "bow", photo_jpeg(), at=datetime(2026, 11, 12, tzinfo=UTC))
    cut(tmp_path, "arm", "0123456789ab", (600, 800))
    _collection(tmp_path, "kept", "ada.jpg")

    assert (tmp_path / ".tattoos" / "bow" / "design.png").is_file()
    assert [row.name for row in library.rows(tmp_path, OFFERED, FLOWS_DIR)] == ["kept"]
    assert library.listed(tmp_path) == [tmp_path / "kept"]
    with pytest.raises(Refusal):
        library.collection(tmp_path, ".tattoos")


@pytest.mark.spec("ui:batch-folder:a-flows-counts-are-of-its-sources")
def test_a_flows_counts_are_out_of_the_sources_that_have_it(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg", "bea.jpg", "cid.jpg", "dot.jpg")
    _approved(_run(folder, "ada.jpg"), vocabulary)
    bea = _run(folder, "bea.jpg")
    write_wd14(bea)
    bea.directory(SUMMON).mkdir()
    bea.directory(CONJURE).mkdir()
    _run(folder, "cid.jpg")

    (row,) = library.rows(tmp_path, OFFERED, FLOWS_DIR)

    assert row.sources == 4
    assert row.flows == (
        FlowCount(SUMMON, approved=1, rendered=0, of=2),
        FlowCount(CONJURE, approved=0, rendered=0, of=1),
    )
    assert row.without_flow == 2


@pytest.mark.spec("ui:batch-folder:a-row-names-its-first-sources")
def test_a_row_names_its_first_fifteen_sources_in_the_hubs_order(
    tmp_path: Path,
) -> None:
    names = [f"{letter}.jpg" for letter in "qponmlkjihgfedcba"]
    folder = _collection(tmp_path, "b", *names)

    (row,) = library.rows(tmp_path, OFFERED, FLOWS_DIR)

    grid = library.hub(folder, OFFERED, FLOWS_DIR)
    assert row.thumbs == tuple(one.name for one in grid.sources[:15])
    assert row.thumbs == tuple(f"{letter}.jpg" for letter in "abcdefghijklmno")
    assert row.sources == 17


@pytest.mark.spec("ui:batch-folder:batches-are-ordered-by-their-newest-file")
def test_collections_are_ordered_by_their_newest_file(tmp_path: Path) -> None:
    old = _collection(tmp_path, "a-old", "ada.jpg")
    new = _collection(tmp_path, "z-new", "bea.jpg")
    _collection(tmp_path, "m-mid", "cid.jpg")
    os.utime(old / "sources" / "ada.jpg", (1_000, 1_000))
    os.utime(tmp_path / "m-mid" / "sources" / "cid.jpg", (2_000, 2_000))
    later = new / "runs" / "x" / SUMMON / "outputs" / "001"
    later.mkdir(parents=True)
    (later / "7.png").write_bytes(b"png")
    os.utime(new / "sources" / "bea.jpg", (500, 500))
    os.utime(later / "7.png", (3_000, 3_000))

    rows = library.rows(tmp_path, OFFERED, FLOWS_DIR)

    assert [row.name for row in rows] == ["z-new", "m-mid", "a-old"]
    assert (rows[0].newest, rows[0].kind) == (3_000, "render")
    assert (rows[2].newest, rows[2].kind) == (1_000, "import")


@pytest.mark.spec("ui:batch-folder:batches-are-ordered-by-their-newest-file")
@pytest.mark.parametrize(
    ("scope", "folder", "word"),
    [
        ("photo", "captions", "caption"),
        ("photo", "wd14", "tag"),
        ("photo", "tags", "tag"),
        (SUMMON, "sheets", "sheet"),
        (SUMMON, "review", "review"),
        (SUMMON, "prompts", "prompt"),
        (SUMMON, "outputs", "render"),
    ],
)
def test_a_rows_kind_is_what_its_newest_stage_folder_says(
    tmp_path: Path, scope: str, folder: str, word: str
) -> None:
    source = _collection(tmp_path, "b", "ada.jpg") / "sources" / "ada.jpg"
    written = tmp_path / "b" / "runs" / "x" / scope / folder / "001.json"
    written.parent.mkdir(parents=True)
    written.write_bytes(b"{}")
    os.utime(source, (1_000, 1_000))
    os.utime(written, (2_000, 2_000))

    (row,) = library.rows(tmp_path, OFFERED, FLOWS_DIR)

    assert row.kind == word


@pytest.mark.spec("ui:batch-folder:no-file-records-a-batch")
def test_listing_and_opening_a_collection_writes_no_file(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg", "bea.jpg")
    _approved(_run(folder, "ada.jpg"), vocabulary)
    before = tree(tmp_path)

    library.rows(tmp_path, OFFERED, FLOWS_DIR)
    library.hub(library.collection(tmp_path, "b"), OFFERED, FLOWS_DIR)

    assert tree(tmp_path) == before


@pytest.mark.spec("ui:hub:a-cells-stage-comes-from-its-run")
def test_a_cells_stage_is_the_furthest_its_run_directory_holds(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    loaded = load_flow(SUMMON)
    suffix = loaded.output_suffix

    def now() -> Cell:
        return library.stage(run, loaded)

    assert now() == Cell(None)
    run.directory(SUMMON).mkdir()
    assert now() == Cell("assigned")
    write_wd14(run)
    assert now() == Cell("tagged")
    schema = load_flow(SUMMON).schema
    sheet(run, schema, vocabulary)
    assert now() == Cell("sheet", status="draft")
    review(run, SUMMON)
    assert now() == Cell("draft", status="draft")
    approve(run, SUMMON, schema, vocabulary)
    assert now() == Cell("approved", status="approved", short=1)
    rendered = run.directory(SUMMON, OUTPUTS, "001")
    rendered.mkdir(parents=True)
    for seed in (7, 8):
        (rendered / f"{seed}{suffix}").write_bytes(b"png")
    newest = Rendered(1, 8)
    done = Cell(
        "rendered",
        2,
        status="approved",
        newest=newest,
        short=0,
        images=(Rendered(1, 7), newest),
    )
    assert now() == done

    grid = library.hub(folder, OFFERED, FLOWS_DIR)
    (source,) = grid.sources
    assert source.cells[SUMMON] == done
    assert source.digest == run.digest


@pytest.mark.spec("ui:hub:a-cells-stage-comes-from-its-run")
@pytest.mark.parametrize("newest", [True, False])
def test_a_cells_stage_reads_rendered_only_where_a_render_is_written(
    tmp_path: Path, vocabulary: Vocabulary, newest: bool
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    loaded = load_flow(SUMMON)
    _approved(run, vocabulary)
    assert library.stage(run, loaded, newest=newest).stage == "approved"

    group = run.directory(SUMMON, OUTPUTS, "001")
    group.mkdir(parents=True)
    record_failure(group, 1, "permanent", {"stage": "render", "seed": 7, "detail": "x"})
    assert library.stage(run, loaded, newest=newest).stage == "approved"

    rendered_image(run, 1, 7)
    assert library.stage(run, loaded, newest=newest).stage == "rendered"


@pytest.mark.spec("ui:hub:a-tagged-photograph-is-tagged-in-every-flow")
def test_a_photograph_tagged_once_is_tagged_in_every_flow(tmp_path: Path) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    for flow in OFFERED:
        run.directory(flow).mkdir()

    write_wd14(run)

    (source,) = library.hub(folder, OFFERED, FLOWS_DIR).sources
    assert {flow: source.cells[flow] for flow in OFFERED} == {
        flow: Cell("tagged") for flow in OFFERED
    }
    assert not any(run.directory(flow, "wd14").exists() for flow in OFFERED)


@pytest.mark.spec("ui:hub:a-cell-names-its-newest-image")
def test_an_approved_cell_names_the_last_image_of_its_newest_rendered_version(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    loaded = load_flow(SUMMON)
    suffix = loaded.output_suffix
    _approved(run, vocabulary)
    older = run.directory(SUMMON, OUTPUTS, "001")
    older.mkdir(parents=True)
    # Seed 5 is written last, though 9 is the highest.
    for seed, at in ((3, 1_000), (9, 2_000), (5, 3_000)):
        image = older / f"{seed}{suffix}"
        image.write_bytes(b"png")
        os.utime(image, (at, at))
    review(run, SUMMON, new_version=True)
    approve(run, SUMMON, load_flow(SUMMON).schema, vocabulary)

    cell = library.stage(run, loaded)

    assert cell.stage == "approved"
    assert cell.renders == 0
    assert cell.newest == Rendered(1, 5)
    # A zero-padded name lists as seed 42, though no `42` file exists.
    padded = older / f"0042{suffix}"
    padded.write_bytes(b"png")
    os.utime(padded, (500, 500))
    assert library.stage(run, loaded).newest == Rendered(1, 5)
    # Written last, a padded name or one of digits outside ASCII is still no
    # render: no image of seed 42 is where a large view looks for it.
    os.utime(padded, (4_000, 4_000))
    assert library.stage(run, loaded).newest == Rendered(1, 5)
    superscript = older / f"²{suffix}"
    superscript.write_bytes(b"png")
    os.utime(superscript, (5_000, 5_000))
    assert library.stage(run, loaded).newest == Rendered(1, 5)
    # Home reads no image's time: it shows no newest image.
    assert library.stage(run, loaded, newest=False) == Cell(
        "approved", status="approved"
    )


@pytest.mark.spec("ui:videos:a-render-carries-its-count")
def test_videos_of_each_seed_are_counted_on_its_render(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    _approved(run, vocabulary)
    group = run.directory(SUMMON, OUTPUTS, "001")
    group.mkdir(parents=True)
    for seed in (7, 9):
        rendered_image(run, 1, seed)
    for name in ("7.video-1.json", "7.video-2.mp4"):
        (group / name).write_bytes(b"x")

    cell = library.stage(run, load_flow(SUMMON))

    assert {one.seed: one.videos for one in cell.images} == {7: 2, 9: 0}


@pytest.mark.spec("ui:hub:a-cell-lists-its-images")
def test_a_cell_lists_its_images_oldest_to_newest_from_one_listing(
    tmp_path: Path, vocabulary: Vocabulary, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    loaded = load_flow(SUMMON)
    suffix = loaded.output_suffix
    _approved(run, vocabulary)
    review(run, SUMMON, new_version=True)
    approve(run, SUMMON, loaded.schema, vocabulary)
    # Within a version, the order is the order the images were written.
    for version, seed, at in (("002", 4, 3_000), ("001", 9, 1_000), ("001", 2, 2_000)):
        group = run.directory(SUMMON, OUTPUTS, version)
        group.mkdir(parents=True, exist_ok=True)
        image = group / f"{seed}{suffix}"
        image.write_bytes(b"png")
        os.utime(image, (at, at))
    # Every listing of a group and every read of a run file, wherever it is made.
    listed: list[Path] = []
    opened: list[Path] = []
    counted: list[Path] = []
    for module, name, record in (
        *(
            (library, name, counted)
            for name in ("video_numbers", "numbered_videos")
            if hasattr(library, name)
        ),
        (library, "_written", listed),
        (library, "rendered_seeds", listed),
        (generate, "rendered_seeds", listed),
        (library, "read", opened),
        (generate, "read", opened),
    ):
        real = getattr(module, name)
        monkeypatch.setattr(
            module,
            name,
            lambda path, *rest, real=real, record=record, **named: (
                record.append(path) or real(path, *rest, **named)
            ),
        )

    cell = library.stage(run, loaded)

    assert cell.images == (Rendered(1, 9), Rendered(1, 2), Rendered(2, 4))
    assert (cell.renders, cell.newest, cell.short) == (1, Rendered(2, 4), 0)
    assert sorted(group.name for group in listed) == ["001", "002"]
    assert len(opened) == 1
    # The videos of a group are counted from one listing, whatever its images.
    assert sorted(group.name for group in counted) == ["001", "002"]


@pytest.mark.spec("ui:review:a-cell-counts-what-it-lacks")
def test_a_cell_counts_what_its_newest_approval_lacks(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    loaded = load_flow(SUMMON)
    sheet(run, loaded.schema, vocabulary)
    draft = review(run, SUMMON)
    assert draft is not None
    save_draft(
        run, SUMMON, read(draft, DRAFT_FILE)["fields"], {"count": 3, "seeds": []}
    )
    assert library.stage(run, loaded).short is None
    approve(run, SUMMON, loaded.schema, vocabulary)
    group = run.directory(SUMMON, OUTPUTS, "001")
    group.mkdir(parents=True)
    (group / f"7{loaded.output_suffix}").write_bytes(b"png")

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    (source,) = grid.sources
    assert source.cells[SUMMON].short == 2
    # A count no approval can carry is refused, and counts nothing.
    approval = approval_of(run, SUMMON, 1)
    body = json.loads(approval.read_text())
    body["renders"] = {"count": 0, "seeds": []}
    approval.write_text(json.dumps(body))
    assert library.stage(run, loaded).short == 0


@pytest.mark.spec("ui:hub:an-untracked-flow-is-ignored")
def test_a_flow_the_surface_does_not_offer_is_ignored(tmp_path: Path) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")
    (run.directory(CONTROL, "sheets")).mkdir(parents=True)

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    assert CONTROL not in grid.flows
    (source,) = grid.sources
    assert CONTROL not in source.cells
    assert all(cell == Cell(None) for cell in source.cells.values())


@pytest.mark.spec("ui:batch-folder:an-unoffered-flow-has-no-count")
def test_a_flow_the_configuration_does_not_offer_has_no_count(
    tmp_path: Path,
) -> None:
    lib = tmp_path / "lib"
    folder = _collection(lib, "b", "ada.jpg")
    _run(folder, "ada.jpg").directory(CONTROL).mkdir()
    config = tmp_path / "ui.json"
    config.write_text(json.dumps({"flows": list(OFFERED)}))

    (row,) = library.rows(lib, library.offered(FLOWS_DIR, config), FLOWS_DIR)

    assert row.flows == ()
    assert row.without_flow == 1
    config.write_text(json.dumps({"flows": [SUMMON, "retired-anime-wai"]}))
    with pytest.raises(Refusal, match="config/ui.json offers retired-anime-wai"):
        library.offered(FLOWS_DIR, config)


@pytest.mark.spec("ui:hub:an-uncleaned-source-is-marked")
def test_a_source_still_carrying_metadata_is_marked_not_cleaned(
    tmp_path: Path,
) -> None:
    folder = _collection(tmp_path, "b")
    exif = Image.Exif()
    exif[0x010F] = "Canon"
    for name, options in (("clean.jpg", {}), ("as-is.jpg", {"exif": exif.tobytes()})):
        body = photo_jpeg((90, 60, 30), (64, 48), **options)
        (folder / "sources" / name).write_bytes(body)

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    carries = {one.name: one.carries for one in grid.sources}
    assert carries == {"as-is.jpg": ("EXIF",), "clean.jpg": ()}

    # A clean source render would refuse for its shape carries nothing.
    banner = folder / "sources" / "banner.jpg"
    banner.write_bytes(photo_jpeg((90, 60, 30), (500, 100)))

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    assert {one.name: one.carries for one in grid.sources}["banner.jpg"] == ()


@pytest.mark.spec("ui:hub:a-source-is-sized-from-its-file")
def test_a_source_with_no_run_is_sized_from_its_own_file(tmp_path: Path) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    (folder / "sources" / "turned.jpg").write_bytes(
        jpeg_with_header(1200, 900, orientation=6)
    )
    (folder / "sources" / "broken.jpg").write_bytes(b"not an image")

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    assert not (folder / "runs").exists()
    sizes = {one.name: one.size for one in grid.sources}
    assert sizes == {
        "ada.jpg": (600, 800),
        "turned.jpg": (900, 1200),
        "broken.jpg": None,
    }


@pytest.mark.spec("ui:hub:an-unreadable-file-marks-its-cell")
def test_an_unreadable_run_file_marks_its_cell_alone(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(
        tmp_path, "b", "ada.jpg", "bea.jpg", "cy.jpg", "dee.jpg", "eve.jpg"
    )
    schema = load_flow(SUMMON).schema
    ada = _run(folder, "ada.jpg")
    sheet(ada, schema, vocabulary)
    review(ada, SUMMON)
    bea = _run(folder, "bea.jpg")
    _approved(bea, vocabulary)
    cy = _run(folder, "cy.jpg")
    dee = _run(folder, "dee.jpg")
    dee.directory(SUMMON).mkdir()
    eve = _run(folder, "eve.jpg")
    _approved(eve, vocabulary)
    damaged = {
        "ada.jpg": ada.directory(SUMMON, REVIEW) / "001.draft.json",
        "cy.jpg": sheet(cy, schema, vocabulary),
        "dee.jpg": write_wd14(dee),
        "eve.jpg": approval_of(eve, SUMMON, 1),
    }
    for path in damaged.values():
        assert path is not None
        body = json.loads(path.read_text())
        body["schema"]["version"] = 99
        path.write_text(json.dumps(body))

    grid = library.hub(folder, OFFERED, FLOWS_DIR)

    cells = {one.name: one.cells[SUMMON] for one in grid.sources}
    for name, path in damaged.items():
        assert path is not None
        assert cells[name].stage == "unreadable"
        assert path.name in str(cells[name].refusal)
        assert "version 99" in str(cells[name].refusal)
    assert cells["bea.jpg"] == Cell("approved", status="approved", short=1)


@pytest.mark.spec("ui:hub:a-folder-that-is-no-run-is-ignored")
def test_a_folder_that_is_no_run_and_cannot_be_read_is_ignored(
    tmp_path: Path, vocabulary: Vocabulary
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    _approved(_run(folder, "ada.jpg"), vocabulary)
    private = folder / "runs" / "private"
    private.mkdir()
    private.chmod(0o000)
    try:
        grid = library.hub(folder, OFFERED, FLOWS_DIR)
    finally:
        private.chmod(0o700)

    assert [one.name for one in grid.sources] == ["ada.jpg"]
    assert grid.sources[0].cells[SUMMON].stage == "approved"


@pytest.mark.spec("ui:hub:the-hub-writes-nothing")
def test_reading_the_hub_writes_nothing(tmp_path: Path, vocabulary: Vocabulary) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg", "bea.jpg")
    ada = _run(folder, "ada.jpg")
    sheet(ada, load_flow(SUMMON).schema, vocabulary)
    _run(folder, "bea.jpg")
    before = tree(folder)

    library.hub(folder, OFFERED, FLOWS_DIR)

    assert tree(folder) == before


@pytest.mark.spec_exempt("structural: a run is found by its digest, or refused")
def test_a_run_is_found_by_its_digest_and_an_unknown_one_refused(
    tmp_path: Path,
) -> None:
    folder = _collection(tmp_path, "b", "ada.jpg")
    run = _run(folder, "ada.jpg")

    assert library.run_named(folder, run.digest) == run
    with pytest.raises(Refusal, match="no run named"):
        library.run_named(folder, "0" * 12)
    with pytest.raises(Refusal, match="no run named"):
        library.run_named(folder, run.id[:6])


@pytest.mark.spec("ui:renders:a-thumbnail-is-its-own-images")
def test_one_source_at_one_seed_in_two_collections_has_two_thumbnails(
    tmp_path: Path,
) -> None:
    lib = tmp_path / "lib"
    colours = {"b1": (200, 30, 30), "b2": (30, 30, 200)}
    thumbs = {}
    for name, colour in colours.items():
        # One photograph, so both collections hold the run of one digest.
        run = _run(_collection(lib, name, "ada.jpg"), "ada.jpg")
        image = run.path / SUMMON / OUTPUTS / "001" / "42.png"
        image.parent.mkdir(parents=True)
        Image.new("RGB", (640, 800), colour).save(image)
        thumbs[name] = library.thumbnail(lib, run, image)

    for name, colour in colours.items():
        with Image.open(thumbs[name]) as made:
            pixel = made.convert("RGB").getpixel((10, 10))
        assert isinstance(pixel, tuple)
        assert (pixel[0] > pixel[2]) == (colour[0] > colour[2])


@pytest.mark.spec("ui:renders:a-thumbnail-is-its-own-images")
def test_a_thumbnail_is_named_for_its_runs_digest_its_place_and_its_images_digest(
    tmp_path: Path,
) -> None:
    lib = tmp_path / "lib"
    named = []
    for name, colour in {"b1": (200, 30, 30), "b2": (30, 30, 200)}.items():
        # One photograph, so both collections hold the run of one digest.
        run = _run(_collection(lib, name, "ada.jpg"), "ada.jpg")
        image = run.path / SUMMON / OUTPUTS / "001" / "42.png"
        image.parent.mkdir(parents=True)
        Image.new("RGB", (640, 800), colour).save(image)
        expected = (
            lib
            / library.CACHE
            / run.digest
            / SUMMON
            / OUTPUTS
            / "001"
            / f"42.{file_digest(image)}.jpg"
        )

        assert thumbnail_of(lib, run, image) == expected
        assert library.thumbnail(lib, run, image) == expected
        named.append(expected)

    assert named[0] != named[1]


@pytest.mark.spec_exempt("structural: a file is digested by its sha256")
def test_a_files_digest_is_the_first_twelve_characters_of_its_sha256(
    tmp_path: Path,
) -> None:
    path = tmp_path / "abc.bin"
    path.write_bytes(b"abc")

    assert file_digest(path) == "ba7816bf8f01"


@pytest.mark.spec_exempt("structural: a file is read once for one stat")
def test_a_files_digest_is_read_once_for_one_stat(tmp_path: Path) -> None:
    path = tmp_path / "x.bin"
    path.write_bytes(b"aaa")
    before = path.stat()
    old = file_digest(path)

    path.write_bytes(b"bbb")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert file_digest(path) == old

    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000_000))
    assert file_digest(path) == hashlib.sha256(b"bbb").hexdigest()[:12]


@pytest.mark.spec("ui:delete-render:the-route-deletes-the-render-and-its-thumbnail")
def test_dropping_a_renders_thumbnails_leaves_the_others(tmp_path: Path) -> None:
    lib = tmp_path / "lib"
    run = _run(_collection(lib, "b", "ada.jpg"), "ada.jpg")
    group = run.path / SUMMON / OUTPUTS / "001"
    group.mkdir(parents=True)
    image = group / "11.png"
    image.write_bytes(b"png")
    own = f"11.{library._digest(image)}.jpg"
    cached = lib / library.CACHE / run.digest / SUMMON / OUTPUTS / "001"
    cached.mkdir(parents=True)
    for name in (own, "11.bbb.jpg", "22.ccc.jpg"):
        (cached / name).write_bytes(b"jpg")

    dropped = library.drop_thumbnails(run, image)

    assert dropped == [cached / own]
    # Another collection's thumbnail of the same seed stays.
    assert sorted(path.name for path in cached.iterdir()) == [
        "11.bbb.jpg",
        "22.ccc.jpg",
    ]
    # A run outside a collection has no library, so no cache.
    loose = open_run(lib / "b" / "sources" / "ada.jpg", tmp_path / ".data" / "runs")
    image = loose.path / SUMMON / OUTPUTS / "001" / "11.png"
    assert library.drop_thumbnails(loose, image) == []


@pytest.mark.spec("ui:renders:an-unreadable-image-is-refused")
@pytest.mark.parametrize("read", ["_upright", "source_jpeg", "_shrunk"])
def test_an_image_past_pillows_pixel_bound_is_refused_naming_it(
    read: str, tmp_path: Path
) -> None:
    # A PNG header declaring more pixels than Pillow opens, and no pixels at all.
    def chunk(kind: bytes, body: bytes) -> bytes:
        size, check = struct.pack(">I", len(body)), zlib.crc32(kind + body)
        return size + kind + body + struct.pack(">I", check)

    header = struct.pack(">IIBBBBB", 20000, 10000, 8, 2, 0, 0, 0)
    huge = tmp_path / "huge.png"
    huge.write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IEND", b"")
    )

    with pytest.raises(Refusal, match="huge.png: is not an image this build can read"):
        getattr(library, read)(huge)


def _bake(group: Path, seed: int, k: int, source: str, *, image: bool = False) -> Path:
    """Write edit `k` of `seed` in `group`, made from `source`; return its record."""
    picture, record, _ = edit_files(group, seed, k)
    group.mkdir(parents=True, exist_ok=True)
    body = {"schema": EDIT_FILE.schema, "edit": "tattoo", "source": source}
    record.write_text(json.dumps(body))
    if image:
        picture.write_bytes(b"png")
    return record


@pytest.mark.spec("ui:bakes:the-chain-lists-the-bakes-in-order")
def test_bake_library_lists_each_edit_of_the_seed_by_number(tmp_path: Path) -> None:
    group = tmp_path / "001"
    _bake(group, 42, 2, "42.edit-1.png")
    _bake(group, 42, 1, "42.png", image=True)
    _bake(group, 7, 1, "7.png")
    edit_files(group, 42, 3)[0].write_bytes(b"png")
    baked = edit_files(group, 42, 1)[0].stat().st_mtime

    found = library.bakes(group, 42)

    assert found == [
        library.Bake(1, None, baked, "tattoo", "baked"),
        library.Bake(2, 1, None, "tattoo", "queued"),
    ]
    assert library.bakes(tmp_path / "absent", 42) == []


@pytest.mark.spec("ui:bakes:a-damaged-record-marks-its-bake")
def test_bake_library_a_record_that_cannot_be_read_is_listed_damaged(
    tmp_path: Path,
) -> None:
    group = tmp_path / "001"
    _bake(group, 42, 1, "42.png", image=True)
    broken = _bake(group, 42, 2, "42.edit-1.png")
    broken.write_text("{ not json")
    _bake(group, 42, 3, "42.edit-2.png")

    found = library.bakes(group, 42)

    assert [(one.k, one.state) for one in found] == [
        (1, "baked"),
        (2, "damaged"),
        (3, "queued"),
    ]
    damaged = found[1]
    assert (damaged.edit, damaged.placed_on) == (None, None)
    assert damaged.reason is not None and broken.name in damaged.reason
    assert found[2].placed_on == 2
    assert all(one.reason is None for one in (found[0], found[2]))


@pytest.mark.spec_exempt("structural: a collection is held by a session's live lock")
def test_a_collection_is_held_by_a_live_session_lock(tmp_path: Path) -> None:
    lib = tmp_path / "lib"
    held_folder = _collection(lib, "b", "ada.jpg")
    other = _collection(lib, "c", "ada.jpg")
    assert not collection_held(held_folder)

    sessions = held_folder / "sessions"
    sessions.mkdir()
    (sessions / "20261024T080000Z.json").write_text("{}")
    (sessions / "20261024T080000Z.lock").write_text("")
    assert not collection_held(held_folder)

    record = sessions / "20261024T091200Z"
    record.with_suffix(".json").write_text("{")
    with record.with_suffix(".lock").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        assert collection_held(held_folder)
        assert not collection_held(other)
    assert not collection_held(held_folder)


@pytest.mark.spec_exempt(
    "structural: a run is held by a live session beside its runs root"
)
def test_a_run_is_held_by_a_session_beside_its_runs_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plain = tmp_path / "plain"
    collection = _collection(tmp_path / "lib", "b", "ada.jpg")
    unheld = tmp_path / "unheld"
    in_plain = Run("plain", plain / "runs" / "plain")
    in_collection = _run(collection, "ada.jpg")
    in_unheld = Run("unheld", unheld / "runs" / "unheld")
    here = tmp_path / "here"
    here.mkdir()
    relative = Run("id", Path("id"))
    monkeypatch.chdir(here)

    def lock(folder: Path) -> Path:
        record = folder / "sessions" / "20261024T091200Z"
        record.parent.mkdir(parents=True)
        record.with_suffix(".json").write_text("{}")
        return record.with_suffix(".lock")

    lock(unheld).write_text("")
    assert not render_running(in_unheld)

    with (
        lock(plain).open("w") as held_plain,
        lock(collection).open("w") as held_collection,
        lock(tmp_path).open("w") as held_beside,
    ):
        for held in (held_plain, held_collection, held_beside):
            fcntl.flock(held, fcntl.LOCK_EX)
        assert render_running(in_plain)
        assert render_running(in_collection)
        assert render_running(relative)
        assert not render_running(in_unheld)
    assert not render_running(in_plain)
    assert not render_running(relative)
