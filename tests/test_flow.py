"""The flow manifest: what it declares, what it refuses, and that it cannot drift.

The immutability test is the load-bearing one. An output's path identifies a
configuration only if a flow identifier never silently means something else, so a
changed dial has to fail here rather than change what an existing identifier
renders.
"""

import json
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

import pytest

from isekai.boundary.provision import VOCABULARY_MANIFEST_PATH
from isekai.foundation import edit as registry
from isekai.foundation import video as videos
from isekai.foundation.civitai import civitai_dest, load_civitai_models
from isekai.foundation.flow import (
    GRAPH_NAME,
    KNOWN,
    MANIFEST_NAME,
    MANIFEST_VERSION,
    NO_RULES,
    REQUIRED,
    REQUIRED_NODES,
    RULE_KINDS,
    SAMPLER_DIALS,
    SCHEMA_NAME,
    SIBLINGS,
    TRANSFERRED_INPUTS,
    Choice,
    DraftRules,
    Flow,
    LoraChoice,
    apply_rules,
    assemble,
    dials_read,
    load_flow,
    manifest_digest,
    tracked_flows,
)
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import PHOTO

# The digest of every tracked flow's whole directory, committed here.
#
# **The freeze's job is that nothing changes silently, not that nothing changes.**
# Editing any file in a flow fails the test below naming it, so the move can only
# happen in a change that says so and records what moved.
#
# **A divergence costs a new identifier.** Two flows are only comparable over one
# cohort if an identifier means one configuration, so a variant, another base or a
# second generation is a new flow, not a re-pin. Re-pinning is for the other case,
# where the old configuration is abandoned.
#
# The failure message below gains no "unless" clause -- a test message that
# explains how to evade itself is one that gets evaded.
PINNED: dict[str, str] = {
    "conjure-anime-wai": (
        "c84947f7cd9d566fc2c15aa67842697964c107b296bc5249dc494648a80db0f6"
    ),
    "control-anime-wai": (
        "f4c0fb4ce012abee42e9b9d04e390ce5788cbb37ca15c239fa599ad8aaa35357"
    ),
    "summon-anime-wai": (
        "75edd28673410e3eb74ed51a38ccfc8e8eb24bf2e07c20b8404f6438795dfa96"
    ),
    "summon-cartoon-ill": (
        "d0e4110dcd608d2d7c26306487a08782d15f1f8f400ad271ae319a979c9431ae"
    ),
    "summon-flat-anime-wai": (
        "c022915903ac30098e6d84bf6e132a704a0e63b7079012d45dbdcb0f90bb60fd"
    ),
    "summon-gothic-ill": (
        "834ff82a1581411ade17a03f096e8066b1f975b1c238820e2f722f7704de293e"
    ),
    "summon-pixel-ill": (
        "cbed9b4a0f0d77fb867e75ca23c8b4e7b443f451c413eeef2e5b4ea1ea50fa7d"
    ),
    "summon-semireal-anime-wai": (
        "933091d7963953a7279d2dc38a931dd32925f45471018fa8b96e63c96fbd90dd"
    ),
    "summon-vivid-anime-wai": (
        "80dd8a6cdf6d34832c6db4fa431bd441f1a1742409fbd39e5783d094b6f49cc3"
    ),
}

# The digest of every tracked edit's whole directory, committed here. An edit never
# changes silently either: a move is a change that says so and records what moved
# in `CHANGELOG.md`, which `test_edit_changelog_carries_each_digest` holds.
EDIT_PINNED: dict[str, str] = {
    "tattoo-wai": "fcf0c974352632061e46e97e534ee83b0ca6cb21a25e7ff01857c7682b719348",
}

# The digest of every tracked video recipe's whole directory, committed here, on the
# same terms; `test_video_changelog_carries_each_digest` holds the entry.
VIDEO_PINNED: dict[str, str] = {
    "loop-wan": "2911bff9bf0216a06f4a008a44a06405ad3a74c81ba3afca47759c5e17420ee5",
    "oneway-wan": "3aa1772e55596259d367686603f74eed25a4399ded79de552341a01e4ff45374",
}

# A control flow and the subject it is held equal to; a second control is one line.
CONTROLS: dict[str, str] = {"control-anime-wai": "summon-anime-wai"}


class Style(NamedTuple):
    """The subject a styled flow is held equal to, and the terms it appends."""

    subject: str
    trailer: str
    negative: str


# A styled flow and its style. An empty term adds nothing; a new look is one row.
FLAT = "summon-flat-anime-wai"
STYLED: dict[str, Style] = {
    FLAT: Style(
        "summon-anime-wai",
        "flat color, cel shading, anime coloring, colorful",
        "realistic, photorealistic, 3d, semi-realistic",
    ),
    "summon-semireal-anime-wai": Style("summon-anime-wai", "", ""),
    "summon-vivid-anime-wai": Style(
        "summon-anime-wai",
        "",
        "realistic, photorealistic, 3d, semi-realistic, "
        "monochrome, greyscale, muted color",
    ),
}

# The dials a control zeroes: the face chain, and nothing else.
FACE_DIALS = ("ip_weight", "identity_cn_strength")


@pytest.fixture
def flow() -> Flow:
    """Return the identity flow."""
    return load_flow("summon-anime-wai")


def _scratch(tmp_path: Path, **overrides: object) -> Path:
    """Copy `summon-anime-wai` into a scratch flows root, with fields changed.

    **Every file, not two.** The digest covers the whole directory, so a scratch
    carrying only the manifest and the graph would make the assertion that it
    matches `PINNED` accidentally true of a different set of bytes.
    """
    root = tmp_path / "flows" / "summon-anime-wai"
    root.mkdir(parents=True)
    source = load_flow("summon-anime-wai").path
    document = json.loads((source / MANIFEST_NAME).read_text())
    document.update(overrides)
    (root / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")
    for name in SIBLINGS:
        (root / name).write_bytes((source / name).read_bytes())
    return tmp_path / "flows"


# --- what a manifest declares -------------------------------------------------


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_a_flow_declares_its_inputs_vocabulary_models_and_dials(flow: Flow) -> None:
    assert flow.inputs == ("photo", "sheet")
    assert set(flow.vocabulary) == {"name", "revision", "sha256"}
    assert {model.dest for model in flow.models}
    assert set(flow.dials) >= {
        "cfg",
        "steps",
        "sampler_name",
        "scheduler",
        "denoise",
        "clip_skip",
        "ip_weight",
        "identity_cn_strength",
        "openpose_strength",
        "hires_scale",
        "hires_steps",
        "hires_denoise",
    }


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_no_value_in_a_manifest_is_derived_at_load_time(flow: Flow) -> None:
    document = json.loads((flow.path / MANIFEST_NAME).read_text())

    # Everything the loader returns is a value the file states, verbatim.
    assert document["dials"] == dict(flow.dials)
    assert document["prompt"] == dict(flow.prompt)
    assert document["nodes"] == dict(flow.nodes)
    assert document["models"] == [
        {"dest": model.dest, "sha256": model.sha256} for model in flow.models
    ]


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_the_dials_are_the_measured_ones_and_not_the_graph_files(flow: Flow) -> None:
    # The graph carries the prototype's committed values; every measured run
    # overrode them. A manifest transcribed from the graph would ship a
    # configuration nothing measured.
    graph = flow.graph()
    assert graph[flow.node("sampler")]["inputs"]["cfg"] == 7
    assert flow.dials["cfg"] == 5
    assert graph[flow.node("identity")]["inputs"]["cn_strength"] == 0.5
    assert flow.dials["identity_cn_strength"] == 0.8


@pytest.mark.spec("image-generation:manifest:tracked-flows-are-gate-checked")
def test_every_tracked_flow_parses(tmp_path: Path) -> None:
    assert tracked_flows()
    for name in tracked_flows():
        assert load_flow(name).id == name


@pytest.mark.spec("image-generation:manifest:tracked-flows-are-gate-checked")
def test_the_schema_and_graph_each_flow_needs_are_in_its_directory() -> None:
    vocabulary = json.loads(VOCABULARY_MANIFEST_PATH.read_text())["entries"][0]

    for name in tracked_flows():
        flow = load_flow(name)
        for path in (flow.graph_path, flow.schema_path):
            assert path.is_file(), path
            assert path.parent == flow.path
        assert flow.schema.names
        assert flow.vocabulary["name"] == vocabulary["dest"]
        assert flow.vocabulary["sha256"] == vocabulary["sha256"]
        assert flow.vocabulary["revision"] in vocabulary["sources"][0]


@pytest.mark.spec("image-generation:manifest:a-flow-is-flat-and-its-files-are-named")
def test_a_flow_is_flat_and_holds_its_named_files_and_nothing_else() -> None:
    """The rule names its files rather than tallying them, and asserts both ends.

    **`len(SIBLINGS)` is asserted as well as the set.** The set-equality below
    shrinks on both sides at once -- it would stay green through the removal of a
    sibling and through the silent addition of one, which is exactly the thing
    the freeze exists to make loud. The count is pinned here, and only here, so
    the prose elsewhere carries no numeral.
    """
    assert len(SIBLINGS) == 2
    assert SIBLINGS == (GRAPH_NAME, SCHEMA_NAME)

    for name in tracked_flows():
        flow = load_flow(name)
        document = json.loads((flow.path / MANIFEST_NAME).read_text())

        assert sorted(path.name for path in flow.path.iterdir()) == sorted(
            (MANIFEST_NAME, *SIBLINGS)
        )
        assert [path for path in flow.path.iterdir() if path.is_dir()] == []
        stated = json.dumps(document)
        for filename in (MANIFEST_NAME, *SIBLINGS):
            assert filename not in stated, filename


@pytest.mark.spec("image-generation:manifest:manifest-declares-its-format-version")
def test_the_manifest_declares_the_version_of_its_own_format(flow: Flow) -> None:
    document = json.loads((flow.path / MANIFEST_NAME).read_text())

    assert document["manifest_version"] == MANIFEST_VERSION


@pytest.mark.spec("image-generation:manifest:tracked-flows-are-gate-checked")
def test_every_model_a_flow_declares_has_a_manifest_entry() -> None:
    declared = set(_declared())
    for name in tracked_flows():
        assert {model.dest for model in load_flow(name).models} <= declared


def _declared() -> dict[str, str]:
    """Return each destination either manifest declares, with its digest."""
    from isekai.boundary.provision import load_manifest

    models = {entry["dest"]: entry["sha256"] for entry in load_manifest()["entries"]}
    civitai = {file.dest: file.sha256 for file in load_civitai_models()}
    return models | civitai


@pytest.mark.spec("model-provisioning:civitai:no-file-is-declared-in-both-manifests")
def test_no_file_is_declared_in_both_manifests() -> None:
    from isekai.boundary.provision import load_manifest

    models = {entry["dest"] for entry in load_manifest()["entries"]}
    civitai = {file.dest for file in load_civitai_models()}

    assert models & civitai == set()


@pytest.mark.spec("image-generation:manifest:flow-pins-its-models-by-digest")
def test_every_model_a_flow_declares_carries_the_manifests_digest_for_it() -> None:
    # A destination path does not pin bytes. Re-pinning a checkpoint would
    # otherwise make an existing flow identifier render differently with the gate
    # green, on the 6.9 GB that decides what the image looks like.
    digests = _declared()
    for name in tracked_flows():
        flow = load_flow(name)
        assert flow.models
        for model in flow.models:
            assert model.sha256 == digests[model.dest], (
                f"flow {name} pins {model.dest} to bytes the provisioning "
                "manifest does not declare for it"
            )


@pytest.mark.spec("image-generation:manifest:flow-pins-its-models-by-digest")
def test_a_flow_whose_model_digest_disagrees_fails_naming_the_flow(
    tmp_path: Path,
) -> None:
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    document["models"][0]["sha256"] = "0" * 64
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))
    digests = _declared()

    flow = load_flow("summon-anime-wai", root)
    wrong = [model.dest for model in flow.models if model.sha256 != digests[model.dest]]

    assert wrong == [flow.models[0].dest]


@pytest.mark.spec("image-generation:manifest:flow-pins-its-models-by-digest")
def test_a_flow_whose_civitai_digest_disagrees_fails_naming_the_flow(
    tmp_path: Path,
) -> None:
    civitai = load_civitai_models()[0]
    root = _scratch(tmp_path)
    manifest = root / "summon-anime-wai" / MANIFEST_NAME
    document = json.loads(manifest.read_text())
    document["models"].append({"dest": civitai.dest, "sha256": "0" * 64})
    manifest.write_text(json.dumps(document))
    digests = _declared()

    flow = load_flow("summon-anime-wai", root)
    wrong = [model.dest for model in flow.models if model.sha256 != digests[model.dest]]

    assert wrong == [civitai.dest]


@pytest.mark.spec("image-generation:manifest:tracked-flows-are-gate-checked")
def test_every_model_a_flows_graph_needs_is_declared_by_that_flow() -> None:
    # Everything the graph names *and* everything its nodes fetch while naming
    # nothing. The gate is where an unpinned artifact is caught, so the list
    # being complete is what the check is worth.
    from isekai.boundary.provision import (
        annotator_files,
        graph_model_files,
        load_manifest,
        manifest_dest,
        self_fetched_model_files,
        unclassified_node_classes,
    )

    manifest = load_manifest()
    civitai = load_civitai_models()
    for name in tracked_flows():
        flow = load_flow(name)
        graph = flow.graph()
        assert unclassified_node_classes(graph) == []
        needed = (
            graph_model_files(graph)
            + self_fetched_model_files(graph)
            + annotator_files(graph)
        )
        assert needed
        pinned = {model.dest for model in flow.models}
        for filename in needed:
            dest = manifest_dest(filename, manifest) or civitai_dest(filename, civitai)
            assert dest is not None, filename
            assert dest in pinned, filename


# --- refusals -----------------------------------------------------------------


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
@pytest.mark.parametrize("field", REQUIRED)
def test_a_manifest_missing_a_declared_field_is_refused_naming_it(
    tmp_path: Path, field: str
) -> None:
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    del document[field]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert field in str(refused.value)


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
def test_a_manifest_missing_a_prompt_fragment_is_refused_naming_it(
    tmp_path: Path,
) -> None:
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    del document["prompt"]["trailer"]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "trailer" in str(refused.value)


@pytest.mark.spec("image-generation:roles:a-missing-required-role-is-refused-offline")
@pytest.mark.parametrize("role", REQUIRED_NODES)
def test_a_flow_declaring_fewer_than_the_required_nodes_is_refused(
    tmp_path: Path, role: str
) -> None:
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    del document["nodes"][role]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert role in str(refused.value)


# --- what a role costs, and where its node has to be --------------------------


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
@pytest.mark.parametrize("dial", sorted(set(SAMPLER_DIALS)))
def test_a_manifest_missing_a_dial_its_own_roles_read_is_refused_naming_it(
    tmp_path: Path, dial: str
) -> None:
    """Unchecked, a manifest with an incomplete `dials` block would load clean.

    It would then pass the gate, rent the pod, upload the photograph, and raise a
    bare `KeyError` out of `patch()` -- not a `Refusal`, so `across` would never
    collect it and the rest of the batch would die with it.
    """
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    del document["dials"][dial]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert dial in str(refused.value)
    assert "`dials` declares no" in str(refused.value)


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
def test_a_dial_no_declared_role_reads_is_not_required(tmp_path: Path) -> None:
    """Role-conditional, never a flat list.

    A flat *every dial in a fixed list is present* check rejects
    `conjure-anime-wai`, which declares no identity adapter and no pose
    preprocessor and is correct. Asserted here on a scratch rather than only by
    the tracked flows below, so the property survives a change to either of
    them.
    """
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    document["inputs"] = [name for name in document["inputs"] if name != "photo"]
    for role in ("identity", "openpose", "photo"):
        del document["nodes"][role]
    for dial in ("ip_weight", "identity_cn_strength", "openpose_strength"):
        del document["dials"][dial]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    loaded = load_flow("summon-anime-wai", root)

    assert "ip_weight" not in loaded.dials
    assert "identity" not in loaded.nodes


@pytest.mark.spec("cli:manifest:a-dangling-node-id-is-refused-at-load")
def test_a_role_naming_a_node_the_graph_does_not_carry_is_refused(
    tmp_path: Path,
) -> None:
    """Nothing locates a node by class, so a dangling id agrees with nothing.

    Unchecked, it would agree with the gate too, right up to the rented machine.
    """
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    document["nodes"]["sampler"] = "9999"
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "sampler -> 9999" in str(refused.value)
    assert GRAPH_NAME in str(refused.value)


GRID_NODES = {"grid_down": "32", "grid_up": "22"}
GRID_DIALS = {"grid_cell": 8, "grid_method": "area"}


def _gridded(
    tmp_path: Path, roles: Mapping[str, str], dials: Mapping[str, object]
) -> Path:
    """Return a scratch flows root whose identity flow adds `roles` and `dials`."""
    root = _scratch(tmp_path)
    manifest = root / "summon-anime-wai" / MANIFEST_NAME
    document = json.loads(manifest.read_text())
    document["nodes"].update(roles)
    document["dials"].update(dials)
    manifest.write_text(json.dumps(document))
    return root


@pytest.mark.spec("image-generation:grid:a-grid-role-costs-its-dials")
@pytest.mark.parametrize("dial", sorted(GRID_DIALS))
def test_a_grid_role_costs_its_dials(tmp_path: Path, dial: str) -> None:
    lacking = {name: value for name, value in GRID_DIALS.items() if name != dial}
    root = _gridded(tmp_path / "lacking", GRID_NODES, lacking)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert f"`dials` declares no {dial}," in str(refused.value)
    whole = _gridded(tmp_path / "whole", GRID_NODES, GRID_DIALS)
    assert load_flow("summon-anime-wai", whole).dials[dial] == GRID_DIALS[dial]


@pytest.mark.spec("image-generation:grid:one-grid-role-without-the-other-is-refused")
@pytest.mark.parametrize("role", sorted(GRID_NODES))
def test_a_flow_declaring_one_grid_role_without_the_other_is_refused(
    tmp_path: Path, role: str
) -> None:
    (missing,) = (name for name in GRID_NODES if name != role)
    alone = _gridded(tmp_path / "alone", {role: GRID_NODES[role]}, GRID_DIALS)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", alone)

    assert str(refused.value).startswith(f"summon-anime-wai/{MANIFEST_NAME}:")
    assert f"no {missing!r}" in str(refused.value)
    both = _gridded(tmp_path / "both", GRID_NODES, GRID_DIALS)
    loaded = load_flow("summon-anime-wai", both)
    assert {name: loaded.node(name) for name in GRID_NODES} == GRID_NODES


@pytest.mark.spec_exempt("structural: two grid roles name two nodes")
def test_a_flow_naming_one_node_for_both_grid_roles_is_refused(tmp_path: Path) -> None:
    same = _gridded(tmp_path / "same", {"grid_down": "32", "grid_up": "32"}, GRID_DIALS)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", same)

    assert "one node for both grid roles" in str(refused.value)


@pytest.mark.spec("cli:manifest:every-tracked-role-resolves")
@pytest.mark.parametrize("name", tracked_flows())
def test_every_role_a_tracked_flow_names_resolves_in_its_own_graph(
    name: str,
) -> None:
    loaded = load_flow(name)
    committed = loaded.graph()

    assert loaded.nodes
    assert [role for role, node in loaded.nodes.items() if node not in committed] == []


@pytest.mark.spec("cli:manifest:every-tracked-dial-is-read")
@pytest.mark.parametrize("name", tracked_flows())
def test_every_dial_a_tracked_flow_declares_is_one_of_its_roles_reads(
    name: str,
) -> None:
    """Both directions, on every flow: nothing missing, and nothing spare.

    The refusal in `load_flow` only checks the first. This checks the second as
    a property of the flows that ship -- 12/12 for `summon-anime-wai` and 9/9
    for `conjure-anime-wai` -- so a dial added to `ROLE_DIALS` for a role
    nothing declares, or left in a manifest after its role went away, fails
    here rather than sitting unread.
    """
    loaded = load_flow(name)

    assert set(loaded.dials) == dials_read(loaded.nodes)


@pytest.mark.spec("image-generation:roles:transferred-input-and-node-must-agree")
@pytest.mark.parametrize("key", ["inputs", "nodes"])
def test_a_flow_declaring_a_photograph_on_one_side_only_is_refused(
    tmp_path: Path, key: str
) -> None:
    # Declared under `nodes` alone, the photograph is never uploaded and the
    # `LoadImage` node keeps the filename committed inside `graph.json` -- a
    # render of whoever that file names. Declared under `inputs` alone, it is
    # uploaded and read nowhere. Both are refused here, off any endpoint.
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    if key == "inputs":
        document["inputs"] = [name for name in document["inputs"] if name != "photo"]
    else:
        del document["nodes"]["photo"]
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "summon-anime-wai" in str(refused.value)
    assert f"`{key}` declares no 'photo'" in str(refused.value)


@pytest.mark.spec("image-generation:roles:transferred-input-and-node-must-agree")
def test_the_tracked_flow_declares_its_photograph_on_both_sides(flow: Flow) -> None:
    """`summon-anime-wai`, which is the only tracked flow that transfers one.

    Singular on purpose: `conjure-anime-wai` declares `inputs: ["sheet"]` and no
    `photo` node, so the property holds there vacuously and asserting it would
    advertise coverage the second flow does not give. The `flow` fixture is the
    identity flow and is not parametrized.
    """
    assert TRANSFERRED_INPUTS == ("photo",)
    for name in TRANSFERRED_INPUTS:
        assert (name in flow.inputs) == (name in flow.nodes)


@pytest.mark.spec("image-generation:roles:a-missing-required-role-is-refused-offline")
def test_the_required_roles_are_the_four_every_image_flow_has(flow: Flow) -> None:
    assert REQUIRED_NODES == ("positive", "negative", "latent", "sampler")
    assert set(REQUIRED_NODES) <= set(flow.nodes)


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
@pytest.mark.parametrize("sibling", SIBLINGS)
def test_a_flow_missing_one_of_its_named_files_is_refused_naming_it(
    tmp_path: Path, sibling: str
) -> None:
    root = _scratch(tmp_path)
    (root / "summon-anime-wai" / sibling).unlink()

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert sibling in str(refused.value)


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
def test_refusing_a_manifest_does_not_require_the_flow_to_be_executed(
    tmp_path: Path,
) -> None:
    root = _scratch(tmp_path)
    (root / "summon-anime-wai" / GRAPH_NAME).unlink()

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert GRAPH_NAME in str(refused.value)


@pytest.mark.spec("image-generation:manifest:manifest-declares-its-format-version")
def test_a_manifest_from_an_unknown_version_is_refused(tmp_path: Path) -> None:
    root = _scratch(tmp_path, manifest_version=MANIFEST_VERSION + 1)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    message = str(refused.value)
    assert str(MANIFEST_VERSION + 1) in message
    assert "upgrade isekai" in message


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
def test_a_manifest_that_calls_itself_something_else_is_refused(
    tmp_path: Path,
) -> None:
    root = _scratch(tmp_path, flow="summon-anime-wai-2")

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "summon-anime-wai-2" in str(refused.value)


@pytest.mark.spec("image-generation:manifest:invalid-manifest-names-the-field")
def test_a_flow_that_does_not_exist_is_refused_naming_the_ones_that_do(
    tmp_path: Path,
) -> None:
    with pytest.raises(Refusal) as refused:
        load_flow("summon-v9")

    assert "summon-anime-wai" in str(refused.value)


# --- immutability -------------------------------------------------------------


@pytest.mark.spec("image-generation:immutability:flow-manifest-is-pinned-by-equality")
@pytest.mark.parametrize("name", sorted(PINNED))
def test_every_tracked_flow_matches_its_committed_digest(name: str) -> None:
    assert manifest_digest(name) == PINNED[name], (
        f"flow {name} has changed. A changed dial, prompt fragment or graph does "
        "not edit a flow -- it means a new flow identifier. Add the new flow "
        "rather than updating this digest."
    )


@pytest.mark.spec("image-generation:immutability:a-re-pin-is-recorded")
def test_a_re_pin_leaves_a_record_a_later_reader_can_find() -> None:
    """Every committed digest appears in the changelog that moved it there.

    **Nothing on disk says which side of a re-pin a run falls on** -- a run's
    provenance records the graph digest, not the flow directory's -- so the only
    place a later reader learns that the bytes a run was produced from no longer
    exist is the prose of the change that moved it. `CHANGELOG.md` is that prose's
    home: a re-pinned flow's bullet names its new digest.

    **The digest is the witness, not the flow's name.** A name enters the
    changelog when the flow is introduced and stays there, so asserting it would
    pass for every re-pin that ever forgot to record itself. A digest is what a
    re-pin actually moves, so requiring each one to appear fires exactly when a
    digest changes and no entry says so.

    `CHANGELOG.md` is history and `PINNED` stays authoritative, so this makes no
    second source of truth: nothing reads a digest back out of the changelog.
    """
    changelog = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text()

    for name, digest in PINNED.items():
        assert digest in changelog, (
            f"flow {name} is pinned at {digest[:12]}... and no CHANGELOG.md entry "
            "carries that digest. A re-pin owes a statement of what moved, and a "
            "new flow a statement of what it is, in prose a later reader can find."
        )


@pytest.mark.spec("image-generation:immutability:flow-manifest-is-pinned-by-equality")
def test_every_tracked_flow_is_pinned_at_all() -> None:
    assert sorted(PINNED) == tracked_flows()


@pytest.mark.spec("run-directory:layout:photo-is-no-flow")
def test_no_tracked_flow_is_named_photo() -> None:
    assert PHOTO not in tracked_flows()


@pytest.mark.spec("image-generation:immutability:flow-manifest-is-pinned-by-equality")
def test_editing_a_dial_in_a_scratch_copy_changes_the_digest(tmp_path: Path) -> None:
    root = _scratch(tmp_path)
    assert manifest_digest("summon-anime-wai", root) == PINNED["summon-anime-wai"]

    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    document["dials"]["cfg"] = 6
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(
        json.dumps(document, indent=2) + "\n"
    )

    assert manifest_digest("summon-anime-wai", root) != PINNED["summon-anime-wai"]


@pytest.mark.spec("image-generation:immutability:flow-manifest-is-pinned-by-equality")
def test_editing_the_graph_changes_the_digest_too(tmp_path: Path) -> None:
    root = _scratch(tmp_path)
    graph = json.loads((root / "summon-anime-wai" / GRAPH_NAME).read_text())
    graph["10"]["inputs"]["steps"] = 30
    (root / "summon-anime-wai" / GRAPH_NAME).write_text(
        json.dumps(graph, indent=2) + "\n"
    )

    assert manifest_digest("summon-anime-wai", root) != PINNED["summon-anime-wai"]


@pytest.mark.spec("image-generation:immutability:flow-manifest-is-pinned-by-equality")
@pytest.mark.parametrize("sibling", SIBLINGS)
def test_editing_any_of_its_named_files_changes_the_digest(
    tmp_path: Path, sibling: str
) -> None:
    root = _scratch(tmp_path)
    assert manifest_digest("summon-anime-wai", root) == PINNED["summon-anime-wai"]

    path = root / "summon-anime-wai" / sibling
    path.write_bytes(path.read_bytes() + b"\n")

    assert manifest_digest("summon-anime-wai", root) != PINNED["summon-anime-wai"]


@pytest.mark.spec("image-generation:immutability:a-new-file-moves-the-digest")
def test_adding_a_new_file_to_a_flow_moves_its_digest(tmp_path: Path) -> None:
    # The property the fold rests on: the freeze covers the directory, not a
    # named pair. A further declared value has to move the digest, or holding the
    # schema inside the flow means less than its own sentence.
    root = _scratch(tmp_path)
    assert manifest_digest("summon-anime-wai", root) == PINNED["summon-anime-wai"]

    (root / "summon-anime-wai" / "extra.briefing.md").write_text(
        "a further declared value\n"
    )

    assert manifest_digest("summon-anime-wai", root) != PINNED["summon-anime-wai"]


# --- assembly -----------------------------------------------------------------


@pytest.mark.spec("image-generation:assembly:prompt-comes-from-sheet-and-dials")
def test_a_prompt_is_the_flows_fragments_and_the_sheets_fields_in_schema_order(
    flow: Flow,
) -> None:
    schema = flow.schema
    fields = {name: [] for name in schema.names}
    fields["count"] = ["1girl", "solo"]
    fields["hair_colour"] = ["brown hair"]
    fields["background"] = ["indoors"]

    positive, negative = assemble(fields, schema.names, flow)

    assert positive == (
        "masterpiece, best quality, amazing quality, newest, "
        "1girl, solo, brown hair, indoors, "
        "anime screencap, detailed eyes, soft lighting"
    )
    assert negative == flow.prompt["negative"]


@pytest.mark.spec("image-generation:assembly:prompt-comes-from-sheet-and-dials")
def test_no_text_is_taken_from_the_graphs_own_committed_strings(
    tmp_path: Path,
) -> None:
    """Assembly ignores the graph's committed strings, proved against a witness.

    **Run on a scratch flow whose graph carries a distinctive negative**, not on
    the tracked one. The tracked graphs' negative node is empty, and asserting
    that emptiness against the tracked flow would be asserting the fixture --
    `negative != ""` holds for any non-empty prompt, so the leak this scenario
    exists to catch would have nothing to fail on. Planting a string the
    manifest cannot supply keeps a witness that can.
    """
    root = _scratch(tmp_path)
    scratch = root / "summon-anime-wai"
    flow = load_flow("summon-anime-wai", root)
    schema = flow.schema

    graph = json.loads((scratch / GRAPH_NAME).read_text())
    graph[flow.node("negative")]["inputs"]["text"] = "a string no manifest carries"
    (scratch / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")

    flow = load_flow("summon-anime-wai", root)
    committed = flow.graph()[flow.node("positive")]["inputs"]["text"]
    committed_negative = flow.graph()[flow.node("negative")]["inputs"]["text"]

    positive, negative = assemble(
        {name: [] for name in schema.names}, schema.names, flow
    )

    assert committed not in positive
    assert committed_negative not in negative
    assert negative == flow.prompt["negative"]


@pytest.mark.spec("image-generation:assembly:prompt-comes-from-sheet-and-dials")
def test_every_tracked_flows_graph_carries_no_negative_of_its_own() -> None:
    # The other half, on the tracked flows: `flow.json`'s fragment is the only
    # negative there is. `generate.py` patches this node on every render, so a
    # string here would be dead data that reads like a second source of truth,
    # and would drift unnoticed.
    for name in tracked_flows():
        tracked = load_flow(name)
        node = tracked.graph()[tracked.node("negative")]["inputs"]["text"]
        assert node == "", f"{name}'s graph carries a negative of its own: {node!r}"


@pytest.mark.spec("image-generation:assembly:prompt-comes-from-sheet-and-dials")
def test_the_fields_appear_in_the_order_the_schema_declares(flow: Flow) -> None:
    schema = flow.schema
    fields = {name: [f"tag-{i}"] for i, name in enumerate(schema.names)}

    positive, _ = assemble(fields, schema.names, flow)

    order = [positive.index(f"tag-{i}") for i in range(len(schema.names))]
    assert order == sorted(order)


# --- the allowlist ------------------------------------------------------------


@pytest.mark.spec("image-generation:manifest:unknown-key-is-refused")
def test_an_unrecognised_manifest_key_is_refused_naming_it(tmp_path: Path) -> None:
    root = _scratch(tmp_path, quality="high")

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "quality" in str(refused.value)


@pytest.mark.spec("image-generation:manifest:unknown-key-is-refused")
def test_refusing_an_unknown_key_does_not_require_the_flow_to_be_executed(
    tmp_path: Path,
) -> None:
    """The graph is gone and the refusal still fires, so nothing read it.

    The same shape as the sibling-file test above: an unknown key is caught by
    reading the manifest, not by running the flow that carries it.
    """
    root = _scratch(tmp_path, quality="high")
    (root / "summon-anime-wai" / GRAPH_NAME).unlink()

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "quality" in str(refused.value)


def _misspelled(tmp_path: Path, typo: str) -> Refusal:
    """Return the refusal from a manifest whose tagger key is written `typo`."""
    root = _scratch(tmp_path)
    document = json.loads((root / "summon-anime-wai" / MANIFEST_NAME).read_text())
    document[typo] = document.pop("tagger")
    (root / "summon-anime-wai" / MANIFEST_NAME).write_text(json.dumps(document))

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)
    return refused.value


@pytest.mark.spec("image-generation:manifest:a-misspelled-key-is-refused")
@pytest.mark.parametrize("typo", ["taggr", "Tagger", "tagger_on"])
def test_a_misspelled_key_is_refused_naming_what_was_written(
    tmp_path: Path, typo: str
) -> None:
    """What a flat manifest buys, and it costs no new check.

    A nested block would need an allowlist of its own -- `{"sortr": "x"}` inside
    it would load clean -- and a top-level key is guarded by the allowlist that
    exists. Each of these fails twice at once, as an unknown key *and* as a
    missing one, and the allowlist runs first so the message names the key the
    operator actually wrote rather than the one he did not.
    """
    assert typo not in KNOWN

    assert typo in str(_misspelled(tmp_path, typo))


@pytest.mark.spec("image-generation:manifest:unknown-key-is-refused")
def test_every_key_this_build_reads_is_required() -> None:
    """There is no optional key, which is what leaves the allowlist doing it all.

    `KNOWN` and `REQUIRED` are the same tuple -- so a misspelling cannot be
    indistinguishable from a deliberate omission, because there are no
    deliberate omissions.
    """
    assert MANIFEST_VERSION == 6
    assert KNOWN == REQUIRED
    assert "model" not in REQUIRED
    assert "tagger" in REQUIRED
    assert {"model_choices", "draft"} <= set(REQUIRED)


# --- the tagger key -----------------------------------------------------------


@pytest.mark.spec("image-generation:tagger:flow-declares-whether-it-is-tagged")
@pytest.mark.parametrize("value", [True, False])
def test_a_flow_is_loaded_with_the_tagger_value_it_declares(
    tmp_path: Path, value: bool
) -> None:
    root = _scratch(tmp_path, tagger=value)

    assert load_flow("summon-anime-wai", root).tagger is value


@pytest.mark.spec("image-generation:tagger:flow-declares-whether-it-is-tagged")
def test_the_tracked_flows_each_declare_the_tagger() -> None:
    for name in tracked_flows():
        document = json.loads((load_flow(name).path / MANIFEST_NAME).read_text())
        assert document["tagger"] is True
        assert load_flow(name).tagger is True


@pytest.mark.spec("image-generation:tagger:an-absent-declaration-is-refused")
def test_a_manifest_declaring_nothing_about_the_tagger_is_refused_naming_the_key(
    tmp_path: Path,
) -> None:
    root = _scratch(tmp_path)
    manifest = root / "summon-anime-wai" / MANIFEST_NAME
    document = json.loads(manifest.read_text())
    del document["tagger"]
    manifest.write_text(json.dumps(document))
    # Gone, so nothing past the manifest can have been read.
    (root / "summon-anime-wai" / GRAPH_NAME).unlink()

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "tagger" in str(refused.value)


@pytest.mark.spec("image-generation:tagger:a-non-boolean-declaration-is-refused")
@pytest.mark.parametrize("value", ["false", "true", 0, 1, None])
def test_a_tagger_that_is_not_a_boolean_is_refused_naming_the_key(
    tmp_path: Path, value: object
) -> None:
    root = _scratch(tmp_path, tagger=value)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "`tagger`" in str(refused.value)
    assert repr(value) in str(refused.value)


# --- the models a flow offers -------------------------------------------------

PLAIN = {"id": "wai-v17", "label": "WAI-illustrious v17"}
CHECKPOINT = "waiIllustriousSDXL_v170.safetensors"
LORA = {"name": "style.safetensors", "strength": 0.6}


def _offering(
    tmp_path: Path,
    choices: list[Any],
    roles: dict[str, str] | None = None,
    draft: dict[str, Any] | None = None,
) -> Path:
    """Return a scratch `summon-anime-wai` offering `choices`, `roles` added.

    Each role points at node `1`, the checkpoint loader, which is all a load reads.
    """
    root = _scratch(tmp_path, model_choices=choices)
    manifest = root / "summon-anime-wai" / MANIFEST_NAME
    document = json.loads(manifest.read_text())
    document["nodes"].update(roles or {})
    if draft is not None:
        document["draft"] = draft
    manifest.write_text(json.dumps(document, indent=2) + "\n")
    return root


@pytest.mark.spec("image-generation:models:a-flow-with-no-choice-is-refused")
@pytest.mark.spec("image-generation:models:an-unsafe-or-repeated-id-is-refused")
@pytest.mark.spec("image-generation:models:a-choice-needing-a-missing-role-is-refused")
@pytest.mark.spec("image-generation:models:a-choice-dial-the-flow-lacks-is-refused")
@pytest.mark.parametrize(
    ("choices", "roles", "named"),
    [
        pytest.param([], {}, ["`model_choices`"], id="empty"),
        pytest.param(
            ["wai-v17"], {}, ["'wai-v17'", "not an object"], id="not-an-object"
        ),
        pytest.param(
            [{"id": "wai v17!", "label": "x"}], {}, ["'wai v17!'"], id="unsafe-id"
        ),
        pytest.param(
            [PLAIN, {**PLAIN, "label": "again"}],
            {},
            ["repeats", "wai-v17"],
            id="repeated-id",
        ),
        pytest.param(
            [{**PLAIN, "weight": 1}], {}, ["'wai-v17'", "weight"], id="unknown-key"
        ),
        pytest.param([{"id": "wai-v17"}], {}, ["'wai-v17'", "`label`"], id="no-label"),
        pytest.param(
            [{**PLAIN, "checkpoint": CHECKPOINT}],
            {},
            ["'wai-v17'", "'checkpoint' role"],
            id="checkpoint-without-its-role",
        ),
        pytest.param(
            [{**PLAIN, "lora": LORA}],
            {},
            ["'wai-v17'", "'lora' role"],
            id="lora-without-its-role",
        ),
        pytest.param(
            [{**PLAIN, "lora": {"name": "style.safetensors"}}],
            {"lora": "1"},
            ["'wai-v17'", "`lora`"],
            id="lora-without-a-strength",
        ),
        pytest.param(
            [{**PLAIN, "dials": {"grid_cell": 8}}],
            {},
            ["'wai-v17'", "grid_cell"],
            id="dial-the-flow-lacks",
        ),
        pytest.param(
            [{**PLAIN, "prompt": {"separator": "; "}}],
            {},
            ["'wai-v17'", "separator"],
            id="prompt-key-it-does-not-replace",
        ),
    ],
)
def test_a_choice_that_cannot_resolve_is_refused_at_load(
    tmp_path: Path, choices: list[Any], roles: dict[str, str], named: list[str]
) -> None:
    root = _offering(tmp_path, choices, roles)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    message = str(refused.value)
    assert "summon-anime-wai" in message
    for part in named:
        assert part in message


@pytest.mark.spec("image-generation:models:a-choice-needing-a-missing-role-is-refused")
def test_a_choice_naming_only_what_its_flow_declares_loads(tmp_path: Path) -> None:
    """The twin: every refusal above holds its fire for a choice that resolves."""
    full = {
        **PLAIN,
        "checkpoint": CHECKPOINT,
        "lora": LORA,
        "prompt": {"prefix": "a", "trailer": "b", "negative": "c"},
        "dials": {"cfg": 6},
    }
    other = {"id": "other", "label": "Other", "lora": {**LORA, "strength": 1}}
    root = _offering(tmp_path, [full, other], {"checkpoint": "1", "lora": "1"})

    flow = load_flow("summon-anime-wai", root)

    first = flow.choice(None)
    assert flow.choice_ids == ("wai-v17", "other")
    assert (first.checkpoint, first.lora) == (
        CHECKPOINT,
        LoraChoice("style.safetensors", 0.6),
    )
    assert dict(first.prompt) == full["prompt"]
    assert dict(first.dials) == {"cfg": 6}
    assert flow.choice("other").lora == LoraChoice("style.safetensors", 1.0)
    assert flow.choice("other").checkpoint is None


@pytest.mark.spec(
    "image-generation:models:a-choice-without-a-lora-is-allowed-in-a-lora-flow"
)
def test_a_choice_without_a_lora_is_allowed_in_a_lora_flow(tmp_path: Path) -> None:
    styled = {"id": "styled", "label": "Styled", "lora": LORA}
    root = _offering(tmp_path, [PLAIN, styled], {"lora": "1"})

    flow = load_flow("summon-anime-wai", root)

    assert flow.node("lora") == "1"
    assert flow.choice(None).lora is None
    assert flow.choice("styled").lora == LoraChoice("style.safetensors", 0.6)


@pytest.mark.spec("image-generation:models:a-draft-rule-naming-no-field-is-refused")
@pytest.mark.parametrize(
    ("draft", "named"),
    [
        *(
            pytest.param(
                {**{other: {} for other in RULE_KINDS}, kind: {"wardrobe": ["x"]}},
                "wardrobe",
                id=f"{kind}-names-no-field",
            )
            for kind in RULE_KINDS
        ),
        pytest.param(
            {**{kind: {} for kind in RULE_KINDS}, "swap": {}}, "swap", id="no-such-rule"
        ),
        pytest.param(
            {**{kind: {} for kind in RULE_KINDS}, "add": {"marks": "makeup"}},
            "`add`",
            id="tags-not-a-list",
        ),
    ],
)
def test_a_draft_rule_naming_no_field_is_refused(
    tmp_path: Path, draft: dict[str, Any], named: str
) -> None:
    root = _offering(tmp_path, [PLAIN], draft=draft)

    with pytest.raises(Refusal) as refused:
        load_flow("summon-anime-wai", root)

    assert "summon-anime-wai" in str(refused.value)
    assert named in str(refused.value)


@pytest.mark.spec("image-generation:models:a-draft-rule-naming-no-field-is-refused")
def test_a_draft_rule_naming_schema_fields_loads_as_declared(tmp_path: Path) -> None:
    """The twin: rules naming the schema's fields load, each read verbatim."""
    draft = {
        "replace": {"clothes": ["black dress", "lace trim"]},
        "add": {"marks": ["makeup"]},
        "drop": {"background": ["white background"]},
    }
    root = _offering(tmp_path, [PLAIN], draft=draft)

    rules = load_flow("summon-anime-wai", root).draft

    assert rules == DraftRules(
        {"clothes": ("black dress", "lace trim")},
        {"marks": ("makeup",)},
        {"background": ("white background",)},
    )


@pytest.mark.spec("image-generation:render-model:a-choices-words-replace-the-flows")
def test_a_choices_words_replace_the_flows(tmp_path: Path) -> None:
    styled = {
        "id": "styled",
        "label": "Styled",
        "prompt": {"trailer": "gothic, dark", "negative": "lens flare"},
    }
    root = _offering(tmp_path, [PLAIN, styled])
    flow = load_flow("summon-anime-wai", root)
    fields = {name: [] for name in flow.schema.names}
    fields["count"] = ["1girl"]

    plain = assemble(fields, flow.schema.names, flow)
    positive, negative = assemble(fields, flow.schema.names, flow, "styled")

    assert plain == assemble(fields, flow.schema.names, flow, "wai-v17")
    assert plain[0].endswith(f"1girl, {flow.prompt['trailer']}")
    assert positive == f"{flow.prompt['prefix']}, 1girl, gothic, dark"
    assert negative == "lens flare"
    with pytest.raises(Refusal) as refused:
        assemble(fields, flow.schema.names, flow, "no-such-model")
    assert "styled" in str(refused.value)


@pytest.mark.spec("review:draft-rules:a-draft-from-a-sheet-starts-by-the-rules")
def test_draft_rules_run_replace_then_add_then_drop() -> None:
    fields = {
        "clothes": ["t-shirt", "jeans"],
        "marks": ["mole"],
        "background": ["white background", "indoors"],
        "hair_colour": ["brown hair"],
    }
    rules = DraftRules(
        replace={"clothes": ("black dress", "lace trim")},
        add={"marks": ("mole", "makeup", "makeup"), "clothes": ("black choker",)},
        drop={"background": ("white background",), "clothes": ("lace trim",)},
    )

    applied = apply_rules(fields, rules)

    assert applied == {
        "clothes": ["black dress", "black choker"],
        "marks": ["mole", "makeup"],
        "background": ["indoors"],
        "hair_colour": ["brown hair"],
    }
    assert fields["clothes"] == ["t-shirt", "jeans"]
    assert apply_rules(fields, NO_RULES) == fields


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
@pytest.mark.parametrize("name", tracked_flows())
def test_a_flow_offers_its_choices_and_the_first_is_the_default(name: str) -> None:
    flow = load_flow(name)
    document = json.loads((flow.path / MANIFEST_NAME).read_text())

    assert flow.choice_ids == tuple(entry["id"] for entry in document["model_choices"])
    assert flow.choice(None) == flow.model_choices[0]
    assert [flow.choice(choice_id) for choice_id in flow.choice_ids] == list(
        flow.model_choices
    )
    assert set(document["draft"]) == set(RULE_KINDS)


@pytest.mark.spec("image-generation:manifest:flow-declares-its-inputs")
def test_the_identity_flow_offers_the_one_plain_wai_choice(flow: Flow) -> None:
    assert flow.model_choices == (
        Choice("wai-v17", "WAI-illustrious v17", None, None, {}, {}),
    )
    assert flow.draft == DraftRules({}, {}, {})


@pytest.mark.spec("image-generation:render-model:an-unoffered-model-is-refused")
@pytest.mark.parametrize("name", tracked_flows())
def test_an_unoffered_choice_is_refused_naming_the_ids(name: str) -> None:
    flow = load_flow(name)

    with pytest.raises(Refusal) as refused:
        flow.choice("no-such-model")

    message = str(refused.value)
    assert "no-such-model" in message
    assert name in message
    for choice_id in flow.choice_ids:
        assert choice_id in message


# Where a choice's file sits in the graph: the role, and the input naming it.
CHOICE_INPUTS = {"checkpoint": "ckpt_name", "lora": "lora_name"}


def _choice_files(choice: Choice) -> dict[str, str]:
    """Return the files a choice names, by the role that loads each."""
    lora = choice.lora.name if choice.lora is not None else None
    named = {"checkpoint": choice.checkpoint, "lora": lora}
    return {role: name for role, name in named.items() if name is not None}


def _graph_disagrees(flow: Flow) -> list[str]:
    """Return the roles whose graph file is not the default choice's.

    e.g. `["checkpoint"]` when the first choice names a checkpoint the graph lacks.
    """
    graph = flow.graph()
    return sorted(
        role
        for role, name in _choice_files(flow.choice(None)).items()
        if graph[flow.node(role)]["inputs"][CHOICE_INPUTS[role]] != name
    )


def _undeclared_choice_files(flow: Flow) -> list[str]:
    """Return each file a choice names that the flow or the models manifest lacks.

    Declared means the manifest has an entry, and the flow pins it at that digest.
    """
    from isekai.boundary.provision import load_manifest, manifest_dest

    manifest = load_manifest()
    civitai = load_civitai_models()
    digests = _declared()
    pinned = {model.dest: model.sha256 for model in flow.models}
    named = [
        name for choice in flow.model_choices for name in _choice_files(choice).values()
    ]
    return sorted(
        name
        for name in set(named)
        if (dest := manifest_dest(name, manifest) or civitai_dest(name, civitai))
        is None
        or pinned.get(dest) != digests[dest]
    )


@pytest.mark.spec("image-generation:models:the-graph-holds-the-default-choices-files")
def test_the_graph_holds_the_default_choices_files(tmp_path: Path) -> None:
    for name in tracked_flows():
        assert _graph_disagrees(load_flow(name)) == [], name

    roles = {"checkpoint": "1"}
    held = _offering(tmp_path / "held", [{**PLAIN, "checkpoint": CHECKPOINT}], roles)
    other = _offering(
        tmp_path / "other", [{**PLAIN, "checkpoint": "x.safetensors"}], roles
    )
    assert _graph_disagrees(load_flow("summon-anime-wai", held)) == []
    assert _graph_disagrees(load_flow("summon-anime-wai", other)) == ["checkpoint"]


@pytest.mark.spec("image-generation:models:the-graph-holds-the-default-choices-files")
@pytest.mark.spec(
    "model-provisioning:loras:every-file-a-choice-names-is-in-the-manifest"
)
@pytest.mark.spec(
    "model-provisioning:civitai:a-file-a-choice-names-is-held-to-a-manifest-and-its-flow"
)
def test_every_file_a_choice_names_is_declared_by_the_flow_and_the_manifest(
    tmp_path: Path,
) -> None:
    for name in tracked_flows():
        assert _undeclared_choice_files(load_flow(name)) == [], name

    absent = {"id": "absent", "label": "Absent", "checkpoint": "absent.safetensors"}
    root = _offering(
        tmp_path, [{**PLAIN, "checkpoint": CHECKPOINT}, absent], {"checkpoint": "1"}
    )
    assert _undeclared_choice_files(load_flow("summon-anime-wai", root)) == [
        "absent.safetensors"
    ]


# --- a variant equals its subject ---------------------------------------------


def _pair(tmp_path: Path, variant: str, subject: str) -> tuple[Path, Path]:
    """Copy a tracked variant and its subject into a scratch root."""
    return (
        shutil.copytree(load_flow(variant).path, tmp_path / variant),
        shutil.copytree(load_flow(subject).path, tmp_path / "subject"),
    )


def _manifest_without(
    directory: Path, dials: tuple[str, ...] = (), prompt: tuple[str, ...] = ()
) -> dict:
    """Return a manifest without its name and the given dials and prompt keys."""
    document = json.loads((directory / MANIFEST_NAME).read_text())
    document.pop("flow")
    for dial in dials:
        document["dials"].pop(dial)
    for key in prompt:
        document["prompt"].pop(key)
    return document


# --- a control equals its subject ---------------------------------------------


def _control_differences(control_dir: Path, subject_dir: Path) -> list[str]:
    """Return the files separating a control from its subject beyond the face dials.

    e.g. `["graph.json"]`, or `["flow.json"]` when the manifests differ elsewhere.
    """
    differing = [
        name
        for name in SIBLINGS
        if (control_dir / name).read_bytes() != (subject_dir / name).read_bytes()
    ]
    if _manifest_without(control_dir, FACE_DIALS) != _manifest_without(
        subject_dir, FACE_DIALS
    ):
        differing.append(MANIFEST_NAME)
    return differing


@pytest.mark.spec("image-generation:control:files-equal-the-subject")
@pytest.mark.parametrize("control", sorted(CONTROLS))
def test_a_control_holds_the_subjects_graph_and_schema(control: str) -> None:
    differing = _control_differences(
        load_flow(control).path, load_flow(CONTROLS[control]).path
    )

    assert GRAPH_NAME not in differing
    assert SCHEMA_NAME not in differing


@pytest.mark.spec("image-generation:control:manifest-differs-only-in-the-face-dials")
@pytest.mark.parametrize("control", sorted(CONTROLS))
def test_a_control_manifest_differs_only_in_its_name_and_zeroed_face_dials(
    control: str,
) -> None:
    differing = _control_differences(
        load_flow(control).path, load_flow(CONTROLS[control]).path
    )

    assert MANIFEST_NAME not in differing
    assert [load_flow(control).dials[dial] for dial in FACE_DIALS] == [0, 0]


@pytest.mark.spec("image-generation:control:files-equal-the-subject")
def test_a_control_whose_graph_drifts_is_named(tmp_path: Path) -> None:
    control, subject = _pair(tmp_path, "control-anime-wai", "summon-anime-wai")
    assert _control_differences(control, subject) == []
    (control / GRAPH_NAME).write_text("{}\n")

    assert _control_differences(control, subject) == [GRAPH_NAME]


@pytest.mark.spec("image-generation:control:manifest-differs-only-in-the-face-dials")
def test_a_control_whose_manifest_differs_elsewhere_is_named(tmp_path: Path) -> None:
    control, subject = _pair(tmp_path, "control-anime-wai", "summon-anime-wai")
    document = json.loads((control / MANIFEST_NAME).read_text())
    document["dials"]["cfg"] = 99
    (control / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")

    assert _control_differences(control, subject) == [MANIFEST_NAME]


# --- a styled flow equals its subject but for its style ------------------------


def _styled_differences(styled_dir: Path, subject_dir: Path) -> list[str]:
    """Return the files separating a styled flow from its subject beyond its style.

    The style is the identity node's `end_at`, `ip_weight`, the trailer and the
    negative. e.g. `["graph.json"]` when the graph differs anywhere else.
    """
    differing = [
        name
        for name in SIBLINGS
        if name != GRAPH_NAME
        and (styled_dir / name).read_bytes() != (subject_dir / name).read_bytes()
    ]
    style = {"dials": ("ip_weight",), "prompt": ("trailer", "negative")}
    manifest, subject_manifest = (
        _manifest_without(d, **style) for d in (styled_dir, subject_dir)
    )
    identity = subject_manifest["nodes"]["identity"]
    ours, theirs = (
        json.loads((d / GRAPH_NAME).read_text()) for d in (styled_dir, subject_dir)
    )
    ours[identity]["inputs"]["end_at"] = theirs[identity]["inputs"]["end_at"]
    if ours != theirs:
        differing.append(GRAPH_NAME)
    if manifest != subject_manifest:
        differing.append(MANIFEST_NAME)
    return differing


def _holds_the_subjects_schema(name: str, tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, name, STYLED[name].subject)
    assert _styled_differences(ours, subject) == []

    (ours / SCHEMA_NAME).write_text("{}\n")
    assert _styled_differences(ours, subject) == [SCHEMA_NAME]


def _graph_differs_only_in_the_face_chains_end(name: str, tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, name, STYLED[name].subject)
    tracked = load_flow(name)
    graph = tracked.graph()
    assert _styled_differences(ours, subject) == []
    assert graph[tracked.nodes["identity"]]["inputs"]["end_at"] < 1

    graph[tracked.nodes["hires_sampler"]]["inputs"]["denoise"] = 0.5
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _styled_differences(ours, subject) == [GRAPH_NAME]


def _manifest_differs_only_in_its_name_and_its_style(name: str, tmp_path: Path) -> None:
    style = STYLED[name]
    ours, subject = load_flow(name), load_flow(style.subject)
    separator = subject.prompt["separator"]
    assert _styled_differences(ours.path, subject.path) == []
    for key, added in (("trailer", style.trailer), ("negative", style.negative)):
        terms = (subject.prompt[key], added) if added else (subject.prompt[key],)
        assert ours.prompt[key] == separator.join(terms)
    assert ours.dials["ip_weight"] < subject.dials["ip_weight"]

    scratch, scratch_subject = _pair(tmp_path, name, style.subject)
    document = json.loads((scratch / MANIFEST_NAME).read_text())
    document["dials"]["identity_cn_strength"] = 0.5
    (scratch / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")
    assert _styled_differences(scratch, scratch_subject) == [MANIFEST_NAME]


@pytest.mark.spec("image-generation:flat:files-equal-the-subject")
def test_a_flat_flow_holds_the_subjects_schema(tmp_path: Path) -> None:
    _holds_the_subjects_schema(FLAT, tmp_path)


@pytest.mark.spec("image-generation:flat:the-graph-differs-in-the-face-chains-end")
def test_a_flat_graph_differs_only_in_the_face_chains_end(tmp_path: Path) -> None:
    _graph_differs_only_in_the_face_chains_end(FLAT, tmp_path)


@pytest.mark.spec("image-generation:flat:the-manifest-differs-in-the-style")
def test_a_flat_manifest_differs_only_in_its_name_and_its_style(
    tmp_path: Path,
) -> None:
    _manifest_differs_only_in_its_name_and_its_style(FLAT, tmp_path)


# --- a semireal and a vivid flow ----------------------------------------------

LOOKS = sorted(set(STYLED) - {FLAT})


@pytest.mark.spec("image-generation:styled:files-equal-the-subject")
@pytest.mark.parametrize("look", LOOKS)
def test_a_look_holds_the_subjects_schema(look: str, tmp_path: Path) -> None:
    _holds_the_subjects_schema(look, tmp_path)


@pytest.mark.spec("image-generation:styled:the-graph-differs-in-the-face-chains-end")
@pytest.mark.parametrize("look", LOOKS)
def test_a_look_graph_differs_only_in_the_face_chains_end(
    look: str, tmp_path: Path
) -> None:
    _graph_differs_only_in_the_face_chains_end(look, tmp_path)


@pytest.mark.spec("image-generation:styled:the-manifest-differs-in-the-style")
@pytest.mark.parametrize("look", LOOKS)
def test_a_look_manifest_differs_only_in_its_name_and_its_style(
    look: str, tmp_path: Path
) -> None:
    _manifest_differs_only_in_its_name_and_its_style(look, tmp_path)


# --- the gothic flow is the semireal flow behind a LoRA ------------------------

GOTHIC = "summon-gothic-ill"
SEMIREAL = "summon-semireal-anime-wai"


def _loader_graph_differs(look_dir: Path, subject_dir: Path) -> bool:
    """Return whether the graph differs from the subject's beyond its loader.

    The loader's reads go back to the checkpoint it reads, and no node but the
    loader may still read the checkpoint's model or clip.
    """
    ours = json.loads((look_dir / GRAPH_NAME).read_text())
    theirs = json.loads((subject_dir / GRAPH_NAME).read_text())
    loader = _manifest_without(look_dir)["nodes"]["lora"]
    loading = ours.pop(loader)["inputs"]
    checkpoint = loading["model"][0]
    reads = {(loader, 0): loading["model"], (loader, 1): loading["clip"]}
    direct = [[checkpoint, 0], [checkpoint, 1]]
    stray = False
    for node in ours.values():
        for key, value in node["inputs"].items():
            stray = stray or value in direct
            if isinstance(value, list):
                node["inputs"][key] = reads.get((value[0], value[1]), value)
    return stray or ours != theirs


def _gothic_manifest(directory: Path) -> dict:
    """Return a manifest without the keys the gothic flow sets aside."""
    document = _manifest_without(directory, ("ip_weight",), ("trailer", "negative"))
    for key in ("nodes", "models", "model_choices", "draft"):
        document.pop(key)
    return document


def _gothic_differences(gothic_dir: Path, subject_dir: Path) -> list[str]:
    """Return the files separating the gothic flow from the semireal flow.

    e.g. `["schema.json"]` when the schema differs by a byte.
    """
    differing = []
    if (gothic_dir / SCHEMA_NAME).read_bytes() != (
        subject_dir / SCHEMA_NAME
    ).read_bytes():
        differing.append(SCHEMA_NAME)
    if _loader_graph_differs(gothic_dir, subject_dir):
        differing.append(GRAPH_NAME)
    if _gothic_manifest(gothic_dir) != _gothic_manifest(subject_dir):
        differing.append(MANIFEST_NAME)
    return differing


@pytest.mark.spec("image-generation:gothic:the-schema-equals-the-semireal-flows")
def test_the_gothic_schema_equals_the_semireal_flows(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, GOTHIC, SEMIREAL)
    assert _gothic_differences(ours, subject) == []

    (ours / SCHEMA_NAME).write_text("{}\n")
    assert _gothic_differences(ours, subject) == [SCHEMA_NAME]


@pytest.mark.spec("image-generation:gothic:the-graph-differs-only-in-the-loader")
def test_the_gothic_graph_differs_only_in_the_loader(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, GOTHIC, SEMIREAL)
    tracked = load_flow(GOTHIC)
    graph = tracked.graph()
    assert _gothic_differences(ours, subject) == []
    assert graph[tracked.nodes["lora"]]["class_type"] == "LoraLoader"
    assert (
        graph[tracked.nodes["identity"]]["inputs"]["model"][0]
        == (tracked.nodes["lora"])
    )
    assert (
        graph[tracked.nodes["clip_skip"]]["inputs"]["clip"][0]
        == (tracked.nodes["lora"])
    )

    graph[tracked.nodes["hires_sampler"]]["inputs"]["denoise"] = 0.5
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _gothic_differences(ours, subject) == [GRAPH_NAME]

    graph = tracked.graph()
    checkpoint = graph[tracked.nodes["lora"]]["inputs"]["model"]
    graph[tracked.nodes["identity"]]["inputs"]["model"] = checkpoint
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _gothic_differences(ours, subject) == [GRAPH_NAME]


@pytest.mark.spec("image-generation:gothic:the-manifest-differs-only-in-its-style")
def test_the_gothic_manifest_differs_only_in_its_style(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, GOTHIC, SEMIREAL)
    assert _gothic_differences(ours, subject) == []
    assert load_flow(GOTHIC).dials["ip_weight"] == 0.9

    document = json.loads((ours / MANIFEST_NAME).read_text())
    document["dials"]["identity_cn_strength"] = 0.5
    (ours / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")
    assert _gothic_differences(ours, subject) == [MANIFEST_NAME]


# --- the pixel flow is the vivid flow without its hires pass, snapped to a grid -

PIXEL = "summon-pixel-ill"
VIVID = "summon-vivid-anime-wai"
HIRES_NODES = ("30", "31", "32", "33", "34", "35")
PIXEL_DIALS = ("ip_weight", "hires_scale", "hires_steps", "hires_denoise")
PIXEL_GRID_DIALS = ("grid_cell", "grid_method")
PIXEL_PROMPT = ("prefix", "trailer", "negative")
PIXEL_KEYS = ("nodes", "models", "model_choices")


def _saved(graph: dict[str, Any]) -> str:
    """Return the id of the graph's save node."""
    return next(
        node for node, entry in graph.items() if entry["class_type"] == "SaveImage"
    )


def _pixel_graph_differs(pixel_dir: Path, vivid_dir: Path) -> bool:
    """Return whether the graph differs from the vivid flow's beyond its grid.

    Set aside: the hires nodes, the two grid nodes, the loader and the inputs
    reading it, the checkpoint's file name and the save node's source.
    """
    ours = json.loads((pixel_dir / GRAPH_NAME).read_text())
    theirs = json.loads((vivid_dir / GRAPH_NAME).read_text())
    nodes = _manifest_without(pixel_dir)["nodes"]
    for node in (nodes["grid_down"], nodes["grid_up"], nodes["lora"]):
        ours.pop(node)
    for node, entry in ours.items():
        for name, value in entry["inputs"].items():
            if isinstance(value, list) and value[:1] == [nodes["lora"]]:
                entry["inputs"][name] = theirs.get(node, {}).get("inputs", {}).get(name)
    for node in HIRES_NODES:
        theirs.pop(node)
    checkpoint = nodes["checkpoint"]
    ours[checkpoint]["inputs"]["ckpt_name"] = theirs[checkpoint]["inputs"]["ckpt_name"]
    ours[_saved(ours)]["inputs"]["images"] = theirs[_saved(theirs)]["inputs"]["images"]
    return ours != theirs


def _pixel_manifest(directory: Path) -> dict:
    """Return a manifest without the keys the pixel flow sets aside."""
    document = _manifest_without(directory)
    for key in PIXEL_DIALS + PIXEL_GRID_DIALS:
        document["dials"].pop(key, None)
    for key in PIXEL_PROMPT:
        document["prompt"].pop(key)
    for key in PIXEL_KEYS:
        document.pop(key)
    return document


def _pixel_differences(pixel_dir: Path, vivid_dir: Path) -> list[str]:
    """Return the files separating the pixel flow from the vivid flow.

    e.g. `["schema.json"]` when the schema differs by a byte.
    """
    differing = []
    if (pixel_dir / SCHEMA_NAME).read_bytes() != (vivid_dir / SCHEMA_NAME).read_bytes():
        differing.append(SCHEMA_NAME)
    if _pixel_graph_differs(pixel_dir, vivid_dir):
        differing.append(GRAPH_NAME)
    if _pixel_manifest(pixel_dir) != _pixel_manifest(vivid_dir):
        differing.append(MANIFEST_NAME)
    return differing


@pytest.mark.spec("image-generation:pixel:the-schema-equals-the-vivid-flows")
def test_the_pixel_schema_equals_the_vivid_flows(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, PIXEL, VIVID)
    assert _pixel_differences(ours, subject) == []

    (ours / SCHEMA_NAME).write_text("{}\n")
    assert _pixel_differences(ours, subject) == [SCHEMA_NAME]


@pytest.mark.spec("image-generation:pixel:the-graph-differs-only-in-the-grid")
def test_the_pixel_graph_differs_only_in_the_grid(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, PIXEL, VIVID)
    tracked = load_flow(PIXEL)
    graph = tracked.graph()
    saved = graph[_saved(graph)]["inputs"]["images"][0]
    snapped = graph[saved]["inputs"]["image"][0]
    decoded = graph[snapped]["inputs"]["image"][0]
    assert _pixel_differences(ours, subject) == []
    assert (saved, snapped) == (tracked.nodes["grid_up"], tracked.nodes["grid_down"])
    assert graph[decoded]["class_type"] == "VAEDecode"
    assert graph[decoded]["inputs"]["samples"][0] == tracked.nodes["sampler"]

    graph[tracked.nodes["sampler"]]["inputs"]["steps"] = 99
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _pixel_differences(ours, subject) == [GRAPH_NAME]


@pytest.mark.spec("image-generation:pixel:the-manifest-differs-only-in-its-look")
def test_the_pixel_manifest_differs_only_in_its_look(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, PIXEL, VIVID)
    tracked = load_flow(PIXEL)
    assert _pixel_differences(ours, subject) == []
    assert tracked.dials["ip_weight"] == 0.9
    assert tracked.dials["grid_cell"] == 8
    assert tracked.dials["grid_method"] == "area"

    document = json.loads((ours / MANIFEST_NAME).read_text())
    document["dials"]["identity_cn_strength"] = 0.5
    (ours / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")
    assert _pixel_differences(ours, subject) == [MANIFEST_NAME]


@pytest.mark.spec("image-generation:pixel:it-offers-two-models-and-holds-their-files")
def test_the_pixel_flow_offers_two_models_and_holds_their_files() -> None:
    tracked = load_flow(PIXEL)
    held = {model.dest for model in tracked.models}
    nova, core = tracked.choice("nova"), tracked.choice("core")
    loaded = tracked.graph()[tracked.node("checkpoint")]["inputs"]["ckpt_name"]

    assert tracked.choice_ids == ("nova", "core")
    assert nova.checkpoint == loaded == "novaPixelsXL_v30.safetensors"
    assert core.checkpoint == "waiIllustriousSDXL_v170.safetensors"
    assert core.lora is not None
    assert _graph_disagrees(tracked) == []
    assert _undeclared_choice_files(tracked) == []
    assert {
        f"checkpoints/{nova.checkpoint}",
        f"checkpoints/{core.checkpoint}",
        f"loras/{core.lora.name}",
    } <= held
    assert "upscale_models/RealESRGAN_x4plus_anime_6B.pth" not in held
    assert not {"hires_resize", "hires_sampler"} & set(tracked.nodes)


# --- the cartoon flow is the vivid flow behind a LoRA --------------------------

CARTOON = "summon-cartoon-ill"
CARTOON_PROMPT = ("trailer", "negative")
CARTOON_KEYS = ("nodes", "models", "model_choices")


def _cartoon_manifest(directory: Path) -> dict:
    """Return a manifest without the keys the cartoon flow sets aside."""
    document = _manifest_without(directory, ("ip_weight",), CARTOON_PROMPT)
    for key in CARTOON_KEYS:
        document.pop(key)
    return document


def _cartoon_differences(cartoon_dir: Path, subject_dir: Path) -> list[str]:
    """Return the files separating the cartoon flow from the vivid flow.

    e.g. `["schema.json"]` when the schema differs by a byte.
    """
    differing = []
    if (cartoon_dir / SCHEMA_NAME).read_bytes() != (
        subject_dir / SCHEMA_NAME
    ).read_bytes():
        differing.append(SCHEMA_NAME)
    if _loader_graph_differs(cartoon_dir, subject_dir):
        differing.append(GRAPH_NAME)
    if _cartoon_manifest(cartoon_dir) != _cartoon_manifest(subject_dir):
        differing.append(MANIFEST_NAME)
    return differing


@pytest.mark.spec("image-generation:cartoon:the-schema-equals-the-vivid-flows")
def test_the_cartoon_schema_equals_the_vivid_flows(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, CARTOON, VIVID)
    assert _cartoon_differences(ours, subject) == []

    (ours / SCHEMA_NAME).write_text("{}\n")
    assert _cartoon_differences(ours, subject) == [SCHEMA_NAME]


@pytest.mark.spec("image-generation:cartoon:the-graph-differs-only-in-the-loader")
def test_the_cartoon_graph_differs_only_in_the_loader(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, CARTOON, VIVID)
    tracked = load_flow(CARTOON)
    graph = tracked.graph()
    loader = tracked.nodes["lora"]
    assert _cartoon_differences(ours, subject) == []
    assert graph[loader]["class_type"] == "LoraLoader"
    assert graph[tracked.nodes["identity"]]["inputs"]["model"][0] == loader
    assert graph[tracked.nodes["clip_skip"]]["inputs"]["clip"][0] == loader

    graph[tracked.nodes["hires_sampler"]]["inputs"]["denoise"] = 0.5
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _cartoon_differences(ours, subject) == [GRAPH_NAME]

    graph = tracked.graph()
    checkpoint = graph[loader]["inputs"]["model"]
    graph[tracked.nodes["identity"]]["inputs"]["model"] = checkpoint
    (ours / GRAPH_NAME).write_text(json.dumps(graph, indent=2) + "\n")
    assert _cartoon_differences(ours, subject) == [GRAPH_NAME]


@pytest.mark.spec("image-generation:cartoon:the-manifest-differs-only-in-its-style")
def test_the_cartoon_manifest_differs_only_in_its_style(tmp_path: Path) -> None:
    ours, subject = _pair(tmp_path, CARTOON, VIVID)
    assert _cartoon_differences(ours, subject) == []
    assert load_flow(CARTOON).dials["ip_weight"] == 0.9

    document = json.loads((ours / MANIFEST_NAME).read_text())
    document["dials"]["identity_cn_strength"] = 0.5
    (ours / MANIFEST_NAME).write_text(json.dumps(document, indent=2) + "\n")
    assert _cartoon_differences(ours, subject) == [MANIFEST_NAME]


@pytest.mark.spec("image-generation:cartoon:its-one-model-names-a-civitai-file")
def test_the_cartoon_flows_one_model_names_a_civitai_file() -> None:
    tracked = load_flow(CARTOON)
    choice = tracked.choice(None)
    civitai = load_civitai_models()

    assert tracked.choice_ids == ("sakimichan",)
    assert choice.lora is not None
    assert choice.lora.name == "Sakimi_Cartoon_Ill.safetensors"
    assert choice.lora.strength == 0.6
    assert civitai_dest(choice.lora.name, civitai) == f"loras/{choice.lora.name}"
    assert _graph_disagrees(tracked) == []
    assert _undeclared_choice_files(tracked) == []


# --- an edit -------------------------------------------------------------------

EDIT = "tattoo-wai"


def _edit_scratch(tmp_path: Path, change: Callable[[dict[str, Any]], None]) -> Path:
    """Copy `tattoo-wai` into a scratch edits root, its manifest changed by `change`.

    Every file, not one: the digest covers the whole directory.
    """
    root = tmp_path / "edits"
    shutil.copytree(registry.edit_path(EDIT), root / EDIT)
    manifest = root / EDIT / registry.MANIFEST_NAME
    document: dict[str, Any] = json.loads(manifest.read_text())
    change(document)
    manifest.write_text(json.dumps(document))
    return root


def _unrecorded(pinned: dict[str, str], changelog: str) -> list[str]:
    """Return the names whose pinned digest no changelog entry carries."""
    return sorted(name for name, digest in pinned.items() if digest not in changelog)


@pytest.mark.spec("edit:directory:a-tracked-edit-loads")
def test_edit_load_reads_the_values_the_manifest_states() -> None:
    edit = registry.load_edit(EDIT)
    document = json.loads((edit.path / registry.MANIFEST_NAME).read_text())

    assert edit.id == document["edit"] == EDIT
    assert dict(edit.prompt) == document["prompt"]
    assert dict(edit.dials) == document["dials"]
    assert dict(edit.nodes) == document["nodes"]
    assert edit.checkpoint == document["checkpoint"]
    assert edit.controlnet == document["controlnet"]
    assert edit.union_type == document["union_type"]
    assert edit.digest == registry.edit_digest(EDIT)


@pytest.mark.spec("edit:directory:a-wrong-key-is-refused")
def test_edit_load_refuses_a_key_it_does_not_read_naming_the_keys_it_reads(
    tmp_path: Path,
) -> None:
    root = _edit_scratch(tmp_path, lambda document: document.update(taggr=True))

    with pytest.raises(Refusal, match="taggr") as refused:
        registry.load_edit(EDIT, root)

    assert ", ".join(registry.KNOWN) in str(refused.value)


@pytest.mark.spec("edit:directory:a-wrong-key-is-refused")
@pytest.mark.parametrize("key", registry.REQUIRED)
def test_edit_load_refuses_a_key_it_requires_and_lacks_naming_it(
    key: str, tmp_path: Path
) -> None:
    root = _edit_scratch(tmp_path, lambda document: document.pop(key))

    with pytest.raises(Refusal, match=key):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: a manifest of another version is refused")
def test_edit_load_refuses_a_manifest_version_it_does_not_read(
    tmp_path: Path,
) -> None:
    root = _edit_scratch(
        tmp_path,
        lambda document: document.update(
            manifest_version=registry.MANIFEST_VERSION + 1
        ),
    )

    with pytest.raises(Refusal, match="manifest version"):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: an edit is named by its directory")
def test_edit_load_refuses_a_manifest_that_names_another_edit(tmp_path: Path) -> None:
    root = _edit_scratch(tmp_path, lambda document: document.update(edit="other"))

    with pytest.raises(Refusal, match="calls itself 'other'"):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: every value the sampling reads is declared")
@pytest.mark.parametrize(
    ("block", "name"),
    [
        *(("prompt", name) for name in registry.REQUIRED_PROMPT),
        *(("dials", name) for name in registry.REQUIRED_DIALS),
        *(("nodes", name) for name in registry.REQUIRED_NODES),
    ],
)
def test_edit_load_refuses_a_block_that_lacks_a_value_naming_it(
    block: str, name: str, tmp_path: Path
) -> None:
    root = _edit_scratch(tmp_path, lambda document: document[block].pop(name))

    with pytest.raises(Refusal, match=f"`{block}` declares no {name}"):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: a role names a node the graph carries")
def test_edit_load_refuses_a_role_whose_node_the_graph_lacks(tmp_path: Path) -> None:
    root = _edit_scratch(
        tmp_path, lambda document: document["nodes"].update(sampler="999")
    )

    with pytest.raises(Refusal, match="sampler -> 999"):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: an edit is a manifest and its graph")
def test_edit_load_refuses_a_directory_without_its_graph(tmp_path: Path) -> None:
    root = _edit_scratch(tmp_path, lambda document: None)
    (root / EDIT / registry.GRAPH_NAME).unlink()

    with pytest.raises(Refusal, match=registry.GRAPH_NAME):
        registry.load_edit(EDIT, root)


@pytest.mark.spec_exempt("structural: an untracked edit names the tracked ones")
def test_edit_load_refuses_an_untracked_edit_naming_the_tracked_ones() -> None:
    with pytest.raises(Refusal, match=EDIT):
        registry.load_edit("no-such-edit")


@pytest.mark.spec_exempt("structural: the tracked listing reads manifests")
def test_edit_tracked_lists_a_directory_holding_a_manifest(tmp_path: Path) -> None:
    root = _edit_scratch(tmp_path, lambda document: None)
    (root / "stray").mkdir()

    assert registry.tracked_edits(root) == [EDIT]
    assert registry.tracked_edits(tmp_path / "absent") == []


@pytest.mark.spec("edit:directory:the-graph-names-the-declared-models")
@pytest.mark.parametrize("name", registry.tracked_edits())
def test_edit_tracked_graph_names_the_models_the_manifest_declares(name: str) -> None:
    edit = registry.load_edit(name)
    graph = edit.graph()

    assert graph[edit.node("checkpoint")]["inputs"]["ckpt_name"] == edit.checkpoint
    assert graph[edit.node("controlnet")]["inputs"]["control_net_name"] == (
        edit.controlnet
    )
    assert graph[edit.node("union")]["inputs"]["type"] == edit.union_type


@pytest.mark.spec_exempt("structural: a tracked edit's directory is flat")
@pytest.mark.parametrize("name", registry.tracked_edits())
def test_edit_tracked_holds_its_two_files_flat(name: str) -> None:
    entries = sorted(path.name for path in registry.edit_path(name).iterdir())

    assert entries == sorted([registry.MANIFEST_NAME, registry.GRAPH_NAME])


@pytest.mark.spec("edit:directory:a-changed-file-fails-the-pin")
@pytest.mark.parametrize("name", sorted(EDIT_PINNED))
def test_edit_pinned_every_tracked_edit_matches_its_committed_digest(
    name: str,
) -> None:
    assert registry.edit_digest(name) == EDIT_PINNED[name], (
        f"edit {name} has changed. A changed dial, prompt or graph does not edit "
        "an edit -- it means a new edit identifier, or a re-pin recorded in "
        "CHANGELOG.md."
    )


@pytest.mark.spec("edit:directory:a-changed-file-fails-the-pin")
@pytest.mark.parametrize("file", [registry.MANIFEST_NAME, registry.GRAPH_NAME])
def test_edit_pinned_a_changed_byte_moves_the_digest(file: str, tmp_path: Path) -> None:
    root = _edit_scratch(tmp_path, lambda document: None)
    before = registry.edit_digest(EDIT, root)
    with (root / EDIT / file).open("a") as changed:
        changed.write(" ")

    assert registry.edit_digest(EDIT, root) != before


@pytest.mark.spec("edit:directory:a-changed-file-fails-the-pin")
def test_edit_pinned_every_tracked_edit_is_pinned_at_all() -> None:
    assert sorted(EDIT_PINNED) == registry.tracked_edits()


@pytest.mark.spec("edit:directory:the-digest-is-recorded")
def test_edit_changelog_carries_each_digest() -> None:
    changelog = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text()

    assert _unrecorded(EDIT_PINNED, changelog) == [], (
        "an edit is pinned at a digest no CHANGELOG.md entry carries. A re-pin "
        "owes a statement of what moved, and a new edit a statement of what it is."
    )


@pytest.mark.spec("edit:directory:the-digest-is-recorded")
def test_edit_changelog_twin_names_a_digest_no_entry_carries() -> None:
    assert _unrecorded({EDIT: "abc"}, "a changelog without it") == [EDIT]
    assert _unrecorded({EDIT: "abc"}, "a changelog carrying abc") == []


# --- a video recipe -------------------------------------------------------------


@pytest.mark.spec("video:recipe:a-changed-file-fails-the-pin")
@pytest.mark.parametrize("name", sorted(VIDEO_PINNED))
def test_video_pinned_every_tracked_recipe_matches_its_committed_digest(
    name: str,
) -> None:
    assert videos.recipe_digest(name) == VIDEO_PINNED[name], (
        f"video recipe {name} has changed. A changed manifest or graph means a new "
        "recipe identifier, or a re-pin recorded in CHANGELOG.md."
    )


@pytest.mark.spec("video:recipe:a-changed-file-fails-the-pin")
@pytest.mark.parametrize("file", [videos.MANIFEST_NAME, videos.GRAPH_NAME])
def test_video_pinned_a_changed_byte_moves_the_digest(
    file: str, tmp_path: Path
) -> None:
    name = "loop-wan"
    shutil.copytree(videos.VIDEOS_DIR / name, tmp_path / name)
    with (tmp_path / name / file).open("a") as changed:
        changed.write(" ")

    assert videos.recipe_digest(name, tmp_path) != VIDEO_PINNED[name]


@pytest.mark.spec("video:recipe:a-retuned-motion-keeps-the-digest")
def test_video_pinned_a_retuned_motion_keeps_the_digest(tmp_path: Path) -> None:
    name = "loop-wan"
    shutil.copytree(videos.VIDEOS_DIR / name, tmp_path / name)
    with (tmp_path / name / videos.MOTIONS_NAME).open("a") as retuned:
        retuned.write(" ")

    assert videos.recipe_digest(name, tmp_path) == VIDEO_PINNED[name]


@pytest.mark.spec("video:recipe:a-changed-file-fails-the-pin")
def test_video_pinned_every_tracked_recipe_is_pinned_at_all() -> None:
    assert sorted(VIDEO_PINNED) == videos.tracked_recipes()


@pytest.mark.spec("video:recipe:the-digest-is-recorded")
def test_video_changelog_carries_each_digest() -> None:
    changelog = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text()

    assert _unrecorded(VIDEO_PINNED, changelog) == [], (
        "a video recipe is pinned at a digest no CHANGELOG.md entry carries. A "
        "re-pin owes a statement of what moved, and a new recipe what it is."
    )
