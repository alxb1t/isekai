"""Stage (4): assembly before the session, seeds, render, atomicity, idempotence.

Everything here runs against `FakeComfyClient`, the double that stands in for the
endpoint. No GPU, no network, and the assembly tests assert that positively: the
client records every call it is given, so "no endpoint was contacted" is a count
rather than a hope.
"""

import dataclasses
import http.client
import io
import json
import random
import re
import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path
from typing import Any

import pytest

import isekai.foundation.run as run_module
import isekai.pipeline.generate as generate_module
from isekai.boundary.comfy import ComfyClient, TransportFailure, read_runtime, unread
from isekai.boundary.comfy.client import TIMEOUT
from isekai.foundation.artifacts import (
    APPROVED_FILE,
    DRAFT_FILE,
    PROMPT_FILE,
    RENDER_FILE,
    Runtime,
    read,
)
from isekai.foundation.flow import (
    GRAPH_NAME,
    MANIFEST_NAME,
    MANIFEST_VERSION,
    SCHEMA_NAME,
    Choice,
    Flow,
    LoraChoice,
    Schema,
    graph_digest,
    load_flow,
    manifest_digest,
)
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    OUTPUTS,
    PROMPTS,
    Kind,
    Run,
    artifact_name,
    attempts,
    is_render,
    is_rendered,
    is_sidecar,
    open_run,
    record_failure,
    render_image,
    render_record,
    versions,
)
from isekai.interface.wiring import Wiring
from isekai.pipeline.caption import FakeReader
from isekai.pipeline.generate import (
    SEED_BITS,
    approved_artifact,
    approved_flows,
    build_graph,
    discard_render,
    draw_seeds,
    prepare,
    prompt_artifact,
    rendered_seeds,
    seeds_for,
    shortfall,
)
from isekai.pipeline.review import approve, review, save_draft
from isekai.pipeline.tagging import FakeTagger
from isekai.shared.image import MAX_TARGET_LONG_SIDE, photo_resolution
from isekai.shared.vocabulary import Vocabulary
from tests.conftest import snapshot
from tests.fakes import (
    FAKE_DEVICE,
    FAKE_SYSTEM,
    SESSION_IMAGE,
    FakeComfyClient,
    stub_comfy,
    url_of,
)
from tests.images import jpeg_bytes, jpeg_segment
from tests.stages import (
    FIELD_MAP,
    Always,
    caption,
    fake_wd14,
    reapprove,
    render,
    runs_flag,
    sheet,
)
from tests.transports import RefusingConnection

FLOW = "summon-anime-wai"


@pytest.fixture
def flow() -> Flow:
    """Return the one tracked flow."""
    return load_flow(FLOW)


def _run(
    tmp_path: Path,
    schema: Schema,
    vocabulary: Vocabulary,
    name: str = "ada",
    body: bytes | None = None,
) -> Run:
    """Return a run carried all the way to an approved sheet for `FLOW`."""
    photo = tmp_path / f"{name}.jpg"
    # Different bytes per name: the same bytes are the same run, by design.
    photo.write_bytes(body or jpeg_bytes(1200, 900 + 8 * len(name)))
    made = open_run(photo, tmp_path / "runs")
    caption(made, FakeReader(prose="Brown hair, brown eyes."))
    sheet(
        made,
        schema,
        vocabulary,
    )
    review(made, FLOW)
    approve(made, FLOW, schema, vocabulary)
    return made


@pytest.fixture
def run(tmp_path: Path, schema: Schema, vocabulary: Vocabulary) -> Run:
    """Return a run with an approved sheet for `FLOW`."""
    return _run(tmp_path, schema, vocabulary)


FEWER = "fewer-roles-v1"


def _fewer_roles_flow(tmp_path: Path) -> Flow:
    """Return a flow declaring the four required roles and none of the seven.

    **It is a `tmp_path` scratch and never a directory in `flows/`.** Anything in
    `flows/` becomes a product flow: pinned, bound into the provisioning union,
    selectable, and undeletable under the append-only rule.
    """
    source = load_flow(FLOW)
    root = tmp_path / "scratch-flows" / FEWER
    root.mkdir(parents=True)
    graph = {
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": "committed"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": "committed"}},
        "9": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": 512, "height": 512, "batch_size": 1},
        },
        "10": {
            "class_type": "KSampler",
            "inputs": {
                "seed": 0,
                "steps": 1,
                "cfg": 1,
                "sampler_name": "euler",
                "scheduler": "normal",
                "denoise": 1.0,
            },
        },
    }
    manifest = {
        "flow": FEWER,
        "manifest_version": MANIFEST_VERSION,
        # No photograph. The four roles below are the whole of what it patches.
        "inputs": ["sheet"],
        "vocabulary": dict(source.vocabulary),
        "prompt": dict(source.prompt),
        "dials": {
            "cfg": 5,
            "steps": 28,
            "sampler_name": "euler_ancestral",
            "scheduler": "normal",
            "denoise": 1.0,
        },
        "nodes": {"positive": "3", "negative": "4", "latent": "9", "sampler": "10"},
        "models": [],
        "model_choices": [{"id": "wai-v17", "label": "WAI-illustrious v17"}],
        "draft": {"replace": {}, "add": {}, "drop": {}},
        "tagger": True,
    }
    (root / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
    (root / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    (root / SCHEMA_NAME).write_bytes((source.path / SCHEMA_NAME).read_bytes())
    return load_flow(FEWER, root.parent)


def _run_for_fewer(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> tuple[Run, Flow]:
    """Return a run approved for the four-role flow, and the flow itself."""
    flow = _fewer_roles_flow(tmp_path)
    return _approved_for(tmp_path, schema, vocabulary, flow), flow


def _approved_for(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> Run:
    """Return a run approved for the scratch `flow`, its prompt assembled."""
    photo = tmp_path / "fewer.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    caption(made, FakeReader(prose="Brown hair, brown eyes."))
    sheet(
        made,
        schema,
        vocabulary,
        flow=flow.id,
    )
    review(made, flow.id)
    approve(made, flow.id, schema, vocabulary)
    prompt_artifact(made, flow, schema)
    return made


# --- assembly -----------------------------------------------------------------


@pytest.mark.spec("image-generation:assembly:assembly-is-local-and-free")
def test_assembly_contacts_no_endpoint_and_writes_an_artifact(
    run: Run, flow: Flow, schema: Schema
) -> None:
    client = FakeComfyClient()

    written, refused = prepare(run, {FLOW: flow})

    assert list(written) == [FLOW] and refused == []
    body = read(written[FLOW], PROMPT_FILE)
    assert body["positive"].startswith("masterpiece, best quality")
    assert body["negative"] == flow.prompt["negative"]
    assert client.submissions == [] and client.uploaded is None


@pytest.mark.spec("image-generation:assembly:assembly-is-local-and-free")
def test_the_prompt_artifact_takes_the_approved_sheets_number(
    run: Run, flow: Flow, schema: Schema
) -> None:
    path = prompt_artifact(run, flow, schema)

    assert path.name == artifact_name(1)
    assert path.parent == run.path / FLOW / PROMPTS
    assert read(path, PROMPT_FILE)["producer"]["from"] == 1


@pytest.mark.spec("image-generation:assembly:bad-sheet-fails-before-the-session")
def test_a_malformed_approved_sheet_is_caught_before_anything_is_rented(
    run: Run, flow: Flow, schema: Schema
) -> None:
    approved = run.path / FLOW / "review" / "001.approved.json"
    body = json.loads(approved.read_text())
    del body["fields"]
    approved.write_text(json.dumps(body))

    with pytest.raises(Refusal) as refused:
        prompt_artifact(run, flow, schema)

    assert run.id in str(refused.value)
    assert list((run.path / FLOW / PROMPTS).glob("*.error.*")) != []
    assert not (run.path / FLOW / PROMPTS / "001.json").exists()


@pytest.mark.spec("image-generation:assembly:bad-sheet-fails-before-the-session")
@pytest.mark.spec("run-directory:budget:one-failure-does-not-halt-the-batch")
@pytest.mark.spec("image-generation:working-resolution:a-refusal-is-per-photograph")
def test_one_batch_survives_a_bad_sheet_an_unreadable_header_and_a_photograph_past_the_bound(  # noqa: E501 -- the name is the one principles.md cites
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    from isekai.interface.cli import build_parser, dispatch

    # Different name lengths, because `_run` derives the photograph's bytes from
    # the name's length and identical bytes are the same run by design.
    good = _run(tmp_path, schema, vocabulary, "good")
    damaged = _run(tmp_path, schema, vocabulary, "sheet")
    approved = damaged.path / FLOW / "review" / "001.approved.json"
    approved.write_text(json.dumps({"schema": {"name": "review", "version": 1}}))
    header = _run(tmp_path, schema, vocabulary, "header")
    # A run admits a photograph on its 8-byte magic alone, so a truncated PNG
    # opens a run cleanly and only the header read ever finds it.
    header.photo.write_bytes(b"\x89PNG\r\n\x1a\n")
    wide = _run(tmp_path, schema, vocabulary, "wide", body=jpeg_bytes(5000, 1000))
    err = io.StringIO()
    wired = _seeded_session(tmp_path, vocabulary, FakeComfyClient(), err)
    # `nowhere` names no run: the target on which `assemble_one` itself raises.
    targets = ["nowhere", damaged.id, header.id, wide.id, good.id]

    status = dispatch(
        build_parser().parse_args(["generate", "--flow", FLOW, *targets]), wired
    )

    lines = [line for line in err.getvalue().splitlines() if "refused:" in line]
    assert status == 1
    assert len(lines) == 4
    assert sum("neither a photograph on disk nor a run" in line for line in lines) == 1
    assert sum(damaged.id in line for line in lines) == 1
    assert sum("re-export the photograph" in line for line in lines) == 1
    (past,) = [line for line in lines if "5120" in line]
    assert "1024" in past and str(MAX_TARGET_LONG_SIDE) in past
    # The refusal belongs to the photograph past the bound, not to the run beside it.
    assert wide.id in past
    assert good.id not in past
    assert (good.directory(FLOW, PROMPTS) / artifact_name(1)).is_file()
    assert list(header.directory(FLOW, PROMPTS).glob("001.error.1.permanent.json"))


# --- only an approved sheet ---------------------------------------------------


@pytest.mark.spec("image-generation:inputs:unapproved-flow-is-refused")
def test_a_flow_with_no_approved_sheet_is_refused_naming_the_commands(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "p.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    caption(made, FakeReader())
    sheet(made, schema, vocabulary)
    review(made, FLOW)

    with pytest.raises(Refusal) as refused:
        prompt_artifact(made, flow, schema)

    message = str(refused.value)
    assert FLOW in message
    assert "python -m isekai review" in message
    assert "python -m isekai approve" in message


@pytest.mark.spec("image-generation:inputs:every-approved-flow-renders")
def test_every_flow_with_an_approved_artifact_is_selected_without_a_flag(
    run: Run, schema: Schema, vocabulary: Vocabulary
) -> None:
    sheet(run, schema, vocabulary, flow="summon-v2")
    review(run, "summon-v2")
    approve(run, "summon-v2", schema, vocabulary)

    assert approved_flows(run) == [FLOW, "summon-v2"]


@pytest.mark.spec("image-generation:inputs:every-approved-flow-renders")
def test_a_flow_with_only_a_draft_is_not_selected(
    run: Run, schema: Schema, vocabulary: Vocabulary
) -> None:
    sheet(run, schema, vocabulary, flow="summon-v2")
    review(run, "summon-v2")

    assert approved_flows(run) == [FLOW]


@pytest.mark.spec("image-generation:inputs:unapproved-flow-is-refused")
def test_a_named_unapproved_flow_is_refused_beside_an_approved_one(
    run: Run, flow: Flow
) -> None:
    assembled, refused = prepare(run, {FLOW: flow, "summon-v2": flow})

    assert list(assembled) == [FLOW]
    assert len(refused) == 1
    assert "no approved sheet for summon-v2" in refused[0]
    flag = runs_flag(run)
    assert f"python -m isekai review --flow summon-v2{flag} {run.id}" in refused[0]
    assert FLOW not in refused[0].replace(run.id, "")


@pytest.mark.spec_exempt("structural: every named flow approved leaves nothing refused")
def test_named_flows_all_approved_are_refused_nothing(
    run: Run, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    sheet(run, schema, vocabulary, flow="summon-v2")
    review(run, "summon-v2")
    approve(run, "summon-v2", schema, vocabulary)

    assembled, refused = prepare(run, {FLOW: flow, "summon-v2": flow})

    assert sorted(assembled) == [FLOW, "summon-v2"]
    assert refused == []


# --- seeds --------------------------------------------------------------------


@pytest.mark.spec("image-generation:seeds:count-draws-distinct-seeds")
def test_a_count_draws_that_many_distinct_seeds_from_the_injected_source() -> None:
    drawn = seeds_for(4, None, random.Random(7))

    assert len(drawn) == 4
    assert len(set(drawn)) == 4
    assert drawn == seeds_for(4, None, random.Random(7))


@pytest.mark.spec("image-generation:seeds:count-draws-distinct-seeds")
def test_a_drawn_seed_never_collides_with_one_already_rendered() -> None:
    rng = random.Random(7)
    first = draw_seeds(2, random.Random(7))

    drawn = draw_seeds(2, rng, first)

    assert set(drawn).isdisjoint(first)


@pytest.mark.spec("image-generation:seeds:explicit-seeds-render-exactly-those")
def test_explicit_seeds_render_exactly_those_and_draw_nothing() -> None:
    class Exploding(random.Random):
        def getrandbits(self, k: int) -> int:
            raise AssertionError("no seed should be drawn")

    assert seeds_for(None, [11, 22], Exploding()) == [11, 22]


@pytest.mark.spec("image-generation:seeds:count-and-seeds-are-exclusive")
def test_asking_for_both_a_count_and_seeds_is_refused() -> None:
    with pytest.raises(Refusal) as refused:
        seeds_for(2, [11], random.Random(7))

    assert "alternatives" in str(refused.value)


@pytest.mark.spec("cli:generate-signature:count-and-seed-are-exclusive")
def test_the_parser_refuses_a_count_and_a_seed_together() -> None:
    from isekai.interface.cli import build_parser

    with pytest.raises(SystemExit):
        build_parser().parse_args(
            ["generate", "--flow", FLOW, "--count", "2", "--seed", "7"]
        )


def _generated(tmp_path: Path, vocabulary: Vocabulary, run: Run) -> list[int]:
    """Run `generate` on `run` with no count and no seed; return the seeds rendered."""
    from isekai.interface.cli import build_parser, dispatch

    client = FakeComfyClient()
    wired = dataclasses.replace(
        _seeded_session(tmp_path, vocabulary, client, io.StringIO()),
        rng=random.Random(7),
    )
    argv = ["generate", "--flow", FLOW, "--server", "http://127.0.0.1:8188", run.id]
    parsed = build_parser().parse_args(argv)

    assert parsed.count is None and parsed.seeds is None
    assert dispatch(parsed, wired) == 0
    return sorted(int(path.stem) for path in run.path.glob(f"{FLOW}/outputs/*/*.png"))


@pytest.mark.spec("cli:generate-signature:count-defaults-to-one")
def test_the_parser_defaults_to_one_render_with_a_drawn_seed(
    tmp_path: Path, vocabulary: Vocabulary, run: Run
) -> None:
    assert _generated(tmp_path, vocabulary, run) == draw_seeds(1, random.Random(7))


@pytest.mark.spec("cli:generate-signature:count-defaults-to-the-approvals")
def test_with_no_count_a_photograph_renders_its_approvals_count(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, run: Run
) -> None:
    reapprove(run, schema, vocabulary, {"count": 3, "seeds": []})

    seeds = _generated(tmp_path, vocabulary, run)

    assert seeds == sorted(draw_seeds(3, random.Random(7)))


@pytest.mark.spec("cli:generate-signature:accepts-many-identifiers")
def test_the_parser_takes_several_photographs_in_one_invocation() -> None:
    from isekai.interface.cli import build_parser

    parsed = build_parser().parse_args(
        ["generate", "--flow", FLOW, "a.jpg", "b.jpg", "c.jpg"]
    )

    assert parsed.photos == ["a.jpg", "b.jpg", "c.jpg"]


# --- rendering ----------------------------------------------------------------


@pytest.mark.spec("image-generation:transport:offline-double-drives-the-stage")
def test_the_stage_renders_through_the_double_with_no_gpu(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    produced = render(run, flow, client, seeds=[42], poll=0)

    assert len(produced) == 1
    assert produced[0].image.name == "42.png"
    assert produced[0].image.parent == run.path / FLOW / OUTPUTS / "001"
    assert produced[0].image.read_bytes() == client.view_bytes
    assert len(client.submissions) == 1


# The transport's own two scenarios, held here because `render` is the only
# caller of the seam; deleting them would delete a requirement that is still
# true.


@pytest.mark.spec("comfy-transport:polling:polls-history-until-complete")
def test_the_stage_polls_history_until_the_prompt_completes(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient(pending_polls=2)

    produced = render(run, flow, client, seeds=[42], poll=0)

    # Two empty answers, then the real one: the loop waits rather than reading
    # the first reply as the render.
    assert client.history_calls == 3
    assert produced[0].image.read_bytes() == client.view_bytes


@pytest.mark.spec("comfy-transport:retrieval:downloads-image-named-in-history")
def test_the_stage_downloads_the_image_named_in_the_history(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    image = {"filename": "anime_00001.png", "subfolder": "sub", "type": "output"}
    client = FakeComfyClient(image=image)

    render(run, flow, client, seeds=[42], poll=0)

    # The whole dict, not just the filename: `subfolder` and `type` are what the
    # endpoint needs to find the file again, and dropping either fetches nothing.
    assert client.viewed == image


@pytest.mark.spec("image-generation:immutability:output-records-the-graph-digest")
def test_the_provenance_records_the_flow_the_seed_the_version_and_the_graph(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    produced = render(run, flow, client, seeds=[42], poll=0)

    body = read(produced[0].provenance, RENDER_FILE)
    assert body["flow"] == FLOW
    assert body["seed"] == 42
    assert body.get("flow_digest") == manifest_digest(FLOW)
    assert body.get("sheet") == 1
    assert "sheet_version" not in body
    assert body["graph_sha256"] == graph_digest(client.submissions[0])
    assert body["flow_graph_sha256"] == flow.graph_digest()


@pytest.mark.spec("image-generation:immutability:output-records-the-graph-digest")
def test_two_renders_from_one_flow_with_different_graphs_are_distinguishable(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prompt = (
        read(run.directory(FLOW, PROMPTS) / artifact_name(1), PROMPT_FILE)
        if (run.directory(FLOW, PROMPTS) / artifact_name(1)).exists()
        else None
    )
    prepare(run, {FLOW: flow})
    prompt = read(run.directory(FLOW, PROMPTS) / artifact_name(1), PROMPT_FILE)

    one = build_graph(flow, run.photo, "up.png", prompt, 42)
    other = build_graph(flow, run.photo, "up.png", prompt, 43)

    assert graph_digest(one) != graph_digest(other)
    assert graph_digest(one) == graph_digest(
        build_graph(flow, run.photo, "up.png", prompt, 42)
    )


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_the_submitted_graph_carries_the_manifests_dials_not_the_files(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    render(run, flow, client, seeds=[42], poll=0)

    graph = client.submissions[0]
    assert graph[flow.node("sampler")]["inputs"]["cfg"] == 5
    assert graph[flow.node("sampler")]["inputs"]["seed"] == 42
    assert graph[flow.node("identity")]["inputs"]["cn_strength"] == 0.8
    assert graph[flow.node("hires_sampler")]["inputs"]["denoise"] == 0.35
    assert graph[flow.node("hires_sampler")]["inputs"]["steps"] == 20
    assert graph[flow.node("clip_skip")]["inputs"]["stop_at_clip_layer"] == -2


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_the_submitted_graph_is_sized_from_the_photographs_own_header(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    render(run, flow, client, seeds=[42], poll=0)

    graph = client.submissions[0]
    latent = graph[flow.node("latent")]["inputs"]
    assert (latent["width"], latent["height"]) == (1344, 1024)
    hires = graph[flow.node("hires_resize")]["inputs"]
    assert (hires["width"], hires["height"]) == (2016, 1536)


def _placeholder_pair(
    run: Run, flow: Flow, tmp_path: Path, image_name: str | None
) -> tuple[str, str]:
    """Return the built graph's digest for `flow` and for another placeholder."""
    graph = flow.graph()
    graph[flow.node("photo")]["inputs"]["image"] = "another.jpeg"
    (tmp_path / GRAPH_NAME).write_text(json.dumps(graph))
    renamed = dataclasses.replace(flow, path=tmp_path)
    prepare(run, {FLOW: flow})
    prompt = read(run.directory(FLOW, PROMPTS) / artifact_name(1), PROMPT_FILE)

    def submitted(source: Flow) -> str:
        return graph_digest(build_graph(source, run.photo, image_name, prompt, 42))

    return submitted(flow), submitted(renamed)


@pytest.mark.spec_exempt(
    "structural: the graph file's placeholder is inert, so a re-pin of it moves "
    "no output"
)
def test_the_graph_placeholder_never_reaches_a_submitted_graph(
    run: Run, flow: Flow, tmp_path: Path
) -> None:
    tracked, renamed = _placeholder_pair(run, flow, tmp_path, "up.png")

    assert tracked == renamed


@pytest.mark.spec_exempt(
    "structural: twin of test_the_graph_placeholder_never_reaches_a_submitted_graph"
)
def test_the_placeholder_check_catches_a_graph_built_without_an_upload(
    run: Run, flow: Flow, tmp_path: Path
) -> None:
    tracked, renamed = _placeholder_pair(run, flow, tmp_path, None)

    assert tracked != renamed


# --- idempotence --------------------------------------------------------------


@pytest.mark.spec("image-generation:idempotence:existing-seed-is-not-rerendered")
def test_a_named_seed_already_rendered_is_skipped(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()
    render(run, flow, client, seeds=[42], poll=0)
    before = len(client.submissions)

    assert render(run, flow, client, seeds=[42], poll=0) == []
    assert len(client.submissions) == before


@pytest.mark.spec("image-generation:idempotence:raising-count-renders-the-shortfall")
def test_raising_the_count_renders_only_the_difference(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()
    render(
        run,
        flow,
        client,
        count=2,
        rng=random.Random(7),
        poll=0,
    )
    directory = run.path / FLOW / OUTPUTS / "001"
    first = rendered_seeds(directory, flow.output_suffix)
    stamps = {p.name: p.read_bytes() for p in directory.iterdir()}

    produced = render(
        run,
        flow,
        client,
        count=3,
        rng=random.Random(9),
        poll=0,
    )

    assert len(first) == 2
    assert len(produced) == 1
    assert len(rendered_seeds(directory, flow.output_suffix)) == 3
    for name, body in stamps.items():
        assert (directory / name).read_bytes() == body


@pytest.mark.spec("image-generation:approved-count:listed-seeds-first")
def test_an_approvals_listed_seeds_render_first_and_the_rest_are_drawn(
    run: Run, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    group = reapprove(run, schema, vocabulary, {"count": 3, "seeds": [1]})
    prepare(run, {FLOW: flow})

    produced = render(run, flow, FakeComfyClient(), rng=random.Random(7), poll=0)

    seeds = [made.seed for made in produced]
    assert seeds[0] == 1
    assert len(seeds) == len(set(seeds)) == 3
    assert all(seed.bit_length() > 32 for seed in seeds[1:])
    assert rendered_seeds(group, flow.output_suffix) == sorted(seeds)


@pytest.mark.spec("image-generation:approved-count:no-count-renders-one")
def test_an_approval_with_no_count_renders_one_drawn_seed(run: Run, flow: Flow) -> None:
    prepare(run, {FLOW: flow})

    produced = render(run, flow, FakeComfyClient(), rng=random.Random(7), poll=0)

    assert [made.seed for made in produced] == draw_seeds(1, random.Random(7))


@pytest.mark.spec("image-generation:approved-count:only-the-shortfall-renders")
def test_an_approval_short_of_its_count_renders_only_what_it_lacks(
    run: Run, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    group = reapprove(run, schema, vocabulary, {"count": 3, "seeds": []})
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()
    render(run, flow, client, seeds=[42], poll=0)

    produced = render(run, flow, client, rng=random.Random(7), poll=0)

    assert len(produced) == 2
    assert 42 not in [made.seed for made in produced]
    assert len(rendered_seeds(group, flow.output_suffix)) == 3
    assert render(run, flow, client, rng=random.Random(9), poll=0) == []


@pytest.mark.spec("image-generation:duration:a-render-carries-its-duration")
def test_a_render_records_the_seconds_from_submission_to_its_image(
    run: Run, flow: Flow
) -> None:
    prepare(run, {FLOW: flow})
    ticks = iter([100.0, 161.25, 200.0, 290.0])

    produced = render(
        run, flow, FakeComfyClient(), seeds=[1, 2], poll=0, clock=ticks.__next__
    )

    durations = [read(made.provenance, RENDER_FILE)["duration"] for made in produced]
    assert durations == [61.2, 90.0]


@pytest.mark.spec("image-generation:seeds:outputs-carry-the-approval")
def test_the_same_seed_against_two_approved_versions_does_not_overwrite(
    run: Run, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()
    render(run, flow, client, seeds=[42], poll=0)

    second = review(run, FLOW, new_version=True)
    assert second is not None
    body = json.loads(second.read_text())
    body["fields"]["clothes"] = ["collared shirt"]
    second.write_text(json.dumps(body))
    approve(run, FLOW, schema, vocabulary)
    prepare(run, {FLOW: flow})
    render(run, flow, client, seeds=[42], poll=0)

    assert (run.path / FLOW / OUTPUTS / "001" / "42.png").exists()
    assert (run.path / FLOW / OUTPUTS / "002" / "42.png").exists()


@pytest.mark.spec("image-generation:seeds:count-draws-distinct-seeds")
def test_each_render_is_named_by_the_seed_that_produced_it(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    produced = render(
        run,
        flow,
        client,
        count=3,
        rng=random.Random(7),
        poll=0,
    )

    for made in produced:
        assert made.image.stem == str(made.seed)
        assert read(made.provenance, RENDER_FILE)["seed"] == made.seed


@pytest.mark.spec_exempt("structural: a render's file is named by one builder")
def test_render_image_names_a_seeds_file_in_its_group(tmp_path: Path) -> None:
    assert render_image(tmp_path, 42, ".png") == tmp_path / "42.png"
    assert render_image(tmp_path, 42, ".webp") == tmp_path / "42.webp"


@pytest.mark.spec_exempt("structural: a render's file is named by one builder")
def test_render_record_names_a_seeds_sidecar_in_its_group(tmp_path: Path) -> None:
    assert render_record(tmp_path, 42) == tmp_path / "42.render.json"


@pytest.mark.spec_exempt("structural: a render's file is named by one builder")
def test_a_built_name_is_what_the_listing_reads(tmp_path: Path) -> None:
    assert is_render(render_image(tmp_path, 42, ".png"), ".png")
    assert is_sidecar(render_record(tmp_path, 42))


@pytest.mark.spec_exempt("structural: a seed is rendered when its image is a file")
@pytest.mark.parametrize(
    ("held", "rendered"),
    [
        pytest.param(["42.png", "42.render.json"], True, id="image and record"),
        pytest.param(["42.png"], True, id="image alone"),
        pytest.param(["42.render.json"], False, id="record alone"),
        pytest.param(["001.error.1.permanent.json"], False, id="failure records alone"),
    ],
)
def test_a_seed_is_rendered_when_its_image_is_a_file(
    tmp_path: Path, held: list[str], rendered: bool
) -> None:
    for name in held:
        (tmp_path / name).write_text("{}")

    assert is_rendered(tmp_path, 42, ".png") is rendered


# --- the unapproved run, the unreadable header, the interrupted write ----------


@pytest.mark.spec("image-generation:inputs:unapproved-flow-is-refused")
def test_generate_on_a_run_approved_for_nothing_refuses_at_the_command(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    # The CLI's own path, not `approved_artifact` called directly: `prepare`
    # filters to the flows a run is approved for, so a refusal only `prepare`
    # cannot reach leaves `generate` printing nothing and exiting 0 -- the worst
    # outcome for an operator who has just rented a pod.
    from isekai.interface.cli import build_parser, dispatch
    from isekai.interface.wiring import Wiring

    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    runs = tmp_path / "runs"
    open_run(photo, runs)
    err = io.StringIO()
    wired = Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=FakeComfyClient(),
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=runs,
        out=io.StringIO(),
        err=err,
    )

    status = dispatch(
        build_parser().parse_args(["generate", "--flow", FLOW, str(photo)]), wired
    )

    message = err.getvalue()
    assert status == 1
    assert FLOW in message
    assert "python -m isekai review" in message
    assert "python -m isekai approve" in message
    # *Names the commands that would produce one* -- so the commands it names
    # have to be ones this build accepts. Every stage verb requires `--flow`, so
    # a command printed without it would get an operator copy-pasting the remedy
    # an argparse usage error.
    named = re.findall(r"`python -m isekai ([^`]+)`", message)
    assert len(named) == 2
    for command in named:
        assert build_parser().parse_args([*command.split(), str(photo)]).flows == [FLOW]


@pytest.mark.spec("image-generation:inputs:every-approved-flow-renders")
def test_an_approved_flow_still_needs_no_flag_to_be_selected(
    run: Run, flow: Flow, schema: Schema
) -> None:
    # The refusal above fires only when *nothing* asked for is approved, so the
    # "a run renders everything it has been approved for" rule is untouched.
    assembled, refused = prepare(run, {FLOW: flow})
    assert list(assembled) == [FLOW] and refused == []


@pytest.mark.spec("image-generation:assembly:a-bad-sheet-is-per-flow")
def test_one_flows_malformed_sheet_does_not_cost_its_siblings_their_assembly(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    """Two flows on one run, one of them broken: the other is still assembled.

    The flows of a run are independent -- separate subtrees, separate sheets,
    separate error records -- so raising at the first broken one would take its
    siblings' turn with it, after already writing a permanent record into the
    broken flow's own directory.
    """
    fewer = _fewer_roles_flow(tmp_path)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    caption(made, FakeReader(prose="Brown hair, brown eyes."))
    for name in (FLOW, FEWER):
        sheet(made, schema, vocabulary, flow=name)
        review(made, name)
        approve(made, name, schema, vocabulary)

    # The one sheet nothing can assemble: the approved artifact has lost the
    # key the whole prompt is built from.
    _, source = approved_artifact(made, FEWER)
    body = json.loads(source.read_text())
    del body["fields"]
    source.write_text(json.dumps(body, indent=2) + "\n")

    assembled, refused = prepare(made, {FLOW: flow, FEWER: fewer})

    assert list(assembled) == [FLOW]
    assert (made.directory(FLOW, PROMPTS) / artifact_name(1)).is_file()
    assert len(refused) == 1 and FEWER in refused[0]
    # The record is written into the broken flow's own subtree, so the flow
    # beside it is untouched by it -- and stays assembled on the next pass.
    assert list(made.directory(FEWER, PROMPTS).glob("001.error.1.permanent.json"))
    assert not list(made.directory(FLOW, PROMPTS).glob("*.error.*"))

    again, still = prepare(made, {FLOW: flow, FEWER: fewer})

    assert list(again) == [FLOW]
    # Still exactly one refusal on the second pass, and it is the budget
    # short-circuit reading the record the first pass wrote -- into the broken
    # flow's directory, which is why the flow beside it assembles again.
    assert len(still) == 1 and "failed permanently" in still[0]


@pytest.mark.spec("image-generation:assembly:a-bad-sheet-is-per-flow")
@pytest.mark.parametrize("broken", [["a list"], None])
def test_an_unassemblable_sheet_names_its_record_and_the_command(
    run: Run, flow: Flow, broken: object
) -> None:
    _, source = approved_artifact(run, FLOW)
    body = json.loads(source.read_text())
    if broken is None:
        body["producer"] = "not an object"
    else:
        body["fields"] = broken
    source.write_text(json.dumps(body))

    assembled, refused = prepare(run, {FLOW: flow})

    assert assembled == {} and len(refused) == 1
    assert f"delete {FLOW}/{PROMPTS}/001.error.1.permanent.json" in refused[0]
    flag = runs_flag(run)
    assert refused[0].endswith(
        f"`python -m isekai generate --flow {FLOW}{flag} {run.id}`"
    )


@pytest.mark.spec("run-directory:budget:one-failure-does-not-halt-the-batch")
def test_an_unreadable_header_inside_the_render_loop_is_recorded_not_fatal(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prepare(run, {FLOW: flow})
    run.photo.write_bytes(b"\x89PNG\r\n\x1a\n")
    client = FakeComfyClient()

    with pytest.raises(Refusal) as refused:
        render(run, flow, client, seeds=[42], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    assert "re-export the photograph" in str(refused.value)
    assert client.submissions == []
    assert list(directory.glob("001.error.1.permanent.json"))


@pytest.mark.spec("image-generation:failure:an-unreachable-endpoint-is-transient")
def test_an_unreachable_endpoint_is_recorded_transient_not_permanent(
    run: Run, flow: Flow, schema: Schema, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A closed tunnel says nothing about the graph, so it is not permanent.

    Through a real `ComfyClient`, rather than by raising `TransportFailure` directly:
    what is under test is that a transport-level `URLError` reaches the record as
    transient, and the classification happens in the client.
    """
    prepare(run, {FLOW: flow})

    def closed_after_the_upload(req: urllib.request.Request | str) -> io.BytesIO:
        # The upload lands and the tunnel then closes, so `submit` is what fails.
        if url_of(req).endswith("/upload/image"):
            return io.BytesIO(b'{"name": "photo.png"}')
        raise urllib.error.URLError("Connection refused")

    stub_comfy(monkeypatch, closed_after_the_upload)

    with pytest.raises(Refusal) as refused:
        render(
            run,
            flow,
            ComfyClient("http://127.0.0.1:8188"),
            seeds=[42],
            poll=0,
        )

    directory = run.path / FLOW / OUTPUTS / "001"
    assert "the rendering endpoint could not be reached" in str(refused.value)
    assert "its tunnel has dropped" in str(refused.value)
    assert [one.kind for one in attempts(directory, 1)] == ["transient"]
    assert not list(directory.glob("001.error.1.permanent.json"))


def _answering(monkeypatch: pytest.MonkeyPatch, code: int, body: bytes) -> None:
    """Stub the client so the upload lands and the submission gets `code`."""

    def answer(req: urllib.request.Request | str) -> io.BytesIO:
        url = url_of(req)
        if url.endswith("/upload/image"):
            return io.BytesIO(b'{"name": "photo.png"}')
        if code == 200:
            return io.BytesIO(body)
        raise urllib.error.HTTPError(url, code, "status", Message(), io.BytesIO(body))

    stub_comfy(monkeypatch, answer)


@pytest.mark.spec("image-generation:failure:a-rejected-graph-is-permanent")
def test_a_rejected_graph_is_recorded_permanent(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})
    _answering(monkeypatch, 400, b'{"error": {"message": "Prompt outputs failed"}}')

    with pytest.raises(Refusal) as refused:
        render(
            run,
            flow,
            ComfyClient("http://127.0.0.1:8188"),
            seeds=[42],
            poll=0,
        )

    message = str(refused.value)
    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert "HTTP 400" in message and "Prompt outputs failed" in message
    assert "tunnel" not in message and "isekai render" not in message


@pytest.mark.spec("image-generation:failure:a-server-error-is-transient")
def test_a_server_error_is_recorded_transient(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})
    _answering(monkeypatch, 502, b"Bad Gateway")

    with pytest.raises(Refusal) as refused:
        render(
            run,
            flow,
            ComfyClient("http://127.0.0.1:8188"),
            seeds=[42],
            poll=0,
        )

    message = str(refused.value)
    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["transient"]
    assert "HTTP 502" in message and "ComfyUI log" in message


@pytest.mark.spec("image-generation:failure:a-failed-upload-is-recorded")
def test_a_failed_upload_is_recorded(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})

    def closed(req: urllib.request.Request | str) -> io.BytesIO:
        raise urllib.error.URLError("Connection refused")

    stub_comfy(monkeypatch, closed)
    client = ComfyClient("http://127.0.0.1:8188")

    with pytest.raises(Refusal) as refused:
        render(run, flow, client, seeds=[42], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    recorded = attempts(directory, 1)
    assert [one.kind for one in recorded] == ["transient"]
    assert "seed" not in json.loads(recorded[0].path.read_text())
    assert f"{FLOW}/{OUTPUTS}/001/001.error.1.transient.json" in str(refused.value)
    assert "delete it before rendering again" in str(refused.value)

    with pytest.raises(Refusal) as again:
        render(run, flow, client, seeds=[42], poll=0)
    assert "001.error.1.transient.json" in str(again.value)


# --- the photograph's metadata ------------------------------------------------


# A camera's EXIF, an editor's XMP and IPTC, a comment, and a video a phone
# appended after the image's end. Each carries a needle the upload is searched for.
_NEEDLES = (b"exif-needle", b"xmp-needle", b"iptc-needle", b"comment-needle")
_TRAILER = b"trailer-needle"
_PLAIN = jpeg_bytes(1600, 1200)
_CARRYING_METADATA = (
    _PLAIN[:2]
    + jpeg_segment(0xE1, b"Exif\x00\x00MM\x00\x2a" + _NEEDLES[0])
    + jpeg_segment(0xE1, b"http://ns.adobe.com/xap/1.0/\x00" + _NEEDLES[1])
    + jpeg_segment(0xED, b"Photoshop 3.0\x00" + _NEEDLES[2])
    + jpeg_segment(0xFE, _NEEDLES[3])
    + _PLAIN[2:]
    + _TRAILER
)


@pytest.mark.spec("image-generation:photo-metadata:no-metadata-leaves-the-machine")
def test_the_endpoint_receives_no_metadata(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> None:
    run = _run(tmp_path, schema, vocabulary, body=_CARRYING_METADATA)
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    render(run, flow, client, seeds=[42], poll=0)

    assert client.uploaded is not None
    name, data = client.uploaded
    assert name == run.photo.name
    photograph = run.photo.read_bytes()
    for needle in (*_NEEDLES, _TRAILER):
        # In the photograph and not in the upload: the twin of the guard.
        assert needle in photograph, needle
        assert needle not in data, needle


@pytest.mark.spec("image-generation:photo-metadata:the-runs-copy-is-untouched")
def test_the_runs_copy_keeps_its_bytes(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> None:
    run = _run(tmp_path, schema, vocabulary, body=_CARRYING_METADATA)
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    render(run, flow, client, seeds=[42], poll=0)

    assert run.photo.read_bytes() == _CARRYING_METADATA
    assert client.uploaded is not None and client.uploaded[1] != _CARRYING_METADATA


# A scan with no end: the header reader stops at the frame header and reads this
# photograph, and the strip cannot walk it to its end.
_UNWALKABLE = _PLAIN[:-2] + jpeg_segment(0xDA, b"") + b"\x12\x34"


@pytest.mark.spec("image-generation:photo-metadata:an-unwalkable-photograph-is-refused")
def test_an_unwalkable_photograph_is_refused_at_assembly(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> None:
    # The free pass, before any client exists: a photograph the strip cannot walk
    # must cost an assembly rather than a boot.
    run = _run(tmp_path, schema, vocabulary, body=_UNWALKABLE)

    assembled, refused = prepare(run, {FLOW: flow})

    assert assembled == {} and len(refused) == 1
    assert run.photo.name in refused[0]
    flag = runs_flag(run)
    assert f"python -m isekai generate --flow {FLOW}{flag} {run.id}" in refused[0]
    directory = run.path / FLOW / PROMPTS
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert not (directory / "001.json").exists()


@pytest.mark.spec("image-generation:photo-metadata:an-unwalkable-photograph-is-refused")
def test_a_prompt_already_on_disk_does_not_skip_the_assembly_walk(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> None:
    # A prompt an earlier build assembled without walking: the free pass must
    # still refuse the photograph, before any client exists, not the render.
    run = _run(tmp_path, schema, vocabulary)
    prepare(run, {FLOW: flow})
    run.photo.write_bytes(_UNWALKABLE)

    assembled, refused = prepare(run, {FLOW: flow})

    assert assembled == {} and len(refused) == 1
    assert run.photo.name in refused[0]
    flag = runs_flag(run)
    assert f"python -m isekai generate --flow {FLOW}{flag} {run.id}" in refused[0]
    directory = run.path / FLOW / PROMPTS
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    # A permanent failure is never retried: the next pass reads the record.
    assert prepare(run, {FLOW: flow})[0] == {}
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]


@pytest.mark.spec("image-generation:photo-metadata:an-unwalkable-photograph-is-refused")
def test_an_unwalkable_photograph_is_refused_before_upload(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> None:
    # Assembly walks the photograph first, so the render's own walk is reached
    # only by a photograph that changed after it -- which this one does.
    run = _run(tmp_path, schema, vocabulary)
    prepare(run, {FLOW: flow})
    run.photo.write_bytes(_UNWALKABLE)
    client = FakeComfyClient()

    with pytest.raises(Refusal) as refused:
        render(run, flow, client, seeds=[42], poll=0)

    assert client.uploaded is None and client.submissions == []
    assert run.photo.name in str(refused.value)
    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]


@pytest.mark.spec("run-directory:budget:one-failure-does-not-halt-the-batch")
@pytest.mark.parametrize(
    "record",
    [{}, {"outputs": ["a list"]}, {"outputs": {"SaveImage": {"images": []}}}],
)
def test_a_history_without_an_image_is_refused_and_recorded(
    run: Run, flow: Flow, record: dict[str, object]
) -> None:
    prepare(run, {FLOW: flow})

    class Malformed(FakeComfyClient):
        def history(self, prompt_id: str) -> dict[str, object]:
            return {prompt_id: record}

    with pytest.raises(Refusal) as refused:
        render(run, flow, Malformed(), seeds=[42], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert "ComfyUI log" in str(refused.value)
    assert "render again" not in str(refused.value)


@pytest.mark.spec("run-directory:budget:one-failure-does-not-halt-the-batch")
@pytest.mark.parametrize("body", [b'["a list"]', b"null", b'"a string"'])
def test_a_submission_answered_in_the_wrong_shape_is_refused_permanent(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch, body: bytes
) -> None:
    prepare(run, {FLOW: flow})
    _answering(monkeypatch, 200, body)

    with pytest.raises(Refusal) as refused:
        render(
            run,
            flow,
            ComfyClient("http://127.0.0.1:8188"),
            seeds=[42],
            poll=0,
        )

    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert "a shape this build does not read" in str(refused.value)


@pytest.mark.spec("run-directory:budget:one-failure-does-not-halt-the-batch")
@pytest.mark.parametrize("body", [b"3", b'["a list"]', b"null"])
def test_a_history_that_is_not_an_object_is_refused_permanent(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch, body: bytes
) -> None:
    """A list matters most: `in` on it never matches, so the poll never ends."""
    prepare(run, {FLOW: flow})

    def answer(req: urllib.request.Request | str) -> io.BytesIO:
        url = url_of(req)
        if url.endswith("/upload/image"):
            return io.BytesIO(b'{"name": "photo.png"}')
        if url.endswith("/prompt"):
            return io.BytesIO(b'{"prompt_id": "pid-1"}')
        return io.BytesIO(body)

    stub_comfy(monkeypatch, answer)

    with pytest.raises(Refusal) as refused:
        render(
            run,
            flow,
            ComfyClient("http://127.0.0.1:8188"),
            seeds=[42],
            poll=0,
        )

    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert "history" in str(refused.value) and "--server" in str(refused.value)


@pytest.mark.spec("comfy-transport:proxy:an-exported-proxy-is-ignored")
def test_no_proxy_in_the_environment_reaches_the_rendering_endpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The upload carries the photograph, so a proxy must not stand in its way.

    The second half is the falsification: a default opener, on the same
    environment, dials the proxy.
    """
    monkeypatch.setenv("http_proxy", "http://proxy.invalid:8080")
    # Deleted, not set: a `no_proxy` naming loopback would let the twin bypass it.
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.setattr(http.client, "HTTPConnection", RefusingConnection)

    with pytest.raises(TransportFailure) as refused:
        ComfyClient("http://127.0.0.1:8188").upload_image("photo.png", b"a photograph")

    assert "asked for 127.0.0.1:8188" in str(refused.value)

    with pytest.raises(urllib.error.URLError) as captured:
        urllib.request.build_opener().open(
            "http://127.0.0.1:8188/upload/image", timeout=TIMEOUT
        )

    assert str(captured.value.reason) == "asked for proxy.invalid:8080"


@pytest.mark.spec("comfy-transport:timeout:an-unanswered-request-is-transient")
@pytest.mark.parametrize(
    "expired",
    [TimeoutError("timed out"), urllib.error.URLError(TimeoutError("timed out"))],
)
def test_an_unanswered_request_is_refused_transient(
    monkeypatch: pytest.MonkeyPatch, expired: OSError
) -> None:
    """Raw or wrapped, a timeout names the time rather than an absent pod."""

    def silent(req: urllib.request.Request | str) -> io.BytesIO:
        raise expired

    stub_comfy(monkeypatch, silent)

    with pytest.raises(TransportFailure) as refused:
        ComfyClient("http://127.0.0.1:8188").system_stats()

    assert refused.value.kind == "transient"
    assert f"did not answer within {TIMEOUT} s" in str(refused.value)
    assert "ComfyUI log" in str(refused.value)
    assert "isekai render" not in str(refused.value)


@pytest.mark.spec(
    "comfy-transport:polling:an-unfinished-prompt-is-refused-at-the-deadline"
)
def test_an_unfinished_prompt_is_refused_at_the_deadline(run: Run, flow: Flow) -> None:
    prepare(run, {FLOW: flow})
    client = FakeComfyClient(pending_polls=1_000)

    with pytest.raises(Refusal) as refused:
        render(run, flow, client, seeds=[42], poll=0, deadline=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["transient"]
    assert f"prompt {client.prompt_id} did not finish within 0 s" in str(refused.value)
    assert "ComfyUI log" in str(refused.value)
    assert client.history_calls == 1


@pytest.mark.spec("comfy-transport:polling:a-prompt-id-that-is-not-a-string-is-refused")
@pytest.mark.parametrize("prompt_id", [3, "", None, ["pid"]])
def test_a_prompt_id_that_is_not_a_string_is_refused(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch, prompt_id: object
) -> None:
    prepare(run, {FLOW: flow})
    asked: list[str] = []

    def answer(req: urllib.request.Request | str) -> io.BytesIO:
        url = url_of(req)
        asked.append(url)
        if url.endswith("/upload/image"):
            return io.BytesIO(b'{"name": "photo.png"}')
        return io.BytesIO(json.dumps({"prompt_id": prompt_id}).encode())

    stub_comfy(monkeypatch, answer)

    with pytest.raises(Refusal) as refused:
        render(run, flow, ComfyClient("http://127.0.0.1:8188"), seeds=[42], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    assert [one.kind for one in attempts(directory, 1)] == ["permanent"]
    assert "a shape this build does not read" in str(refused.value)
    assert not [url for url in asked if "/history/" in url]


@pytest.mark.spec("comfy-transport:error-text:control-characters-are-dropped")
def test_an_error_body_loses_its_control_characters(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})
    _answering(monkeypatch, 400, b"\x1b[31mnode 3 rejected\x07 its input\x1b[0m")

    with pytest.raises(Refusal) as refused:
        render(run, flow, ComfyClient("http://127.0.0.1:8188"), seeds=[42], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    detail = json.loads(attempts(directory, 1)[0].path.read_text())["detail"]
    for quoted in (str(refused.value), detail):
        assert "\x1b" not in quoted and "\x07" not in quoted
        assert "[31mnode 3 rejected its input[0m" in quoted


@pytest.mark.spec("image-generation:immutability:output-records-the-graph-digest")
def test_the_sidecar_is_written_before_its_image(
    run: Run, flow: Flow, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})

    def crashed(path: Path, body: bytes) -> None:
        raise OSError("the process died between the writes")

    monkeypatch.setattr(generate_module, "write_atomically", crashed)

    with pytest.raises(OSError):
        render(
            run,
            flow,
            FakeComfyClient(),
            seeds=[42],
            poll=0,
        )

    directory = run.path / FLOW / OUTPUTS / "001"
    assert (directory / "42.render.json").is_file()
    assert not (directory / f"42{flow.output_suffix}").exists()
    assert rendered_seeds(directory, flow.output_suffix) == []


@pytest.mark.spec("run-directory:readdir:a-render-record-is-never-a-version")
def test_a_render_record_is_never_read_as_a_version(run: Run, flow: Flow) -> None:
    prepare(run, {FLOW: flow})

    render(run, flow, FakeComfyClient(), seeds=[123], poll=0)

    directory = run.path / FLOW / OUTPUTS / "001"
    assert (directory / "123.render.json").is_file()
    assert versions(directory) == []


@pytest.mark.spec("run-directory:budget:at-budget-the-stage-refuses")
def test_a_transient_render_record_still_refuses_the_next_attempt_on_the_count(
    run: Run, flow: Flow, schema: Schema
) -> None:
    """`transient` classifies the failure; it does not buy a second attempt here.

    Rendering's budget is **one**, deliberately -- `run-directory`'s own
    requirement is that a render which has failed once costs a person's attention
    rather than another attempt, and `test_the_rendering_stages_budget_is_one`
    pins the number. So the remedy after a closed tunnel is still deleting the
    record by hand; what the classification changes is which sentence says so,
    and that the failure is not short-circuited as one that would recur.

    Asserted rather than left implicit, because the arithmetic is invisible from
    the record alone and the test beside this one could be read as promising the
    next attempt proceeds.
    """
    prepare(run, {FLOW: flow})
    directory = run.path / FLOW / OUTPUTS / "001"
    directory.mkdir(parents=True)
    record_failure(
        directory,
        1,
        "transient",
        {"stage": "render", "seed": 42, "detail": "the endpoint did not answer"},
    )

    client = FakeComfyClient()
    with pytest.raises(Refusal) as refused:
        render(run, flow, client, seeds=[42], poll=0)

    message = str(refused.value)
    assert "used its 1 attempt" in message
    assert "001.error.1.transient.json" in message
    # Not the permanent short-circuit's wording, which is the whole of what the
    # classification changed for this stage.
    assert "failed permanently" not in message
    assert client.submissions == []


@pytest.mark.spec("run-directory:atomicity:interrupted-write-leaves-nothing")
def test_an_interrupted_render_leaves_no_png_for_resume_to_skip(
    run: Run, flow: Flow, schema: Schema, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepare(run, {FLOW: flow})

    def interrupted(descriptor: int) -> None:
        raise OSError("the disk went away mid-write")

    monkeypatch.setattr(run_module.os, "fsync", interrupted)

    with pytest.raises(OSError):
        render(
            run,
            flow,
            FakeComfyClient(),
            seeds=[42],
            poll=0,
        )

    directory = run.path / FLOW / OUTPUTS / "001"
    assert not (directory / f"42{flow.output_suffix}").exists()
    assert rendered_seeds(directory, flow.output_suffix) == []


# --- discard ------------------------------------------------------------------


def _kept(before: dict[str, bytes], run: Run, deleted: list[Path]) -> dict[str, bytes]:
    """Return the snapshot `before` with the `deleted` files of `run` left out."""
    gone = {str(path.relative_to(run.path)) for path in deleted}
    return {name: body for name, body in before.items() if name not in gone}


@pytest.mark.spec("image-generation:discard:the-image-and-its-record-are-deleted")
@pytest.mark.spec("image-generation:discard:the-approval-is-left-short")
def test_discarding_a_render_deletes_its_image_and_record_alone(
    run: Run, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    group = reapprove(run, schema, vocabulary, {"count": 2, "seeds": [11, 22]})
    prompt = prompt_artifact(run, flow, schema)
    render(run, flow, FakeComfyClient(), poll=0)
    _, approval = approved_artifact(run, FLOW)
    assert shortfall(run, flow) == 0
    before = snapshot(run.path)
    image = group / f"11{flow.output_suffix}"

    deleted = discard_render(image)

    assert deleted == [image, group / "11.render.json"]
    assert shortfall(run, flow) == 1
    assert rendered_seeds(group, flow.output_suffix) == [22]
    assert (group / "22.render.json").is_file()
    assert approval.is_file() and prompt.is_file()
    assert snapshot(run.path) == _kept(before, run, deleted)


@pytest.mark.spec("image-generation:discard:an-emptied-group-is-removed")
def test_discarding_a_groups_last_render_removes_the_group(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prompt = prompt_artifact(run, flow, schema)
    render(run, flow, FakeComfyClient(), seeds=[42], poll=0)
    group = run.path / FLOW / OUTPUTS / "001"
    _, approval = approved_artifact(run, FLOW)
    before = snapshot(run.path)

    deleted = discard_render(group / f"42{flow.output_suffix}")

    assert deleted == [
        group.absolute() / f"42{flow.output_suffix}",
        group.absolute() / "42.render.json",
        group.absolute(),
    ]
    assert not group.exists()
    assert approval.is_file() and prompt.is_file()
    assert snapshot(run.path) == _kept(before, run, deleted[:-1])


@pytest.mark.spec("image-generation:discard:failure-records-go-with-the-last-render")
def test_a_groups_failure_records_go_with_its_last_render(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prompt = prompt_artifact(run, flow, schema)
    render(run, flow, FakeComfyClient(), seeds=[42, 77], poll=0)
    group = (run.path / FLOW / OUTPUTS / "001").absolute()
    failure = record_failure(
        group, 1, "transient", {"stage": "render", "seed": 7, "detail": "x"}
    )
    _, approval = approved_artifact(run, FLOW)

    first = discard_render(group / f"42{flow.output_suffix}")
    assert first == [group / f"42{flow.output_suffix}", group / "42.render.json"]
    assert failure.is_file() and group.is_dir()

    last = discard_render(group / f"77{flow.output_suffix}")
    assert last == [
        group / f"77{flow.output_suffix}",
        group / "77.render.json",
        failure.absolute(),
        group,
    ]
    assert not group.exists()
    assert approval.is_file() and prompt.is_file()


@pytest.mark.spec("image-generation:discard:a-path-naming-no-render-is-refused")
def test_discarding_a_path_naming_no_render_is_refused(
    run: Run, flow: Flow, schema: Schema
) -> None:
    prompt = prompt_artifact(run, flow, schema)
    render(run, flow, FakeComfyClient(), seeds=[42], poll=0)
    sidecar = run.path / FLOW / OUTPUTS / "001" / "42.render.json"
    before = snapshot(run.path)

    for path in (sidecar, prompt):
        with pytest.raises(Refusal, match=re.escape("<seed>.png")):
            discard_render(path)

    assert snapshot(run.path) == before


# --- the aspect-ratio ceiling -------------------------------------------------

# The third of the three ceilings `isekai.shared.image` states, enforced where a target
# is computed rather than where a header is read. What it bounds and why is beside
# the constant; what is asserted here is that it refuses, that it refuses per
# photograph, and that it does not refuse what merely reaches it.


def _photo(tmp_path: Path, name: str, width: int, height: int) -> Path:
    """Write a photograph of exactly this size and return its path."""
    path = tmp_path / name
    path.write_bytes(jpeg_bytes(width, height))
    return path


@pytest.mark.spec(
    "image-generation:working-resolution:an-extreme-aspect-ratio-is-refused"
)
def test_a_photograph_whose_target_passes_the_long_side_bound_is_refused(
    tmp_path: Path,
) -> None:
    photo = _photo(tmp_path, "panorama.jpg", 5000, 1000)

    with pytest.raises(Refusal) as refused:
        photo_resolution(photo)

    # A `Refusal`, not a `SystemExit`: the batch must survive one extreme
    # photograph the same way it survives one unreadable header.
    message = str(refused.value)
    assert photo.name in message
    assert "5120" in message and "1024" in message
    assert str(MAX_TARGET_LONG_SIDE) in message


@pytest.mark.spec(
    "image-generation:working-resolution:an-extreme-aspect-ratio-is-refused"
)
def test_a_photograph_at_exactly_the_bound_is_still_rendered(tmp_path: Path) -> None:
    # 4:1 exactly. The bound refuses what is past it, not what reaches it.
    photo = _photo(tmp_path, "wide.jpg", 4096, 1024)

    assert photo_resolution(photo) == (MAX_TARGET_LONG_SIDE, 1024)


@pytest.mark.spec("image-generation:seeds:seeds-are-drawn-at-full-64-bit-width")
def test_a_drawn_seed_spans_the_full_sampler_width() -> None:
    # Carried forward from `workflow-mutation:jitter:seed-is-64-bit`, which was
    # the only binding on the width in the living spec. An output is named by its
    # seed, so the seed space is the reproducibility contract at its finest grain
    # and narrowing it raises the collision rate the drawing rule already guards.
    assert SEED_BITS == 64

    class _Widest(random.Random):
        """A source answering with the widest value the width it is asked for allows."""

        asked: list[int] = []

        def getrandbits(self, k: int) -> int:
            self.asked.append(k)
            return (1 << k) - 1

    source = _Widest()
    drawn = draw_seeds(1, source)

    # The width comes from the one constant rather than a literal at the draw:
    # a repeated literal is a second place to change and a silent way to disagree.
    assert source.asked == [SEED_BITS]
    assert drawn == [2**64 - 1]


# --- a flow that declares fewer roles ------------------------------------------


@pytest.mark.spec("image-generation:roles:optional-roles-are-not-assumed")
def test_a_flow_with_fewer_roles_builds_its_graph(
    tmp_path: Path,
) -> None:
    flow = _fewer_roles_flow(tmp_path)
    photo = tmp_path / "fewer.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))

    graph = build_graph(
        flow, photo, "", {"positive": "a, b", "negative": "bad"}, seed=7
    )

    assert graph["3"]["inputs"]["text"] == "a, b"
    assert graph["4"]["inputs"]["text"] == "bad"
    assert graph["9"]["inputs"]["width"] == photo_resolution(photo)[0]
    assert graph["10"]["inputs"]["seed"] == 7
    assert graph["10"]["inputs"]["cfg"] == 5


@pytest.mark.spec("image-generation:roles:optional-roles-are-not-assumed")
def test_a_flow_with_fewer_roles_patches_only_what_it_declares(tmp_path: Path) -> None:
    flow = _fewer_roles_flow(tmp_path)
    photo = tmp_path / "fewer.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    before = flow.graph()

    graph = build_graph(flow, photo, "", {"positive": "a", "negative": "b"}, seed=1)

    assert set(graph) == set(before)
    assert set(graph) == {"3", "4", "9", "10"}


@pytest.mark.spec("image-generation:roles:optional-roles-are-not-assumed")
def test_a_flow_declaring_fewer_roles_renders(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    made, flow = _run_for_fewer(tmp_path, schema, vocabulary)
    client = FakeComfyClient()

    produced = render(
        made,
        flow,
        client,
        seeds=[11],
        rng=random.Random(0),
    )

    assert [render_.seed for render_ in produced] == [11]
    assert produced[0].image.is_file()


@pytest.mark.spec("image-generation:roles:undeclared-input-is-not-uploaded")
def test_a_flow_that_declares_no_photograph_uploads_nothing(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    made, flow = _run_for_fewer(tmp_path, schema, vocabulary)
    client = FakeComfyClient()

    assert "photo" not in flow.inputs

    render(
        made,
        flow,
        client,
        seeds=[11],
        rng=random.Random(0),
    )

    assert client.uploaded is None
    assert client.submissions


# --- a grid snap --------------------------------------------------------------

GRID = "grid-roles-v1"
GRID_DOWN, GRID_UP = "36", "37"


def _grid_flow(tmp_path: Path, *, grid: bool = True, **dials: object) -> Flow:
    """Return `_fewer_roles_flow` with an `ImageScale` down and one back up.

    It declares `grid_down` and `grid_up` at cell 8 and `area`, with `dials` set
    over them; without `grid` it declares neither role nor their dials.
    """
    fewer = _fewer_roles_flow(tmp_path)
    graph = fewer.graph()
    for node, source in ((GRID_DOWN, "10"), (GRID_UP, GRID_DOWN)):
        graph[node] = {
            "class_type": "ImageScale",
            "inputs": {
                "upscale_method": "nearest-exact",
                "width": 64,
                "height": 64,
                "crop": "disabled",
                "image": [source, 0],
            },
        }
    manifest = json.loads((fewer.path / MANIFEST_NAME).read_text())
    manifest["flow"] = GRID
    if grid:
        manifest["nodes"].update(grid_down=GRID_DOWN, grid_up=GRID_UP)
        manifest["dials"].update({"grid_cell": 8, "grid_method": "area", **dials})
    root = tmp_path / "scratch-flows" / GRID
    root.mkdir()
    (root / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2) + "\n")
    (root / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    (root / SCHEMA_NAME).write_bytes((fewer.path / SCHEMA_NAME).read_bytes())
    return load_flow(GRID, root.parent)


def _grid_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, flow: Flow
) -> tuple[str, tuple[int, int], FakeComfyClient]:
    """Return the refusal rendering `flow` gives, its canvas, and the client."""
    made = _approved_for(tmp_path, schema, vocabulary, flow)
    client = FakeComfyClient()

    with pytest.raises(Refusal) as refused:
        render(made, flow, client, seeds=[11], rng=random.Random(0))

    return str(refused.value), photo_resolution(made.photo), client


@pytest.mark.spec("image-generation:grid:the-grid-is-patched-from-the-photographs-size")
def test_the_grid_is_patched_from_the_photographs_size(tmp_path: Path) -> None:
    flow = _grid_flow(tmp_path, grid_method="bicubic")
    photo = _photo_of(tmp_path)
    width, height = photo_resolution(photo)

    graph = build_graph(flow, photo, None, PROMPT, 7)

    down = graph[GRID_DOWN]["inputs"]
    assert (down["width"], down["height"]) == (width // 8, height // 8)
    assert down["upscale_method"] == "bicubic"
    up = graph[GRID_UP]["inputs"]
    assert (up["width"], up["height"]) == (width, height)
    assert up["upscale_method"] == "nearest-exact"


@pytest.mark.spec(
    "image-generation:grid:a-cell-that-does-not-divide-the-canvas-is-refused"
)
@pytest.mark.parametrize("cell", [7, 128, 0, -8, True, "8"])
def test_a_cell_that_does_not_divide_the_canvas_is_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, cell: object
) -> None:
    """7 divides the canvas's width alone, and 128 its height alone."""
    flow = _grid_flow(tmp_path, grid_cell=cell)

    message, (width, height), client = _grid_refused(tmp_path, schema, vocabulary, flow)

    assert f"flow {GRID}: a grid cell of {cell!r}" in message
    assert f"the canvas {width}x{height}" in message
    assert client.submissions == []


@pytest.mark.spec("image-generation:grid:a-method-the-scaler-lacks-is-refused")
@pytest.mark.parametrize("method", ["nearest", "Area"])
def test_a_grid_method_the_scaler_lacks_is_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, method: str
) -> None:
    flow = _grid_flow(tmp_path, grid_method=method)

    message, _, client = _grid_refused(tmp_path, schema, vocabulary, flow)

    assert f"flow {GRID}: `grid_method` {method!r}" in message
    assert client.submissions == []


@pytest.mark.spec("image-generation:grid:a-flow-with-no-grid-roles-builds-as-it-did")
def test_a_flow_with_no_grid_nodes_builds_as_it_did(tmp_path: Path) -> None:
    flow = _grid_flow(tmp_path, grid=False)
    before = flow.graph()

    graph = build_graph(flow, _photo_of(tmp_path), None, PROMPT, 7)

    assert "grid_down" not in flow.nodes and "grid_cell" not in flow.dials
    assert graph[GRID_DOWN] == before[GRID_DOWN]
    assert graph[GRID_UP] == before[GRID_UP]


@pytest.mark.spec("image-generation:pixel:it-builds-its-grid-from-the-photographs-size")
def test_the_nova_flow_builds_its_grid_from_the_photographs_size(
    tmp_path: Path,
) -> None:
    flow = load_flow("summon-pixel-ill")
    photo = _photo_of(tmp_path)
    width, height = photo_resolution(photo)

    graph = build_graph(flow, photo, None, PROMPT, 7)

    down = graph[flow.node("grid_down")]["inputs"]
    assert (down["width"], down["height"]) == (width // 8, height // 8)
    assert down["upscale_method"] == "area"
    up = graph[flow.node("grid_up")]["inputs"]
    assert (up["width"], up["height"]) == (width, height)
    assert up["upscale_method"] == "nearest-exact"
    assert graph["1"]["inputs"]["ckpt_name"] == "novaPixelsXL_v30.safetensors"


@pytest.mark.spec_exempt("structural: a choice's dials reach the grid's reader")
def test_a_choice_sets_the_grid(tmp_path: Path) -> None:
    grid = _grid_flow(tmp_path)
    finer = _offering(grid, dials={"grid_cell": 4, "grid_method": "nearest-exact"})
    photo = _photo_of(tmp_path)
    width, height = photo_resolution(photo)

    styled = build_graph(finer, photo, None, PROMPT, 7, model=STYLED)[GRID_DOWN]
    first = build_graph(finer, photo, None, PROMPT, 7)[GRID_DOWN]

    assert (styled["inputs"]["width"], styled["inputs"]["height"]) == (
        width // 4,
        height // 4,
    )
    assert styled["inputs"]["upscale_method"] == "nearest-exact"
    assert (first["inputs"]["width"], first["inputs"]["height"]) == (
        width // 8,
        height // 8,
    )
    assert first["inputs"]["upscale_method"] == "area"


@pytest.mark.spec("image-generation:pixel:its-first-model-builds-without-the-loader")
def test_the_pixel_flows_first_model_builds_without_the_loader(
    tmp_path: Path,
) -> None:
    flow = load_flow("summon-pixel-ill")
    loader = flow.node("lora")

    graph = build_graph(flow, _photo_of(tmp_path), None, PROMPT, 7)

    assert loader not in graph
    assert graph["1"]["inputs"]["ckpt_name"] == "novaPixelsXL_v30.safetensors"
    assert graph["8"]["inputs"]["model"] == ["1", 0]
    assert graph["23"]["inputs"]["clip"] == ["1", 1]


@pytest.mark.spec("image-generation:pixel:its-second-model-builds-a-finer-grid")
def test_the_pixel_flows_second_model_builds_a_finer_grid(tmp_path: Path) -> None:
    flow = load_flow("summon-pixel-ill")
    photo = _photo_of(tmp_path)
    width, height = photo_resolution(photo)

    graph = build_graph(flow, photo, None, PROMPT, 7, model="core")

    down = graph[flow.node("grid_down")]["inputs"]
    assert (down["width"], down["height"]) == (width // 4, height // 4)
    assert down["upscale_method"] == "nearest-exact"
    loader = graph[flow.node("lora")]["inputs"]
    assert loader["lora_name"] == "new_pixel_core-ILL.safetensors"
    assert (loader["strength_model"], loader["strength_clip"]) == (0.8, 0.8)
    assert graph["1"]["inputs"]["ckpt_name"] == "waiIllustriousSDXL_v170.safetensors"
    assert graph["8"]["inputs"]["model"] == [flow.node("lora"), 0]


@pytest.mark.spec("image-generation:cartoon:its-one-model-names-a-civitai-file")
def test_the_cartoon_flow_builds_its_loader_from_its_choice(tmp_path: Path) -> None:
    flow = load_flow("summon-cartoon-ill")
    choice = flow.choice(None)
    assert choice.lora is not None
    loader = flow.node("lora")

    graph = build_graph(flow, _photo_of(tmp_path), None, PROMPT, 7)

    loading = graph[loader]["inputs"]
    assert loading["lora_name"] == choice.lora.name == "Sakimi_Cartoon_Ill.safetensors"
    assert (loading["strength_model"], loading["strength_clip"]) == (0.6, 0.6)
    assert graph["8"]["inputs"]["model"] == [loader, 0]
    assert graph["23"]["inputs"]["clip"] == [loader, 1]
    assert graph["11"]["inputs"]["vae"] == ["1", 2]


# --- what a prompt and a render record ----------------------------------------


@pytest.mark.spec(
    "image-generation:provenance:the-flow-digest-and-the-sheet-are-recorded"
)
def test_a_prompt_and_a_render_record_the_flow_digest_and_the_sheet(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    sheet(made, schema, vocabulary)
    sheet(made, schema, vocabulary, new_version=True)
    review(made, FLOW)
    approve(made, FLOW, schema, vocabulary)
    prepare(made, {FLOW: flow})

    (one,) = render(
        made,
        flow,
        FakeComfyClient(),
        seeds=[42],
        poll=0,
    )

    prompt = read(made.directory(FLOW, PROMPTS) / artifact_name(1), PROMPT_FILE)
    sidecar = read(one.provenance, RENDER_FILE)
    for record in (prompt, sidecar):
        assert record.get("flow_digest") == manifest_digest(FLOW)
        assert record.get("sheet") == 2
        assert record["producer"]["from"] == 1


# --- the model an approval names ----------------------------------------------

STYLED = "styled"
LORA_NODE = "36"
PROMPT = {"positive": "1girl", "negative": "bad"}


def _offering(flow: Flow, **sets: object) -> Flow:
    """Return `flow` offering its own choice, then `styled`, which sets `sets`."""
    styled = dataclasses.replace(Choice(STYLED, "Styled", None, None, {}, {}), **sets)
    return dataclasses.replace(flow, model_choices=(*flow.model_choices, styled))


def _approved_naming(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, offering: Flow
) -> Run:
    """Return a run whose approval of `FLOW` names `styled`, its prompt assembled."""
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    made = open_run(photo, tmp_path / "runs")
    sheet(made, schema, vocabulary)
    draft = review(made, FLOW)
    assert draft is not None
    fields = read(draft, DRAFT_FILE)["fields"]
    save_draft(made, FLOW, fields, model=STYLED, offered=offering.choice_ids)
    approve(made, FLOW, schema, vocabulary, definition=offering)
    prompt_artifact(made, offering, schema)
    return made


def _photo_of(tmp_path: Path) -> Path:
    """Return a photograph a graph is sized from."""
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    return photo


def _behind_a_lora(flow: Flow, tmp_path: Path) -> Flow:
    """Return `flow` with a `LoraLoader` as its `lora` role, each choice a LoRA.

    The loader reads node `1`'s model and clip, and nodes `8` and `23` read it.
    """
    graph = flow.graph()
    graph["8"]["inputs"]["model"] = [LORA_NODE, 0]
    graph["23"]["inputs"]["clip"] = [LORA_NODE, 1]
    graph[LORA_NODE] = {
        "class_type": "LoraLoader",
        "inputs": {
            "lora_name": "own.safetensors",
            "strength_model": 1.0,
            "strength_clip": 1.0,
            "model": ["1", 0],
            "clip": ["1", 1],
        },
    }
    (tmp_path / GRAPH_NAME).write_text(json.dumps(graph))
    own = LoraChoice("own.safetensors", 1.0)
    first = dataclasses.replace(flow.model_choices[0], lora=own)
    styled = Choice(
        STYLED, "Styled", None, LoraChoice("style.safetensors", 0.6), {}, {}
    )
    return dataclasses.replace(
        flow,
        path=tmp_path,
        nodes={**flow.nodes, "lora": LORA_NODE},
        model_choices=(first, styled),
    )


@pytest.mark.spec("image-generation:render-model:a-choices-words-replace-the-flows")
def test_a_choice_sets_the_prompts_words(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    offering = _offering(
        flow, prompt={"trailer": "gothic, dark", "negative": "monochrome"}
    )

    made = _approved_naming(tmp_path, schema, vocabulary, offering)

    body = read(made.directory(FLOW, PROMPTS) / artifact_name(1), PROMPT_FILE)
    assert body["positive"].startswith(flow.prompt["prefix"])
    assert body["positive"].endswith(", gothic, dark")
    assert flow.prompt["trailer"] not in body["positive"]
    assert body["negative"] == "monochrome"


@pytest.mark.spec(
    "image-generation:render-model:a-choices-lora-is-patched-into-the-graph"
)
def test_a_choice_lora_is_patched_into_the_graph(tmp_path: Path, flow: Flow) -> None:
    behind = _behind_a_lora(flow, tmp_path)
    photo = _photo_of(tmp_path)

    styled = build_graph(behind, photo, "up.png", PROMPT, 42, model=STYLED)
    first = build_graph(behind, photo, "up.png", PROMPT, 42)

    loader = styled[LORA_NODE]["inputs"]
    assert loader["lora_name"] == "style.safetensors"
    assert (loader["strength_model"], loader["strength_clip"]) == (0.6, 0.6)
    assert first[LORA_NODE]["inputs"]["lora_name"] == "own.safetensors"
    assert {node for node in styled if styled[node] != first[node]} == {LORA_NODE}


def _loaderless(behind: Flow) -> Flow:
    """Return `behind` with its `styled` choice naming no LoRA."""
    first, styled = behind.model_choices
    plain = dataclasses.replace(styled, lora=None)
    return dataclasses.replace(behind, model_choices=(first, plain))


@pytest.mark.spec(
    "image-generation:render-model:a-choice-without-a-lora-leaves-the-loader-out"
)
def test_a_choice_without_a_lora_leaves_the_loader_out(
    tmp_path: Path, flow: Flow
) -> None:
    behind = _loaderless(_behind_a_lora(flow, tmp_path))
    photo = _photo_of(tmp_path)

    plain = build_graph(behind, photo, "up.png", PROMPT, 42, model=STYLED)
    first = build_graph(behind, photo, "up.png", PROMPT, 42)

    assert LORA_NODE not in plain
    assert plain["8"]["inputs"]["model"] == ["1", 0]
    assert plain["23"]["inputs"]["clip"] == ["1", 1]
    assert not any(
        value[:1] == [LORA_NODE]
        for entry in plain.values()
        for value in entry["inputs"].values()
        if isinstance(value, list)
    )
    assert first[LORA_NODE]["inputs"]["lora_name"] == "own.safetensors"
    assert first["8"]["inputs"]["model"] == [LORA_NODE, 0]


@pytest.mark.spec_exempt("structural: the loader has two outputs")
def test_a_loader_read_at_another_output_is_refused(tmp_path: Path, flow: Flow) -> None:
    """Its twin is the test above, whose readers at 0 and 1 build."""
    behind = _loaderless(_behind_a_lora(flow, tmp_path))
    graph = behind.graph()
    graph["11"]["inputs"]["vae"] = [LORA_NODE, 2]
    (tmp_path / GRAPH_NAME).write_text(json.dumps(graph))

    with pytest.raises(Refusal) as refused:
        build_graph(behind, _photo_of(tmp_path), "up.png", PROMPT, 42, model=STYLED)

    assert f"flow {behind.id}: node 11 reads the loader {LORA_NODE} at [2]" in str(
        refused.value
    )


@pytest.mark.spec(
    "image-generation:render-model:a-choices-lora-is-patched-into-the-graph"
)
def test_a_choice_checkpoint_is_patched_into_the_graph(
    tmp_path: Path, flow: Flow
) -> None:
    offering = _offering(flow, checkpoint="other.safetensors")
    checkpointed = dataclasses.replace(
        offering, nodes={**flow.nodes, "checkpoint": "1"}
    )
    photo = _photo_of(tmp_path)

    styled = build_graph(checkpointed, photo, "up.png", PROMPT, 42, model=STYLED)
    first = build_graph(checkpointed, photo, "up.png", PROMPT, 42)

    assert styled["1"]["inputs"]["ckpt_name"] == "other.safetensors"
    assert first["1"] == flow.graph()["1"]
    assert {node for node in styled if styled[node] != first[node]} == {"1"}


@pytest.mark.spec(
    "image-generation:render-model:a-choices-lora-is-patched-into-the-graph"
)
def test_a_choice_dials_override_the_flows(tmp_path: Path, flow: Flow) -> None:
    tuned = _offering(flow, dials={"cfg": 3, "hires_scale": 1.25})
    photo = _photo_of(tmp_path)
    assert flow.dials["cfg"] != 3 and flow.dials["hires_scale"] != 1.25

    graph = build_graph(tuned, photo, "up.png", PROMPT, 42, model=STYLED)

    assert graph[flow.node("sampler")]["inputs"]["cfg"] == 3
    assert graph[flow.node("hires_sampler")]["inputs"]["cfg"] == 3
    width, height = photo_resolution(photo)
    hires = graph[flow.node("hires_resize")]["inputs"]
    assert (hires["width"], hires["height"]) == (width * 5 // 4, height * 5 // 4)
    identity = graph[flow.node("identity")]["inputs"]
    assert identity["cn_strength"] == flow.dials["identity_cn_strength"]


@pytest.mark.spec("image-generation:render-model:no-model-renders-the-first-choice")
def test_an_approval_naming_no_choice_renders_the_first(run: Run, flow: Flow) -> None:
    approval = run.path / FLOW / "review" / "001.approved.json"
    assert "model" not in read(approval, APPROVED_FILE)
    prepare(run, {FLOW: flow})
    client = FakeComfyClient()

    (one,) = render(run, flow, client, seeds=[42], poll=0)

    patched = set(flow.nodes.values())
    submitted, own = client.submissions[0], flow.graph()
    assert set(submitted) == set(own)
    assert {node for node in own if submitted[node] != own[node]} <= patched
    assert read(one.provenance, RENDER_FILE).get("model") == "wai-v17"


@pytest.mark.spec("image-generation:render-model:an-unoffered-model-is-refused")
def test_an_approval_naming_a_missing_choice_is_refused_before_any_submit(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    made = _approved_naming(tmp_path, schema, vocabulary, _offering(flow))
    client = FakeComfyClient()

    def unread() -> Runtime:
        raise AssertionError("the report was read for a model the flow lacks")

    with pytest.raises(Refusal) as refused:
        render(made, flow, client, runtime=unread, seeds=[42], poll=0)

    message = str(refused.value)
    assert repr(STYLED) in message and "wai-v17" in message
    assert client.submissions == [] and client.uploaded is None


@pytest.mark.spec("image-generation:render-model:a-render-records-its-model")
def test_a_render_records_the_choice_it_applied(
    tmp_path: Path, flow: Flow, schema: Schema, vocabulary: Vocabulary
) -> None:
    offering = _offering(flow)
    made = _approved_naming(tmp_path, schema, vocabulary, offering)

    (one,) = render(made, offering, FakeComfyClient(), seeds=[42], poll=0)

    assert read(one.provenance, RENDER_FILE).get("model") == STYLED


@pytest.mark.spec("comfy-transport:runtime:the-report-is-read-through-the-seam")
def test_the_runtime_is_read_from_the_endpoints_own_report() -> None:
    client = FakeComfyClient()

    assert read_runtime(client) == {
        "comfyui_version": FAKE_SYSTEM["comfyui_version"],
        "python_version": FAKE_SYSTEM["python_version"],
        "pytorch_version": FAKE_SYSTEM["pytorch_version"],
        "device": FAKE_DEVICE,
    }
    assert client.stats_calls == 1


@pytest.mark.spec("comfy-transport:runtime:the-report-is-read-through-the-seam")
def test_the_client_reads_the_report_over_the_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[str] = []

    def answer(request: urllib.request.Request | str) -> io.BytesIO:
        asked.append(url_of(request))
        return io.BytesIO(json.dumps({"system": dict(FAKE_SYSTEM)}).encode())

    stub_comfy(monkeypatch, answer)

    report = ComfyClient("http://127.0.0.1:8188").system_stats()

    assert asked == ["http://127.0.0.1:8188/system_stats"]
    assert report["system"]["comfyui_version"] == FAKE_SYSTEM["comfyui_version"]


@pytest.mark.spec("comfy-transport:runtime:an-unread-report-is-permanent")
@pytest.mark.parametrize(
    "report",
    [
        {"system": None},
        {"system": {"comfyui_version": "0.3.0", "python_version": "3.12.14"}},
        {"devices": []},
    ],
    ids=["null", "a-missing-version", "no-system"],
)
def test_a_report_in_an_unread_shape_is_permanent(report: dict[str, Any]) -> None:
    with pytest.raises(TransportFailure) as refused:
        read_runtime(FakeComfyClient(report=report))

    assert refused.value.kind == "permanent"
    # the transport's own words for any answer in a shape it does not read
    cause = refused.value.__cause__
    assert isinstance(cause, Exception)
    assert str(refused.value) == str(unread(cause))


@pytest.mark.spec("comfy-transport:runtime:an-unfetched-report-keeps-its-kind")
@pytest.mark.parametrize("kind", ["transient", "permanent"])
def test_an_unfetched_report_keeps_the_transports_kind(kind: Kind) -> None:
    failure = TransportFailure(kind, "the endpoint failed with HTTP 502")

    with pytest.raises(TransportFailure) as refused:
        read_runtime(FakeComfyClient(report_failure=failure))

    assert refused.value is failure


@pytest.mark.spec("image-generation:runtime:no-device-records-none")
@pytest.mark.parametrize(
    "report",
    [
        {"system": dict(FAKE_SYSTEM), "devices": []},
        {"system": dict(FAKE_SYSTEM)},
        {"system": dict(FAKE_SYSTEM), "devices": [{"type": "cuda"}]},
        {"system": dict(FAKE_SYSTEM), "devices": [{"name": 7}]},
    ],
    ids=["empty", "absent", "unnamed", "not-text"],
)
def test_a_report_naming_no_device_records_none(report: dict[str, Any]) -> None:
    assert read_runtime(FakeComfyClient(report=report)) == {
        "comfyui_version": FAKE_SYSTEM["comfyui_version"],
        "python_version": FAKE_SYSTEM["python_version"],
        "pytorch_version": FAKE_SYSTEM["pytorch_version"],
    }


@pytest.mark.spec("image-generation:runtime:a-pinned-pod-is-recorded")
@pytest.mark.spec("image-generation:runtime:a-render-records-its-device")
def test_a_render_on_a_pinned_pod_records_its_image_and_runtime(
    tmp_path: Path,
    schema: Schema,
    vocabulary: Vocabulary,
) -> None:
    from isekai.interface import wiring
    from isekai.interface.cli import build_parser, dispatch

    runs = [_run(tmp_path, schema, vocabulary, name) for name in ("ada", "bea")]
    client = FakeComfyClient()
    wired = wiring.Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=client,
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=tmp_path / "runs",
        out=io.StringIO(),
        err=io.StringIO(),
        image=SESSION_IMAGE,
    )
    argv = ["generate", "--flow", FLOW, "--seed", "42", *(run.id for run in runs)]

    assert dispatch(build_parser().parse_args(argv), wired) == 0

    for run in runs:
        sidecar = read(
            run.path / FLOW / OUTPUTS / "001" / "42.render.json", RENDER_FILE
        )
        assert sidecar.get("image") == SESSION_IMAGE
        assert sidecar.get("pinned") is True
        assert sidecar.get("runtime") == read_runtime(FakeComfyClient())
        runtime = sidecar.get("runtime")
        assert runtime is not None
        assert runtime.get("device") == FAKE_DEVICE
    # One report for the session, however many renders it served.
    assert client.stats_calls == 1


@pytest.mark.spec("image-generation:runtime:a-refused-report-is-asked-once")
def test_a_refused_report_is_asked_once_and_submits_nothing(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    from isekai.interface import wiring
    from isekai.interface.cli import build_parser, dispatch

    runs = [_run(tmp_path, schema, vocabulary, name) for name in ("ada", "grace")]
    client = FakeComfyClient(report={"system": None})
    err = io.StringIO()
    wired = wiring.Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=client,
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=tmp_path / "runs",
        out=io.StringIO(),
        err=err,
    )
    argv = ["generate", "--flow", FLOW, "--seed", "42", *(run.id for run in runs)]

    assert dispatch(build_parser().parse_args(argv), wired) == 1

    assert client.stats_calls == 1
    assert client.submissions == []
    assert client.uploaded is None
    assert err.getvalue().count("a shape this build does not read") == len(runs)


class _BlipOnce(FakeComfyClient):
    """An endpoint whose first report request fails transiently, then answers."""

    def system_stats(self) -> dict[str, Any]:
        if self.stats_calls == 0:
            self.stats_calls += 1
            raise TransportFailure("transient", "the endpoint failed with HTTP 502")
        return super().system_stats()


@pytest.mark.spec("image-generation:runtime:a-transient-report-is-asked-again")
def test_a_transient_report_failure_is_asked_again_by_the_next_render(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    from isekai.interface import wiring
    from isekai.interface.cli import build_parser, dispatch

    first, second = (_run(tmp_path, schema, vocabulary, n) for n in ("ada", "grace"))
    client = _BlipOnce()
    err = io.StringIO()
    wired = wiring.Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=client,
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=tmp_path / "runs",
        out=io.StringIO(),
        err=err,
    )
    argv = ["generate", "--flow", FLOW, "--seed", "42", first.id, second.id]

    assert dispatch(build_parser().parse_args(argv), wired) == 1

    assert client.stats_calls == 2
    assert err.getvalue().count("render failed (transient)") == 1
    sidecar = second.path / FLOW / OUTPUTS / "001" / "42.render.json"
    assert read(sidecar, RENDER_FILE).get("runtime") == read_runtime(FakeComfyClient())


@pytest.mark.spec("image-generation:runtime:an-unrecorded-endpoint-is-unpinned")
def test_a_render_with_no_pod_boot_record_is_unpinned(run: Run, flow: Flow) -> None:
    prepare(run, {FLOW: flow})

    (one,) = render(run, flow, FakeComfyClient(), seeds=[42], poll=0)

    sidecar = read(one.provenance, RENDER_FILE)
    assert "image" not in sidecar
    assert sidecar.get("pinned") is False


@pytest.mark.spec("image-generation:runtime:a-complete-batch-reads-no-report")
def test_a_complete_batch_asks_the_endpoint_nothing(run: Run, flow: Flow) -> None:
    prepare(run, {FLOW: flow})
    render(run, flow, FakeComfyClient(), seeds=[42], poll=0)

    def unread() -> Runtime:
        raise AssertionError("the report was read for a complete batch")

    assert (
        render(run, flow, FakeComfyClient(), runtime=unread, seeds=[42], poll=0) == []
    )


# --- another flow's seeds -----------------------------------------------------

CONTROL = "control-anime-wai"


def _seeded_session(
    tmp_path: Path,
    vocabulary: Vocabulary,
    client: FakeComfyClient,
    err: io.StringIO,
) -> Wiring:
    """Return an offline wiring over `tmp_path`'s runs, serving `client`."""
    return Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=client,
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=tmp_path / "runs",
        out=io.StringIO(),
        err=err,
    )


def _assert_nothing_rented(client: FakeComfyClient, run: Run, flow: str) -> None:
    """Assert no endpoint was contacted and `flow` has no outputs under `run`."""
    assert client.submissions == []
    assert client.uploaded is None
    assert client.stats_calls == 0
    assert not (run.path / flow / OUTPUTS).exists()


@pytest.mark.spec("run-directory:layout:a-named-source-is-recorded")
@pytest.mark.spec("image-generation:seeds-from:one-render-per-source-seed")
def test_a_flow_renders_the_seeds_of_its_sources_latest_group(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    from isekai.interface.cli import build_parser, dispatch

    runs = [_run(tmp_path, schema, vocabulary, name) for name in ("ada", "grace")]
    subject = load_flow(FLOW)
    for made in runs:
        # An earlier group on other seeds, so only the latest one can pass.
        prepare(made, {FLOW: subject})
        render(made, subject, FakeComfyClient(), seeds=[7], poll=0)
        review(made, FLOW, new_version=True)
        approve(made, FLOW, schema, vocabulary)
        prepare(made, {FLOW: subject})
        render(made, subject, FakeComfyClient(), seeds=[11, 12], poll=0)
        sheet(made, schema, vocabulary, flow=CONTROL)
        approve(made, CONTROL, schema, vocabulary, source=FLOW)
    sources = [snapshot(made.path / FLOW) for made in runs]
    wired = _seeded_session(tmp_path, vocabulary, FakeComfyClient(), io.StringIO())
    argv = ["generate", "--flow", CONTROL, "--seeds-from", FLOW, *(r.id for r in runs)]

    assert dispatch(build_parser().parse_args(argv), wired) == 0

    # The source flow's artifacts are as they were.
    assert [snapshot(made.path / FLOW) for made in runs] == sources
    for made in runs:
        group = made.path / CONTROL / OUTPUTS / "001"
        assert rendered_seeds(group, load_flow(CONTROL).output_suffix) == [11, 12]
        for seed in (11, 12):
            sidecar = read(group / f"{seed}.render.json", RENDER_FILE)
            assert sidecar.get("seeds_from") == FLOW


@pytest.mark.spec("image-generation:seeds-from:no-source-render-is-refused-first")
def test_a_run_without_a_source_render_is_refused_before_any_endpoint(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, run: Run
) -> None:
    from isekai.interface.cli import build_parser, dispatch

    sheet(run, schema, vocabulary, flow=CONTROL)
    approve(run, CONTROL, schema, vocabulary, source=FLOW)
    client = FakeComfyClient()
    err = io.StringIO()
    wired = _seeded_session(tmp_path, vocabulary, client, err)
    argv = ["generate", "--flow", CONTROL, "--seeds-from", FLOW, run.id]

    assert dispatch(build_parser().parse_args(argv), wired) == 1

    message = err.getvalue()
    assert f"{run.id}: no render of {FLOW}" in message
    remedy = f"python -m isekai render {tmp_path / 'runs'} {FLOW}=1 {CONTROL}={FLOW}`"
    assert remedy in message
    _assert_nothing_rented(client, run, CONTROL)


@pytest.mark.spec("image-generation:seeds-from:a-flow-is-not-its-own-source")
def test_a_flow_named_as_its_own_seed_source_is_refused_naming_it(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, run: Run
) -> None:
    from isekai.interface.cli import build_parser, dispatch

    client = FakeComfyClient()
    err = io.StringIO()
    wired = _seeded_session(tmp_path, vocabulary, client, err)
    argv = ["generate", "--flow", FLOW, "--seeds-from", FLOW, run.id]

    assert dispatch(build_parser().parse_args(argv), wired) == 1

    assert err.getvalue().startswith(f"refused: {FLOW}: a flow is not")
    assert client.submissions == []
    assert not (run.path / FLOW / OUTPUTS).exists()


@pytest.mark.spec("image-generation:seeds-from:excludes-count-and-seeds")
@pytest.mark.parametrize("beside", [["--count", "2"], ["--seed", "7"]])
def test_the_parser_refuses_a_source_beside_a_count_or_a_seed(
    beside: list[str],
) -> None:
    from isekai.interface.cli import build_parser

    with pytest.raises(SystemExit):
        build_parser().parse_args(
            ["generate", "--flow", CONTROL, "--seeds-from", FLOW, *beside]
        )
