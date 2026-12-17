"""The pipeline's own entry point: its verbs, its refusals, and its import guard.

This is the only entry point, so the rule below has exactly one subject and the
guard that holds it lives here, beside the falsification that keeps it honest.

**The runtime is not stdlib-only, which makes the guard more load-bearing, not
less.** onnxruntime, numpy, Pillow, fastapi and uvicorn are declared dependencies,
because the local tagger runs on every `caption` and `uv sync` strips an extra it
is never told about. What the architecture actually rests on is this claim: **the
entry point imports no third-party package at module scope** (D20). `wd14.py`'s
three imports are function-local and `interface/ui/__init__.py` keeps FastAPI off
the graph the same way, which is why `isekai show` works on a checkout that has
provisioned nothing. With the packages installed by default, a module-scope import
resolves rather than failing, so this guard is what catches one appearing here;
`tests/test_wd14.py`'s source scan also catches one in `boundary/wd14.py`.
"""

import argparse
import fcntl
import io
import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from isekai.boundary import ollama, provision
from isekai.boundary.comfy import TransportFailure
from isekai.boundary.wd14 import REMEDY, LocalTagger
from isekai.foundation.artifacts import (
    APPROVED_FILE,
    DRAFT_FILE,
    SESSIONS,
    SHEET_FILE,
    read,
)
from isekai.foundation.caption_config import load_caption_config
from isekai.foundation.flow import (
    FLOWS_DIR,
    MANIFEST_NAME,
    SIBLINGS,
    Schema,
    load_flow,
    tracked_flows,
)
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    PHOTO,
    RUNS_ROOT,
    Kind,
    Run,
    StageFailure,
    assign,
    open_run,
)
from isekai.interface import ui, wiring
from isekai.interface.cli import (
    VERBS,
    _flows_for,
    _per_item,
    build_parser,
    dispatch,
    main,
)
from isekai.interface.run_view import report
from isekai.interface.ui import library
from isekai.interface.wiring import Wiring, reader_for, wiring_from
from isekai.pipeline.caption import FakeReader, OllamaReader
from isekai.pipeline.generate import prompt_artifact
from isekai.pipeline.review import (
    ENCODER_WINDOW,
    approve,
    estimate_tokens,
    review,
    save_draft,
    token_budget,
)
from isekai.pipeline.tagging import FakeTagger, OllamaTagger
from isekai.shared.vocabulary import Vocabulary, read_tags
from tests.conftest import CSV, snapshot, tree
from tests.fakes import READER, FakeComfyClient, stub_comfy
from tests.images import jpeg_bytes
from tests.stages import (
    FIELD_MAP,
    Always,
    fake_wd14,
    rendered_image,
    runs_flag,
    sheet,
    write_wd14,
)
from tests.transports import FakeTransport

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_VERBS = (
    "import",
    "assign",
    "caption",
    "tag",
    "sheet",
    "prepare",
    "review",
    "approve",
    "draft",
    "discard",
    "generate",
    "render",
    "show",
    "ui",
    "compare",
    "migrate",
    "ink",
    "edit",
    "video",
)


def _module(*args: str) -> subprocess.CompletedProcess[str]:
    """Invoke `python -m isekai` the way an operator does, and capture everything."""
    return subprocess.run(
        [sys.executable, "-m", "isekai", *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )


def _wiring(tmp_path: Path, flows_dir: Path | None = None) -> Wiring:
    """Return an offline wiring, optionally pointed at a scratch flows root."""
    from isekai.foundation.flow import FLOWS_DIR

    return Wiring(
        reader=Always(FakeReader()),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=None,
        vocabulary=lambda: Vocabulary("v", "r" * 40, "d" * 64, read_tags(CSV)),
        field_map=lambda _: FIELD_MAP,
        runs_root=tmp_path / "runs",
        flows_dir=flows_dir or FLOWS_DIR,
        out=io.StringIO(),
        err=io.StringIO(),
    )


def _two_flows(tmp_path: Path) -> Path:
    """Return a scratch flows root tracking `summon-anime-wai` and a copy beside it."""
    source = load_flow("summon-anime-wai").path
    root = tmp_path / "two-flows"
    for name in ("summon-anime-wai", "other-v1"):
        directory = root / name
        directory.mkdir(parents=True)
        manifest = json.loads((source / MANIFEST_NAME).read_text())
        manifest["flow"] = name
        (directory / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
        for sibling in SIBLINGS:
            (directory / sibling).write_bytes((source / sibling).read_bytes())
    return root


def _flows_a_and_b(tmp_path: Path) -> Path:
    """Return a flows root of `flow-a` and `flow-b`, copies of `summon-anime-wai`."""
    source = load_flow("summon-anime-wai").path
    root = tmp_path / "flows-a-and-b"
    for name in ("flow-a", "flow-b"):
        directory = root / name
        directory.mkdir(parents=True)
        manifest = json.loads((source / MANIFEST_NAME).read_text())
        manifest["flow"] = name
        (directory / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
        for sibling in SIBLINGS:
            (directory / sibling).write_bytes((source / sibling).read_bytes())
    return root


def _cli_args(
    verb: str, target: str, tmp_path: Path, *, flow: list[str]
) -> argparse.Namespace:
    """Return a parsed command line for one verb over one target."""
    flags = [item for name in flow for item in ("--flow", name)]
    return build_parser().parse_args([verb, *flags, target])


def _stdlib_import(statement: str) -> subprocess.CompletedProcess[str]:
    """Run one import under `-S`, with the repository on the path and nothing else.

    The mechanism is `-S`, chosen over an AST walk against `sys.stdlib_module_names`
    because it was verified to work here: inside this uv venv, `-S` leaves no
    site-packages on `sys.path` at all, so a third-party import anywhere in the
    graph raises rather than resolving. Spelled once, because the guards below and
    the falsification that keeps them honest must run under identical conditions --
    a falsification that differs from what it falsifies proves nothing.
    """
    return subprocess.run(
        [sys.executable, "-S", "-c", statement],
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        cwd=ROOT,
    )


@pytest.mark.spec("cli:pipeline-surface:verbs-are-subcommands")
def test_the_verbs_are_the_ones_the_change_declares() -> None:
    assert tuple(name for name, _ in VERBS) == EXPECTED_VERBS


@pytest.mark.spec("cli:pipeline-surface:verbs-are-subcommands")
@pytest.mark.parametrize("verb", EXPECTED_VERBS)
def test_each_verb_is_reachable_as_a_subcommand(verb: str) -> None:
    # `compare` takes a collection directory, `render` its runs, `import` a
    # collection and its files, `draft` a flow and images, `discard` an image,
    # `prepare` cells, `ink` an image and its layer, `edit` an edit, a render and its
    # composite, `video` an image and its prompt; `ui` and `migrate` take nothing.
    own = {
        "video": ["outputs/001/7.png", "--prompt", "she turns her head"],
        "ink": ["photo.jpg", "layer.png"],
        "edit": ["tattoo-wai", "outputs/001/7.png", "--composite", "composite.png"],
        "import": ["--collection", "collection", "photo.jpg"],
        "prepare": ["r1/summon-anime-wai"],
        "draft": ["--flow", "summon-anime-wai", "outputs/001/7.png"],
        "discard": ["outputs/001/7.png"],
        "show": [],
        "ui": [],
        "compare": ["collection"],
        "render": ["runs", "summon-anime-wai=1"],
        "migrate": [],
    }
    flag = own.get(verb, ["--flow", "summon-anime-wai"])

    assert build_parser().parse_args([verb, *flag]).verb == verb


@pytest.mark.spec("cli:pipeline-surface:verbs-are-subcommands")
def test_the_help_lists_every_verb() -> None:
    result = _module("--help")

    assert result.returncode == 0, result.stderr
    for verb in EXPECTED_VERBS:
        assert verb in result.stdout


@pytest.mark.spec("cli:pipeline-surface:unknown-verb-is-refused")
def test_an_unknown_verb_is_refused_before_any_work_begins() -> None:
    result = _module("frobnicate")

    assert result.returncode != 0
    assert "invalid choice: 'frobnicate'" in result.stderr


@pytest.mark.spec("cli:pipeline-surface:unknown-verb-is-refused")
def test_the_refusal_lists_the_verbs_that_are_available() -> None:
    result = _module("frobnicate")

    for verb in EXPECTED_VERBS:
        assert verb in result.stderr


@pytest.mark.spec("cli:pipeline-surface:unknown-verb-is-refused")
def test_no_verb_at_all_is_refused_too(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exited:
        build_parser().parse_args([])

    assert exited.value.code == 2
    assert "the following arguments are required: verb" in capsys.readouterr().err


@pytest.mark.spec("cli:pipeline-surface:entry-point-is-stdlib-only")
def test_the_pipeline_entry_point_imports_with_site_packages_off_the_path() -> None:
    # The whole entry point's module-scope graph, walked by the interpreter with
    # nowhere to resolve a wheel from. `onnxruntime` and `fastapi` are installed
    # in this environment, so only `-S` distinguishes a function-local import
    # from a module-scope one here.
    result = _stdlib_import("import isekai.__main__")

    assert result.returncode == 0, result.stderr


@pytest.mark.spec("cli:pipeline-surface:entry-point-is-stdlib-only")
def test_the_run_directory_module_imports_with_site_packages_off_the_path() -> None:
    result = _stdlib_import("import isekai.foundation.run")

    assert result.returncode == 0, result.stderr


@pytest.mark.spec_exempt(
    "structural: the two guards above prove nothing unless -S really refuses"
)
def test_the_stdlib_guard_would_actually_catch_a_third_party_import() -> None:
    # A check that cannot fail is not a check. If `-S` ever stopped removing
    # site-packages, the two guards above would pass for the wrong reason and an
    # accidental wheel in `python -m isekai`'s import graph would ship silently.
    #
    # **It names a declared dependency for readability, not for reach.** Both
    # `pytest` and `onnxruntime` resolve from the same site-packages, so either
    # would go red the moment `-S` stopped removing it -- this is not a stronger
    # probe than an `import pytest`, only a clearer one about which wheels the
    # guards above exist to exclude.
    result = _stdlib_import("import onnxruntime")

    assert result.returncode != 0
    assert "No module named 'onnxruntime'" in result.stderr


@pytest.mark.spec("cli:pipeline-surface:verbs-are-subcommands")
def test_parsing_a_verb_succeeds() -> None:
    assert main(["show"]) == 0


# --- the flow selection --------------------------------------------------------

STAGE_VERBS = ("sheet", "review", "approve", "generate")


@pytest.mark.spec("cli:flow-selection:a-stage-verb-requires-a-flow")
@pytest.mark.parametrize("verb", ("assign", *STAGE_VERBS))
def test_a_stage_verb_without_a_flow_is_refused(
    verb: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exited:
        build_parser().parse_args([verb, "ada.jpg"])

    err = capsys.readouterr().err
    assert exited.value.code == 2
    assert "the following arguments are required: --flow" in err
    for name in tracked_flows(FLOWS_DIR):
        assert name in err


@pytest.mark.spec("cli:flow-selection:a-stage-verb-requires-a-flow")
def test_the_refusal_lists_the_flows_this_build_tracks(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)

    with pytest.raises(Refusal) as refused:
        _flows_for(build_parser().parse_args(["review", "--flow", "nope"]), wired)

    assert "summon-anime-wai" in str(refused.value)


@pytest.mark.spec("cli:flow-selection:the-flag-is-repeatable")
def test_naming_two_flows_in_one_invocation_keeps_both() -> None:
    parsed = build_parser().parse_args(
        ["generate", "--flow", "summon-anime-wai", "--flow", "summon-anime-wai-2"]
    )

    assert parsed.flows == ["summon-anime-wai", "summon-anime-wai-2"]


@pytest.mark.spec("cli:generate-signature:a-count-or-seed-out-of-range-is-refused")
@pytest.mark.parametrize(
    ("flag", "value", "message"),
    [
        ("--count", "0", "a render count below 1 renders nothing"),
        ("--count", "-1", "a render count below 1 renders nothing"),
        ("--count", "x", "is not an integer"),
        ("--seed", "x", "is not an integer"),
        ("--seed", "-1", "is outside the sampler's unsigned 64-bit range"),
        (
            "--seed",
            "18446744073709551616",
            "is outside the sampler's unsigned 64-bit range",
        ),
    ],
)
def test_a_count_or_a_seed_out_of_range_is_refused_at_parse_time(
    flag: str, value: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exited:
        build_parser().parse_args(
            ["generate", "--flow", "summon-anime-wai", flag, value]
        )

    assert exited.value.code == 2
    assert message in capsys.readouterr().err
    accepted = build_parser().parse_args(
        ["generate", "--flow", "summon-anime-wai", flag, "7"]
    )
    assert (accepted.count, accepted.seeds) in [(7, None), (None, [7])]


@pytest.mark.spec("cli:render-limit:below-one-second-is-refused-at-parse-time")
@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("0", "a session limit below 1s ends at once"),
        ("-1", "a session limit below 1s ends at once"),
        ("x", "is not an integer"),
    ],
)
def test_a_limit_below_one_second_is_refused_at_parse_time(
    value: str, message: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exited:
        build_parser().parse_args(["render", "--limit", value, str(tmp_path)])

    assert exited.value.code == 2
    assert message in capsys.readouterr().err
    accepted = build_parser().parse_args(["render", "--limit", "90", str(tmp_path)])
    assert accepted.limit == 90


@pytest.mark.spec("ui:library:the-verb-takes-no-arguments")
@pytest.mark.parametrize(
    "extra",
    [["--flow", "summon-anime-wai"], ["0d4b7e6fb2a8_ada"], ["--runs", "elsewhere"]],
    ids=["a-flow", "an-input", "a-runs-root"],
)
def test_the_serving_verb_refuses_a_flow_an_input_or_a_runs_root(
    extra: list[str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit) as exited:
        build_parser().parse_args(["ui", *extra])

    assert exited.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err
    args = build_parser().parse_args(["ui", "--port", "9000"])
    assert (args.port, args.photos, args.runs) == (9000, [], RUNS_ROOT)

    # The verb serves on that port and answers with the surface's exit status.
    ports: list[int] = []

    def serving(wired: Wiring, port: int) -> int:
        ports.append(port)
        return 7

    monkeypatch.setattr(ui, "serve", serving)
    assert dispatch(args, _wiring(tmp_path)) == 7
    assert ports == [9000]


@pytest.mark.spec("cli:flow-selection:the-flag-is-repeatable")
def test_no_named_flow_is_silently_dropped(tmp_path: Path) -> None:
    # With a single-string flag, a second `--flow` would overwrite the first and
    # the invocation would act on one of the two without saying so.
    wired = _wiring(tmp_path, flows_dir=_two_flows(tmp_path))
    parsed = build_parser().parse_args(
        ["review", "--flow", "summon-anime-wai", "--flow", "other-v1"]
    )

    assert list(_flows_for(parsed, wired)) == ["summon-anime-wai", "other-v1"]


@pytest.mark.spec("cli:flow-selection:every-stage-verb-accepts-it")
@pytest.mark.parametrize("verb", STAGE_VERBS)
def test_every_stage_verb_accepts_the_flag(verb: str) -> None:
    parsed = build_parser().parse_args([verb, "--flow", "summon-anime-wai"])

    assert parsed.flows == ["summon-anime-wai"]


@pytest.mark.spec("cli:flow-selection:the-photographs-verbs-refuse-a-flow")
@pytest.mark.parametrize(
    ("verb", "writes"), [("caption", "prose"), ("tag", "tags")], ids=["caption", "tag"]
)
def test_the_photographs_verbs_refuse_a_flow(
    tmp_path: Path, verb: str, writes: str
) -> None:
    wired = _wiring(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    runs = tmp_path / "elsewhere"
    parsed = build_parser().parse_args(
        [verb, "--flow", "summon-anime-wai", "--runs", str(runs), "--new-version"]
        + ["--progress", "json", str(photo)]
    )

    status = dispatch(parsed, wired)

    assert status == 1
    assert isinstance(wired.err, io.StringIO)
    assert wired.err.getvalue() == (
        f"refused: `{verb}` takes no --flow: it writes the photograph's {writes}, "
        f"which every flow reads; run `python -m isekai {verb} --runs {runs} "
        f"--new-version {photo}`\n"
    )
    assert not (tmp_path / "runs").exists()
    assert not runs.exists()


@pytest.mark.spec_exempt("structural: the table's miss is reached by no verb")
def test_per_item_refuses_a_verb_that_is_no_stage(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    work = _per_item("draft", argparse.Namespace(progress="json"), wired, {}, [])

    with pytest.raises(Refusal) as refused:
        work(str(photo))

    assert str(refused.value) == "'draft' is not a stage this build runs"
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue() == ""


@pytest.mark.spec_exempt("structural: the table's miss is reached by no verb")
def test_per_item_opens_the_run_before_it_refuses_a_verb(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    work = _per_item("draft", argparse.Namespace(progress="json"), wired, {}, [])

    with pytest.raises(Refusal) as refused:
        work(str(tmp_path / "nobody.jpg"))

    assert "is not a stage this build runs" not in str(refused.value)
    assert "is neither a photograph on disk nor a run" in str(refused.value)


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_per_item_defaults_new_version_to_false(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    work = _per_item("caption", argparse.Namespace(progress=None), wired, {}, [])

    work(str(photo))
    work(str(photo))

    run = open_run(photo, wired.runs_root)
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue().splitlines()[1:] == [
        f"{run.id}: caption is already complete"
    ]


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
@pytest.mark.parametrize(
    ("verb", "named"),
    [("caption", [None]), ("sheet", ["summon-anime-wai", "control-anime-wai"])],
    ids=["a-photographs-verb-names-no-flow", "a-flows-verb-names-each-flow"],
)
def test_per_item_reports_an_unopened_run_once_for_each_name(
    tmp_path: Path, verb: str, named: list[str | None]
) -> None:
    wired = _wiring(tmp_path)
    flows = {
        name: load_flow(name) for name in ("summon-anime-wai", "control-anime-wai")
    }
    work = _per_item(verb, argparse.Namespace(progress="json"), wired, flows, [])
    nobody = str(tmp_path / "nobody.jpg")

    with pytest.raises(Refusal) as refused:
        work(nobody)

    assert _lines(wired) == [
        {
            "run": nobody,
            **({} if name is None else {"flow": name}),
            "stage": verb,
            "state": "refused",
            "message": str(refused.value),
        }
        for name in named
    ]


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_per_item_prints_the_run_a_show_reads(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    (run,) = _photographs(tmp_path, wired.runs_root, (640, 480))
    work = _per_item("show", argparse.Namespace(progress=None), wired, {}, [])

    work(run.id)

    expected = "".join(f"{line}\n" for line in report(run, wired.flows_dir))
    assert expected
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue() == expected


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_per_item_says_a_removed_flow_of_an_unopened_run_is_not_assigned(
    tmp_path: Path,
) -> None:
    wired = _wiring(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    flows = {
        name: load_flow(name) for name in ("summon-anime-wai", "control-anime-wai")
    }
    work = _per_item(
        "assign", argparse.Namespace(progress=None, remove=True), wired, flows, []
    )

    work(str(photo))

    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue().splitlines() == [
        f"{photo}: {name} is not assigned" for name in flows
    ]
    assert list(wired.runs_root.glob("*")) == []


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_tag_says_what_each_tagger_wrote(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))

    assert dispatch(build_parser().parse_args(["tag", str(photo)]), wired) == 0

    run = open_run(photo, wired.runs_root)
    assert isinstance(wired.out, io.StringIO)
    said = wired.out.getvalue().splitlines()
    assert [line.split(" wrote ")[0] for line in said] == [
        f"{run.id}: wd14",
        f"{run.id}: tags",
    ]


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_review_discard_says_which_draft_it_deleted(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    (run,) = _photographs(tmp_path, tmp_path / "runs", (640, 480))
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")
    wired = _wiring(tmp_path)
    parsed = build_parser().parse_args(
        ["review", "--flow", "summon-anime-wai", "--discard", run.id]
    )

    assert dispatch(parsed, wired) == 0

    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue() == (
        f"{run.id}: review discarded summon-anime-wai/001.draft.json\n"
    )


@pytest.mark.spec_exempt("structural: pins the lines `_per_item` prints itself")
def test_approve_says_what_it_wrote_and_what_a_cancel_left(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    (run,) = _photographs(tmp_path, tmp_path / "runs", (640, 480))
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")

    def said(*flags: str) -> str:
        wired = _wiring(tmp_path)
        argv = ["approve", "--flow", "summon-anime-wai", *flags, run.id]
        assert dispatch(build_parser().parse_args(argv), wired) == 0
        assert isinstance(wired.out, io.StringIO)
        return wired.out.getvalue()

    assert said("--cancel") == (
        f"{run.id}: approve has nothing to cancel in summon-anime-wai; "
        "it is at its draft 001.draft.json\n"
    )
    assert said() == f"{run.id}: approve wrote 001.approved.json\n"
    assert said("--cancel") == (
        f"{run.id}: approve cancelled summon-anime-wai, back to 001.draft.json\n"
    )


@pytest.mark.spec("cli:flow-selection:every-stage-verb-accepts-it")
def test_the_inspection_verb_is_the_only_one_that_does_not_take_it() -> None:
    result = _module("show", "--flow", "summon-anime-wai")

    assert result.returncode != 0
    assert "--flow" in result.stderr


@pytest.mark.spec("cli:flow-selection:an-untracked-flow-is-refused")
def test_an_untracked_flow_is_refused_naming_it(tmp_path: Path) -> None:
    wired = _wiring(tmp_path)
    parsed = build_parser().parse_args(["generate", "--flow", "summon-v9"])

    with pytest.raises(Refusal) as refused:
        _flows_for(parsed, wired)

    message = str(refused.value)
    assert "summon-v9" in message
    assert "summon-anime-wai" in message


@pytest.mark.spec("cli:flow-selection:an-untracked-flow-is-refused")
def test_an_untracked_flow_is_refused_before_any_run_is_opened(tmp_path: Path) -> None:
    # At `generate` the flow's first use is after a photograph has been uploaded,
    # so resolving the name at selection is what keeps the refusal free.
    err = io.StringIO()
    wired = _wiring(tmp_path)
    wired.err = err
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    parsed = build_parser().parse_args(["generate", "--flow", "summon-v9", str(photo)])

    status = dispatch(parsed, wired)

    assert status == 1
    assert not (tmp_path / "runs").exists()
    assert "summon-v9" in err.getvalue()


# --- resolution: the config names the model -----------------------------------


@pytest.mark.spec("caption:selection:an-unreachable-model-is-refused")
@pytest.mark.usefixtures("model_records")
def test_a_model_this_build_cannot_reach_refuses_naming_it_and_the_remedy(
    tmp_path: Path,
) -> None:
    """The refusal fires at the first call, not at resolution.

    There is no unknown-implementation case to refuse -- a one-entry registry
    has no key to miss. What the config can still get wrong is the **model**, and
    an alias that was never created is the failure that will actually happen. It
    is named where it is discovered: at the call, by `ollama.py`, with the one
    command that fixes it.
    """
    reader = reader_for()
    assert isinstance(reader, OllamaReader)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))

    with pytest.raises(Refusal) as refused:
        OllamaReader(
            model=READER,
            transport=FakeTransport(payload={"error": "not found"}, status=404),
        ).read(photo, "brief", tmp_path)

    message = str(refused.value)
    assert repr(READER) in message
    assert f"ollama create {READER}" in message


@pytest.mark.spec("caption:selection:the-config-names-the-model")
def test_the_implementation_the_artifacts_record_is_the_one_the_adapter_names() -> None:
    """The duplication between the record and the adapter cannot drift.

    With one implementation there is no string to key a registry on, so no table
    has to equal `Reading.implementation`. The property such a table would protect
    is asserted directly: what a caption's producer records is what the adapter
    calls itself.
    """
    assert OllamaReader(model="r").implementation == "ollama"


@pytest.mark.spec("caption:selection:the-config-names-the-model")
@pytest.mark.spec("tagging:independence:the-hosted-tagger-runs-the-readers-model")
def test_a_flow_resolves_to_a_reader_running_the_configured_model() -> None:
    reader = reader_for()

    assert isinstance(reader, OllamaReader)
    assert reader.model == load_caption_config().model

    # A model no constant could fake: both seams read the config, not an alias.
    configured = replace(load_caption_config(), model="a-reader")

    configured_reader = wiring.reader_for(config=lambda: configured)
    configured_tagger = wiring.hosted_tagger_for(config=lambda: configured)

    assert isinstance(configured_reader, OllamaReader)
    assert isinstance(configured_tagger, OllamaTagger)
    assert configured_reader.model == configured_tagger.model == "a-reader"


@pytest.mark.spec("caption:reachability:the-check-fires-at-first-call")
def test_composing_a_wiring_contacts_no_host_and_looks_up_no_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing is constructed until a verb asks, so no check can fire here.

    Composing a wiring resolves nothing, so a machine with no Ollama running and
    no alias created still composes one. `shutil.which` and the transport both
    raise, and it still succeeds.
    """

    def unreachable(*args: object, **kwargs: object) -> object:
        raise AssertionError("something was reached at composition time")

    monkeypatch.setattr("shutil.which", unreachable)
    monkeypatch.setattr("urllib.request.urlopen", unreachable)
    stub_comfy(monkeypatch, unreachable)
    monkeypatch.setattr(ollama, "_verified_build", unreachable)

    wired = wiring_from(runs=tmp_path / "runs")

    assert wired.reader is not None


@pytest.mark.spec_exempt(
    "structural: twin of "
    "test_composing_a_wiring_contacts_no_host_and_looks_up_no_binary"
)
def test_the_wirings_reader_reaches_the_model_record_when_it_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unreachable(*args: object, **kwargs: object) -> object:
        raise AssertionError("the model record was read")

    monkeypatch.setattr(ollama, "_verified_build", unreachable)
    wired = wiring_from(runs=tmp_path / "runs")
    assert wired.reader is not None

    with pytest.raises(AssertionError, match="the model record was read"):
        wired.reader().read(tmp_path / "ada.jpg", "briefing", tmp_path)


@pytest.mark.spec_exempt(
    "structural: ISEKAI_WIRING names the factory wiring_from calls"
)
def test_a_named_factory_builds_the_wiring_after_the_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISEKAI_WIRING", "tests.e2e.wiring:fake")
    wired = wiring_from(runs=tmp_path / "runs")
    assert isinstance(wired.client, FakeComfyClient)
    assert wired.runs_root == tmp_path / "runs"
    with pytest.raises(Refusal, match="--runs"):
        wiring_from(runs=Path(__file__).resolve().parent.parent / "lib")


@pytest.mark.spec_exempt("structural: ISEKAI_WIRING without a factory refuses")
def test_a_named_wiring_without_a_factory_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ISEKAI_WIRING", "tests.e2e.wiring")
    with pytest.raises(Refusal, match="<module>:<factory>"):
        wiring_from(runs=tmp_path / "runs")
    monkeypatch.delenv("ISEKAI_WIRING")
    assert not isinstance(wiring_from(runs=tmp_path / "runs").client, FakeComfyClient)


@pytest.mark.spec("cli:resolution:uncomposed-seam-refuses-by-name")
def test_a_wiring_composed_without_a_reader_refuses_by_name(tmp_path: Path) -> None:
    """The ③-only front end's case: absent, not fabricated, and named when needed."""
    err = io.StringIO()
    wired = _wiring(tmp_path)
    wired.reader = None
    wired.err = err
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))

    status = dispatch(_cli_args("caption", str(photo), tmp_path, flow=[]), wired)

    assert status == 1
    assert "composed without a reader" in err.getvalue()


@pytest.mark.spec("cli:resolution:one-command-one-model")
def test_one_command_resolves_every_flow_on_the_configured_model(
    tmp_path: Path,
) -> None:
    reader = reader_for()

    assert isinstance(reader, OllamaReader)
    assert reader.model == load_caption_config().model


def _review_with_one_refusing(tmp_path: Path, refusing: str) -> tuple[int, Wiring]:
    """Review one photograph over two flows, the other alone holding a sheet."""
    root = _flows_a_and_b(tmp_path)
    wired = _wiring(tmp_path, flows_dir=root)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    run = open_run(photo, wired.runs_root)
    other = "flow-b" if refusing == "flow-a" else "flow-a"
    sheet(run, load_flow(other, root).schema, wired.vocabulary(), flow=other)
    status = dispatch(
        _cli_args("review", run.id, tmp_path, flow=["flow-a", "flow-b"]), wired
    )
    return status, wired


def _drafted(tmp_path: Path) -> list[str]:
    """Return the flows with a draft written, by name."""
    return sorted(
        path.parent.parent.name
        for path in (tmp_path / "runs").glob("*/*/review/001.draft.json")
    )


def _refused(wired: Wiring) -> list[str]:
    """Return the refusal lines `wired` printed."""
    assert isinstance(wired.err, io.StringIO)
    return [
        line
        for line in wired.err.getvalue().splitlines()
        if line.startswith("refused:")
    ]


@pytest.mark.spec("cli:flow-selection:one-flows-refusal-leaves-the-others")
def test_one_flows_refusal_leaves_the_others(tmp_path: Path) -> None:
    status, wired = _review_with_one_refusing(tmp_path, "flow-a")

    assert status == 1
    assert _drafted(tmp_path) == ["flow-b"]
    [refused] = _refused(wired)
    assert "flow-a" in refused and "flow-b" not in refused


@pytest.mark.spec_exempt(
    "structural: the named-first flow runs whatever the per-flow guard"
)
def test_a_refusal_after_the_first_flow_leaves_it_written(tmp_path: Path) -> None:
    status, wired = _review_with_one_refusing(tmp_path, "flow-b")

    assert status == 1
    assert _drafted(tmp_path) == ["flow-a"]
    [refused] = _refused(wired)
    assert "flow-b" in refused and "flow-a" not in refused


@pytest.mark.spec("sheet:superseded:a-newer-tag-list-is-named")
def test_sheet_prints_a_superseded_list_as_a_warning(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    write_wd14(run, version=2)
    wired = _wiring(tmp_path)

    status = dispatch(
        _cli_args("sheet", run.id, tmp_path, flow=["summon-anime-wai"]), wired
    )

    assert status == 0
    assert isinstance(wired.out, io.StringIO) and isinstance(wired.err, io.StringIO)
    assert wired.err.getvalue() == (
        f"warning: {run.id}/summon-anime-wai: sheet 001 was filled from "
        "photo/wd14/001.json, and photo/wd14/002.json is newer; run "
        f"`python -m isekai sheet --flow summon-anime-wai{runs_flag(run)} "
        f"--new-version {run.id}`\n"
    )
    assert f"{run.id}: sheet is already complete" in wired.out.getvalue()


@pytest.mark.spec("cli:progress:a-photographs-line-names-no-flow")
def test_a_photographs_progress_line_names_no_flow(tmp_path: Path) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    lines: list[dict[str, object]] = []
    for argv in (
        ["tag", "--progress", "json", str(photo)],
        ["caption", "--progress", "json", str(photo)],
        ["sheet", "--flow", "summon-anime-wai", "--progress", "json", str(photo)],
    ):
        wired = _wiring(tmp_path)
        assert dispatch(build_parser().parse_args(argv), wired) == 0
        assert isinstance(wired.out, io.StringIO)
        lines += [json.loads(line) for line in wired.out.getvalue().splitlines()]

    run = open_run(photo, tmp_path / "runs")
    assert lines == [
        {"run": run.id, "stage": "tag", "state": "start"},
        {"run": run.id, "stage": "tag", "state": "done"},
        {"run": run.id, "stage": "caption", "state": "start"},
        {"run": run.id, "stage": "caption", "state": "done"},
        {"run": run.id, "flow": "summon-anime-wai", "stage": "sheet", "state": "start"},
        {"run": run.id, "flow": "summon-anime-wai", "stage": "sheet", "state": "done"},
    ]


def _photographs(tmp_path: Path, runs: Path, *sizes: tuple[int, int]) -> list[Run]:
    """Open a run per size, each a photograph of that size, in order."""
    opened: list[Run] = []
    for number, (width, height) in enumerate(sizes):
        photo = tmp_path / f"p{number}.jpg"
        photo.write_bytes(jpeg_bytes(width, height))
        opened.append(open_run(photo, runs))
    return opened


def _prepared(wired: Wiring, *cells: str) -> int:
    """Run `prepare --progress json` over `cells` on `wired`."""
    argv = ["prepare", "--progress", "json", *cells]
    return dispatch(build_parser().parse_args(argv), wired)


def _lines(wired: Wiring) -> list[dict[str, object]]:
    """Return the JSON lines `wired` printed."""
    assert isinstance(wired.out, io.StringIO)
    return [json.loads(line) for line in wired.out.getvalue().splitlines()]


@pytest.mark.spec("cli:prepare:each-photograph-in-turn")
@pytest.mark.spec("cli:prepare:a-photograph-is-described-once")
def test_prepare_takes_each_photograph_in_turn(tmp_path: Path) -> None:
    wired = _wiring(tmp_path, flows_dir=_two_flows(tmp_path))
    first, second = _photographs(tmp_path, wired.runs_root, (1200, 900), (900, 1200))
    for run, flow in (
        (first, "summon-anime-wai"),
        (first, "other-v1"),
        (second, "summon-anime-wai"),
    ):
        assign(run, flow)

    status = _prepared(
        wired,
        f"{first.id}/summon-anime-wai",
        f"{second.id}/summon-anime-wai",
        f"{first.id}/other-v1",
    )

    def stages(run: Run, *flows: str) -> list[dict[str, object]]:
        steps = [{"stage": "tag"}, {"stage": "caption"}] + [
            {"flow": flow, "stage": "sheet"} for flow in flows
        ]
        return [
            {"run": run.id, **step, "state": state}
            for step in steps
            for state in ("start", "done")
        ]

    assert status == 0
    assert _lines(wired) == [
        *stages(first, "summon-anime-wai", "other-v1"),
        *stages(second, "summon-anime-wai"),
    ]


@pytest.mark.spec("cli:prepare:the-tagger-opens-once")
def test_prepare_opens_the_tagger_once(tmp_path: Path) -> None:
    opened: list[str] = []
    resolve = fake_wd14()

    def counting() -> LocalTagger:
        opened.append("tagger")
        return resolve()

    wired = replace(_wiring(tmp_path), tagger=counting)
    runs = _photographs(tmp_path, wired.runs_root, (1200, 900), (900, 1200))
    for run in runs:
        assign(run, "summon-anime-wai")

    status = _prepared(wired, *(f"{run.id}/summon-anime-wai" for run in runs))

    assert status == 0
    assert all((run.path / PHOTO / "wd14" / "001.json").is_file() for run in runs)
    assert opened == ["tagger"]
    # A tagger the build refuses is kept for the batch; one that failed in transit
    # is asked again by the next photograph. This holds `once`'s rule in
    # `docs/principles.md`, which no scenario of its own binds.
    for kind, openings, tagged in (
        ("permanent", 1, [False, False]),
        ("transient", 2, [False, True]),
    ):
        asked: list[str] = []
        place = tmp_path / kind
        place.mkdir()
        away = replace(_wiring(place), tagger=_failing_tagger(kind, asked))
        runs = _photographs(place, away.runs_root, (1200, 900), (900, 1200))
        for run in runs:
            assign(run, "summon-anime-wai")

        assert _prepared(away, *(f"{run.id}/summon-anime-wai" for run in runs)) == 1
        assert len(asked) == openings
        assert [
            (run.path / PHOTO / "wd14" / "001.json").is_file() for run in runs
        ] == tagged


def _failing_tagger(kind: Kind, asked: list[str]) -> Callable[[], LocalTagger]:
    """Return a tagger opener that fails with `kind` when first asked, then opens."""
    resolve = fake_wd14()

    def opening() -> LocalTagger:
        asked.append(kind)
        if len(asked) == 1:
            raise TransportFailure(kind, "the tagger's host is away")
        return resolve()

    return opening


@pytest.mark.spec("tagging:pin:the-label-index-and-the-model-are-verified-together")
def test_prepare_refuses_when_a_pin_does_not_match(tmp_path: Path) -> None:
    def swapped() -> LocalTagger:
        raise provision.DigestMismatch("wd14/model.onnx hashes to the wrong digest")

    wired = replace(
        _wiring(tmp_path), tagger=lambda: wiring.tagger_for(open_session=swapped)
    )
    [run] = _photographs(tmp_path, wired.runs_root, (1200, 900))
    assign(run, "summon-anime-wai")

    status = _prepared(wired, f"{run.id}/summon-anime-wai")

    assert status == 1
    assert any(REMEDY in line for line in _refused(wired))


@pytest.mark.spec("cli:prepare:an-unassigned-cell-refuses")
def test_prepare_refuses_a_cell_no_longer_assigned(tmp_path: Path) -> None:
    wired = _wiring(tmp_path, flows_dir=_two_flows(tmp_path))
    [run] = _photographs(tmp_path, wired.runs_root, (1200, 900))
    assign(run, "summon-anime-wai")

    status = _prepared(wired, f"{run.id}/other-v1", f"{run.id}/summon-anime-wai")

    assert status == 1
    assert not (run.path / "other-v1").exists()
    assert (run.path / "summon-anime-wai" / "sheets" / "001.json").is_file()
    other = [line for line in _lines(wired) if line.get("flow") == "other-v1"]
    [refused] = _refused(wired)
    assert [line["state"] for line in other] == ["refused"]
    assert other[0]["message"] == refused.removeprefix("refused: ")
    assert f"`python -m isekai assign --flow other-v1 --runs {wired.runs_root}" in (
        refused
    )


def _untagged_flows(tmp_path: Path) -> Path:
    """Return `_two_flows`' root with `other-v1` declaring it needs no tagger."""
    root = _two_flows(tmp_path)
    manifest = root / "other-v1" / MANIFEST_NAME
    document = json.loads(manifest.read_text())
    document["tagger"] = False
    manifest.write_text(json.dumps(document, indent=2) + "\n")
    return root


@pytest.mark.spec("cli:prepare:no-tagger-no-tag-step")
def test_prepare_leaves_out_tag_for_a_photograph_no_flow_tags(tmp_path: Path) -> None:
    opened: list[str] = []
    resolve = fake_wd14()

    def counting() -> LocalTagger:
        opened.append("tagger")
        return resolve()

    wired = replace(
        _wiring(tmp_path, flows_dir=_untagged_flows(tmp_path)), tagger=counting
    )
    untagged, tagged = _photographs(tmp_path, wired.runs_root, (1200, 900), (900, 1200))
    assign(untagged, "other-v1")
    assign(tagged, "summon-anime-wai")

    status = _prepared(
        wired, f"{untagged.id}/other-v1", f"{tagged.id}/summon-anime-wai"
    )

    assert status == 0
    stages = [
        (line["run"], line["stage"])
        for line in _lines(wired)
        if line["state"] == "done"
    ]
    assert stages == [
        (untagged.id, "caption"),
        (untagged.id, "sheet"),
        (tagged.id, "tag"),
        (tagged.id, "caption"),
        (tagged.id, "sheet"),
    ]
    assert not (untagged.path / PHOTO / "wd14").exists()
    assert (tagged.path / PHOTO / "wd14" / "001.json").is_file()
    assert opened == ["tagger"]


@pytest.mark.spec("cli:prepare:no-tagger-no-tag-step")
def test_prepare_tags_a_photograph_any_of_whose_flows_tags(tmp_path: Path) -> None:
    wired = _wiring(tmp_path, flows_dir=_untagged_flows(tmp_path))
    [run] = _photographs(tmp_path, wired.runs_root, (1200, 900))
    assign(run, "other-v1")
    assign(run, "summon-anime-wai")

    status = _prepared(wired, f"{run.id}/other-v1", f"{run.id}/summon-anime-wai")

    assert status == 0
    done = [line for line in _lines(wired) if line["state"] == "done"]
    assert [line["stage"] for line in done] == ["tag", "caption", "sheet", "sheet"]
    assert [line["flow"] for line in done if line["stage"] == "sheet"] == [
        "other-v1",
        "summon-anime-wai",
    ]
    assert (run.path / PHOTO / "wd14" / "001.json").is_file()


@pytest.mark.spec("cli:prepare:a-caption-refusal-leaves-the-sheets")
def test_prepare_sheets_a_photograph_whose_caption_refuses(tmp_path: Path) -> None:
    refusing = FakeReader(failure=StageFailure("permanent", "the reader declined"))
    wired = replace(
        _wiring(tmp_path, flows_dir=_untagged_flows(tmp_path)),
        reader=Always(refusing),
    )
    first, second = _photographs(tmp_path, wired.runs_root, (1200, 900), (900, 1200))
    for run in (first, second):
        assign(run, "other-v1")

    status = _prepared(wired, f"{first.id}/other-v1", f"{second.id}/other-v1")

    assert status == 1
    assert len(refusing.calls) == 2
    sheets = [
        (line["run"], line["state"])
        for line in _lines(wired)
        if line["stage"] == "sheet"
    ]
    assert sheets == [
        (first.id, "start"),
        (first.id, "done"),
        (second.id, "start"),
        (second.id, "done"),
    ]
    assert len(_refused(wired)) == 2
    assert all(
        (run.path / "other-v1" / "sheets" / "001.json").is_file()
        for run in (first, second)
    )


@pytest.mark.spec("cli:prepare:a-bad-cell-is-refused")
@pytest.mark.parametrize(
    ("bad", "says"),
    [
        pytest.param(
            "{run}", "{run}: not a cell; name one as <run-id>/<flow>", id="no-slash"
        ),
        pytest.param(
            "{run}/nope-v1",
            "nope-v1: not a flow this build tracks; the flows it carries are "
            "other-v1, summon-anime-wai",
            id="untracked",
        ),
        pytest.param(
            "missing/summon-anime-wai",
            "missing/summon-anime-wai: no run missing under {runs}; run "
            "`python -m isekai assign --flow summon-anime-wai --runs {runs} <photo>`",
            id="no-run",
        ),
    ],
)
def test_prepare_refuses_a_bad_cell_before_any_run_opens(
    tmp_path: Path, bad: str, says: str
) -> None:
    wired = _wiring(tmp_path, flows_dir=_two_flows(tmp_path))
    [run] = _photographs(tmp_path, wired.runs_root, (1200, 900))
    assign(run, "summon-anime-wai")
    before = snapshot(wired.runs_root)

    status = _prepared(
        wired,
        f"{run.id}/summon-anime-wai",
        bad.format(run=run.id),
    )

    assert status == 1
    [refused] = _refused(wired)
    assert refused.startswith(
        f"refused: {says.format(run=run.id, runs=wired.runs_root)}"
    )
    assert _lines(wired) == []
    assert snapshot(wired.runs_root) == before


@pytest.mark.spec("review:copy-from:the-source-is-another-tracked-flow")
def test_a_flow_named_as_its_own_approval_source_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    wired = _wiring(tmp_path)
    err = io.StringIO()
    wired.err = err
    parsed = build_parser().parse_args(
        ["approve", "--flow", "summon-anime-wai", "--from", "summon-anime-wai", "x"]
    )

    assert dispatch(parsed, wired) == 1

    assert err.getvalue().startswith("refused: summon-anime-wai: a flow is not")
    assert not (tmp_path / "runs").exists()


@pytest.mark.spec("cli:approve-cancel:each-run-on-its-own")
def test_approve_cancel_answers_each_run_on_its_own(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs = []
    for name in ("ada", "bo"):
        photo = tmp_path / f"{name}.jpg"
        photo.write_bytes(jpeg_bytes(640, 480 + len(runs)))
        run = open_run(photo, tmp_path / "runs")
        sheet(run, schema, vocabulary)
        review(run, "summon-anime-wai")
        approve(run, "summon-anime-wai", schema, vocabulary)
        runs.append(run)
    cancelled, rendered = runs
    prompt_artifact(rendered, load_flow("summon-anime-wai"), schema)
    wired = _wiring(tmp_path)
    err = io.StringIO()
    wired.err = err
    parsed = build_parser().parse_args(
        ["approve", "--flow", "summon-anime-wai", "--cancel", rendered.id, cancelled.id]
    )

    assert dispatch(parsed, wired) == 1

    review_of = cancelled.directory("summon-anime-wai", "review")
    assert sorted(path.name for path in review_of.iterdir()) == ["001.draft.json"]
    assert "summon-anime-wai/prompts/001.json came from it" in err.getvalue()
    assert (
        rendered.directory("summon-anime-wai", "review") / "001.approved.json"
    ).exists()

    # A copy's cancel deletes it; a flow at its draft has nothing to cancel.
    sheet(rendered, schema, vocabulary, flow="control-anime-wai")
    approve(
        rendered, "control-anime-wai", schema, vocabulary, source="summon-anime-wai"
    )
    assert isinstance(wired.out, io.StringIO)
    for flow, run in (("control-anime-wai", rendered), ("summon-anime-wai", cancelled)):
        again = ["approve", "--flow", flow, "--cancel", run.id]
        assert dispatch(build_parser().parse_args(again), wired) == 0
    said = wired.out.getvalue()
    assert (
        f"{rendered.id}: approve cancelled control-anime-wai, a copy, deleted" in said
    )
    assert f"{cancelled.id}: approve has nothing to cancel in summon-anime-wai" in said
    assert sorted(path.name for path in review_of.iterdir()) == ["001.draft.json"]


@pytest.mark.spec("cli:approve-cancel:a-running-render-refuses-it")
def test_approve_cancel_is_refused_under_a_runs_root_a_session_holds(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs = []
    for name, height in (("held", 480), ("free", 481)):
        photo = tmp_path / f"{name}.jpg"
        photo.write_bytes(jpeg_bytes(640, height))
        run = open_run(photo, tmp_path / name / "runs")
        sheet(run, schema, vocabulary)
        review(run, "summon-anime-wai")
        approve(run, "summon-anime-wai", schema, vocabulary)
        runs.append(run)
    held, free = runs
    record = tmp_path / "held" / SESSIONS / "20261024T091200Z"
    record.parent.mkdir()
    record.with_suffix(".json").write_text("{}")
    wired = _wiring(tmp_path)
    parsed = build_parser().parse_args(
        [
            "approve",
            "--flow",
            "summon-anime-wai",
            "--cancel",
            str(held.path),
            str(free.path),
        ]
    )

    with record.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert dispatch(parsed, wired) == 1

    held_review = held.directory("summon-anime-wai", "review")
    assert sorted(path.name for path in held_review.iterdir()) == ["001.approved.json"]
    free_review = free.directory("summon-anime-wai", "review")
    assert sorted(path.name for path in free_review.iterdir()) == ["001.draft.json"]
    assert isinstance(wired.err, io.StringIO)
    assert f"{held.path}: A render session is running." in wired.err.getvalue()


@pytest.mark.spec("field-map:excluded:approval-refuses-an-excluded-tag")
def test_approve_refuses_a_tag_the_wired_field_map_excludes(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    draft = review(run, "summon-anime-wai")
    assert draft is not None
    fields = {**read(draft, DRAFT_FILE)["fields"], "accessories": ["glasses"]}
    save_draft(run, "summon-anime-wai", fields)
    wired = _wiring(tmp_path)
    wired.field_map = lambda _: replace(FIELD_MAP, excluded=frozenset({"glasses"}))
    err = io.StringIO()
    wired.err = err
    parsed = build_parser().parse_args(
        ["approve", "--flow", "summon-anime-wai", run.id]
    )

    assert dispatch(parsed, wired) == 1

    assert "'glasses' in accessories" in err.getvalue()
    review_of = run.directory("summon-anime-wai", "review")
    assert sorted(path.name for path in review_of.iterdir()) == ["001.draft.json"]


@pytest.mark.spec("review:budget:a-sheet-past-the-window-only-assembled-warns")
def test_approve_warns_on_the_assembled_prompt_and_still_approves(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    draft = review(run, "summon-anime-wai")
    assert draft is not None
    every = list(vocabulary.counts)
    fields = {
        **read(draft, DRAFT_FILE)["fields"],
        "clothes": every,
        "accessories": every[:3],
    }
    save_draft(run, "summon-anime-wai", fields)
    assert (
        estimate_tokens(fields, schema)
        <= ENCODER_WINDOW
        < token_budget(fields, schema, load_flow("summon-anime-wai")).total
    )
    wired = _wiring(tmp_path)
    err = io.StringIO()
    wired.err = err
    parsed = build_parser().parse_args(
        ["approve", "--flow", "summon-anime-wai", run.id]
    )

    assert dispatch(parsed, wired) == 0

    assert "warning: " in err.getvalue()
    assert "the assembled prompt is about" in err.getvalue()
    review_of = run.directory("summon-anime-wai", "review")
    assert sorted(path.name for path in review_of.iterdir()) == ["001.approved.json"]


@pytest.mark.spec("cli:approve-cancel:not-beside-from")
def test_approve_cancel_beside_from_is_refused_before_any_run_is_read(
    tmp_path: Path,
) -> None:
    wired = _wiring(tmp_path)
    err = io.StringIO()
    wired.err = err
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    parsed = build_parser().parse_args(
        [
            "approve",
            "--flow",
            "control-anime-wai",
            "--from",
            "summon-anime-wai",
            "--cancel",
            str(photo),
        ]
    )

    assert dispatch(parsed, wired) == 1

    assert err.getvalue().startswith("refused: --cancel takes an approval back")
    assert not (tmp_path / "runs").exists()


@pytest.mark.spec("review:copy-from:the-source-is-another-tracked-flow")
def test_an_untracked_approval_source_is_refused_naming_the_flows_there_are(
    tmp_path: Path,
) -> None:
    wired = _wiring(tmp_path)
    err = io.StringIO()
    wired.err = err
    # A photograph, so a run would be opened if the source were checked late.
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    parsed = build_parser().parse_args(
        ["approve", "--flow", "summon-anime-wai", "--from", "summon-v9", str(photo)]
    )

    assert dispatch(parsed, wired) == 1

    assert not (tmp_path / "runs").exists()
    assert "summon-v9: not a flow this build tracks" in err.getvalue()


@pytest.mark.spec("review:copy-from:a-target-with-no-sheet-is-filled-first")
def test_approve_from_fills_a_target_with_no_sheet_first(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")
    approve(run, "summon-anime-wai", schema, vocabulary)
    argv = [
        "approve",
        "--flow",
        "control-anime-wai",
        "--from",
        "summon-anime-wai",
        str(photo),
    ]

    assert dispatch(build_parser().parse_args(argv), _wiring(tmp_path)) == 0

    assert run.directory("control-anime-wai", "sheets", "001.json").is_file()
    copied = run.directory("control-anime-wai", "review") / "001.approved.json"
    assert read(copied, APPROVED_FILE)["sheet"] == 1


CONJURE = "conjure-anime-wai"


def _two_approvals(
    tmp_path: Path, name: str, schema: Schema, vocabulary: Vocabulary
) -> Run:
    """Open a run whose summon holds approvals one and two, and conjure a sheet."""
    photo = tmp_path / f"{name}.jpg"
    photo.write_bytes(jpeg_bytes(640, 480 + len(name)))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    sheet(run, load_flow(CONJURE).schema, vocabulary, flow=CONJURE)
    review(run, "summon-anime-wai")
    approve(run, "summon-anime-wai", schema, vocabulary)
    draft = review(run, "summon-anime-wai", new_version=True)
    assert draft is not None
    body = json.loads(draft.read_text())
    body["fields"]["hair_silhouette"] = ["very long hair"]
    draft.write_text(json.dumps(body))
    approve(run, "summon-anime-wai", schema, vocabulary)
    return run


@pytest.mark.spec("cli:draft:another-flow-is-drafted-from-the-image")
def test_draft_writes_another_flow_from_the_images_approval_and_seed(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    run = _two_approvals(tmp_path, "ada", schema, vocabulary)
    image = rendered_image(run, 1, 7)
    argv = ["draft", "--flow", CONJURE, str(image)]
    out = io.StringIO()

    assert (
        dispatch(build_parser().parse_args(argv), replace(_wiring(tmp_path), out=out))
        == 0
    )

    assert out.getvalue() == f"draft wrote {run.id}/{CONJURE}/review/001.draft.json\n"
    draft = read(run.directory(CONJURE, "review") / "001.draft.json", DRAFT_FILE)
    first = read(
        run.directory("summon-anime-wai", "review") / "001.approved.json",
        APPROVED_FILE,
    )
    assert draft["fields"]["hair_silhouette"] == first["fields"]["hair_silhouette"]
    assert "drafted_from" not in draft["producer"]
    assert "image" not in draft["producer"]
    copy = run.directory(CONJURE, "sources") / "001.png"
    assert copy.read_bytes() == image.read_bytes()
    assert draft["renders"] == {"count": 1, "seeds": [7]}

    # A flow this build does not track is refused by name before an image is read.
    err = io.StringIO()
    unknown = ["draft", "--flow", "no-such-flow", str(image)]
    wired = replace(_wiring(tmp_path), err=err)

    assert dispatch(build_parser().parse_args(unknown), wired) == 1
    assert "no-such-flow: not a flow this build tracks" in err.getvalue()


@pytest.mark.spec("cli:discard:the-render-and-its-thumbnail-are-deleted")
@pytest.mark.spec("cli:discard:a-running-render-refuses-it")
def test_discard_deletes_the_render_and_its_thumbnail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lib = tmp_path / "lib"
    (lib / "b" / "sources").mkdir(parents=True)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, lib / "b" / "runs")
    image = rendered_image(run, 1, 7)
    own = f"7.{library._digest(image)}.jpg"
    cached = lib / ".cache" / run.digest / "summon-anime-wai" / "outputs" / "001"
    cached.mkdir(parents=True)
    (cached / own).write_bytes(b"jpg")
    (cached / "7.other.jpg").write_bytes(b"jpg")
    monkeypatch.chdir(tmp_path)
    wired = _wiring(tmp_path)
    argv = ["discard", str(image.relative_to(tmp_path))]

    # A render session holds the collection while it locks its record: nothing goes.
    record = lib / "b" / SESSIONS / "20261024T091200Z"
    record.parent.mkdir()
    record.with_suffix(".json").write_text("{}")
    with record.with_suffix(".lock").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        before = tree(lib)
        assert dispatch(build_parser().parse_args(argv), wired) == 1
        assert tree(lib) == before
    assert image.is_file() and (cached / own).is_file()
    assert (image.parent / "7.render.json").is_file()
    assert isinstance(wired.err, io.StringIO)
    assert f"refused: {image.relative_to(tmp_path)}: A render session" in (
        wired.err.getvalue()
    )

    assert dispatch(build_parser().parse_args(argv), wired) == 0

    assert not image.exists() and not (image.parent / "7.render.json").exists()
    assert not (cached / own).exists()
    # Another collection's thumbnail of the same seed stays.
    assert (cached / "7.other.jpg").is_file()
    group = f"{run.id}/summon-anime-wai/outputs/001"
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue().splitlines() == [
        f"discard deleted {group}/7.png",
        f"discard deleted {group}/7.render.json",
        f"discard deleted {group}",
        f"discard deleted .cache/{run.digest}/summon-anime-wai/outputs/001/{own}",
    ]


@pytest.mark.spec("cli:discard:a-session-beside-a-plain-runs-root-refuses-it")
def test_discard_is_refused_beside_a_session_under_a_plain_runs_root(
    tmp_path: Path,
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    image = rendered_image(run, 1, 7)
    record = tmp_path / SESSIONS / "20261024T091200Z"
    record.parent.mkdir()
    record.with_suffix(".json").write_text("{}")
    wired = _wiring(tmp_path)

    with record.with_suffix(".lock").open("w") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        before = tree(tmp_path)
        assert dispatch(build_parser().parse_args(["discard", str(image)]), wired) == 1
        assert tree(tmp_path) == before

    assert image.is_file()
    assert isinstance(wired.err, io.StringIO)
    assert f"refused: {image}: A render session" in wired.err.getvalue()


@pytest.mark.spec("cli:discard:the-last-render-takes-its-approval")
def test_discarding_the_last_render_takes_its_approval_with_it(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    lib = tmp_path / "lib"
    (lib / "b" / "sources").mkdir(parents=True)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, lib / "b" / "runs")
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")
    approve(run, "summon-anime-wai", schema, vocabulary)
    prompt_artifact(run, load_flow("summon-anime-wai"), schema)
    image = rendered_image(run, 1, 7)
    own = f"7.{library._digest(image)}.jpg"
    cached = lib / ".cache" / run.digest / "summon-anime-wai" / "outputs" / "001"
    cached.mkdir(parents=True)
    (cached / own).write_bytes(b"jpg")
    (cached / "7.other.jpg").write_bytes(b"jpg")
    wired = _wiring(tmp_path)

    assert dispatch(build_parser().parse_args(["discard", str(image)]), wired) == 0

    flow = f"{run.id}/summon-anime-wai"
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue().splitlines() == [
        f"discard deleted {flow}/outputs/001/7.png",
        f"discard deleted {flow}/outputs/001/7.render.json",
        f"discard deleted {flow}/outputs/001",
        f"discard deleted {flow}/prompts/001.json",
        f"discard deleted {flow}/review/001.approved.json",
        f"discard deleted {flow}/sheets/001.json",
        f"discard deleted {flow}/sheets",
        f"discard deleted {flow}/review",
        f"discard deleted {flow}/prompts",
        f"discard deleted {flow}/outputs",
        f"discard deleted .cache/{run.digest}/summon-anime-wai/outputs/001/{own}",
    ]
    assert list(run.directory("summon-anime-wai").iterdir()) == []
    # Another collection's thumbnail of the same photograph and seed stays.
    assert not (cached / own).exists() and (cached / "7.other.jpg").is_file()


@pytest.mark.spec("cli:discard:a-path-naming-no-render-is-refused")
def test_discard_of_a_path_naming_no_render_is_refused(tmp_path: Path) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sidecar = rendered_image(run, 1, 7).parent / "7.render.json"
    before = snapshot(run.path)
    wired = _wiring(tmp_path)

    assert dispatch(build_parser().parse_args(["discard", str(sidecar)]), wired) == 1

    assert isinstance(wired.err, io.StringIO)
    message = wired.err.getvalue()
    assert message.startswith(f"refused: {sidecar}: ")
    assert "<run>/<flow>/outputs/<NNN>/<seed>.png" in message
    assert "<run>/<flow>/outputs/<NNN>/<seed>.edit-<k>.png" in message
    assert "<run>/<flow>/outputs/<NNN>/<seed>.video-<k>.mp4" in message
    assert snapshot(run.path) == before

    # A video's path naming no video is refused the same way.
    absent = sidecar.with_name("7.video-1.mp4")
    wired = _wiring(tmp_path)

    assert dispatch(build_parser().parse_args(["discard", str(absent)]), wired) == 1

    assert isinstance(wired.err, io.StringIO)
    assert wired.err.getvalue().startswith(f"refused: {absent}: is not a video's path")
    assert snapshot(run.path) == before


@pytest.mark.spec("cli:discard:a-videos-path-discards-the-video")
def test_discard_of_a_videos_path_deletes_the_video_alone(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")
    approve(run, "summon-anime-wai", schema, vocabulary)
    image = rendered_image(run, 1, 7)
    record = image.with_name("7.video-1.json")
    record.write_text("{}")
    before = snapshot(run.path)
    wired = _wiring(tmp_path)
    clip = record.with_suffix(".mp4")

    assert dispatch(build_parser().parse_args(["discard", str(clip)]), wired) == 0

    deleted = f"{run.id}/summon-anime-wai/outputs/001/7.video-1.json"
    assert isinstance(wired.out, io.StringIO)
    assert wired.out.getvalue() == f"discard deleted {deleted}\n"
    del before[str(record.relative_to(run.path))]
    assert snapshot(run.path) == before


@pytest.mark.spec("cli:review-from:a-target-with-no-sheet-is-filled-first")
def test_draft_assigns_a_target_with_no_sheet_and_fills_it_from_the_source(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(640, 480))
    run = open_run(photo, tmp_path / "runs")
    sheet(run, schema, vocabulary)
    review(run, "summon-anime-wai")
    approve(run, "summon-anime-wai", schema, vocabulary)
    argv = ["draft", "--flow", CONJURE, str(rendered_image(run, 1, 7))]

    other_photo = tmp_path / "bo.jpg"
    other_photo.write_bytes(jpeg_bytes(900, 1200))
    other = open_run(other_photo, tmp_path / "runs")
    sheet(other, schema, vocabulary)
    review(other, "summon-anime-wai")
    approve(other, "summon-anime-wai", schema, vocabulary)
    batch = [*argv, str(rendered_image(other, 1, 8))]
    tags = other.directory(PHOTO, "wd14") / "001.json"
    intact = tags.read_bytes()
    tags.write_text("{}")
    before = {one.id: snapshot(one.path) for one in (run, other)}
    assert dispatch(build_parser().parse_args(batch), _wiring(tmp_path)) == 1
    assert {one.id: snapshot(one.path) for one in (run, other)} == before
    tags.write_bytes(intact)

    target = other.directory(CONJURE, "sheets") / "001.json"
    target.parent.mkdir(parents=True)
    target.write_text("{}")
    before = {one.id: snapshot(one.path) for one in (run, other)}
    assert dispatch(build_parser().parse_args(batch), _wiring(tmp_path)) == 1
    assert {one.id: snapshot(one.path) for one in (run, other)} == before

    assert dispatch(build_parser().parse_args(argv), _wiring(tmp_path)) == 0

    filled = read(run.directory(CONJURE, "sheets") / "001.json", SHEET_FILE)
    assert "tags_from" not in filled["producer"]
    assert (run.directory(CONJURE, "review") / "001.draft.json").is_file()
    assert sorted(child.name for child in run.directory(CONJURE).iterdir()) == [
        "review",
        "sheets",
        "sources",
    ]
