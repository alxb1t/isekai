"""A video: its recipe and the models the recipe's graph names."""

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from isekai.boundary.provision import (
    Manifest,
    entries_with_missing_keys,
    graph_model_files,
    load_manifest,
    manifest_dest,
    sources_on_a_mutable_ref,
    undeclared_files,
)
from isekai.foundation import video as registry
from isekai.foundation.refusal import Refusal
from tools import derive_video_models
from tools import manifest as shared

RECIPE = "loop-wan"


def _recipe_scratch(
    tmp_path: Path, change: Callable[[dict[str, Any]], None] = lambda document: None
) -> Path:
    """Copy `loop-wan` into a scratch videos root, its manifest changed by `change`."""
    root = tmp_path / "videos"
    shutil.copytree(registry.VIDEOS_DIR / RECIPE, root / RECIPE)
    manifest = root / RECIPE / registry.MANIFEST_NAME
    document: dict[str, Any] = json.loads(manifest.read_text())
    change(document)
    manifest.write_text(json.dumps(document))
    return root


# --- the recipe ----------------------------------------------------------------


@pytest.mark.spec("video:recipe:a-tracked-recipe-loads")
def test_video_recipe_reads_the_values_the_manifest_states() -> None:
    recipe = registry.load_recipe(RECIPE)
    document = json.loads((recipe.path / registry.MANIFEST_NAME).read_text())
    graph = recipe.graph()

    assert recipe.id == document["video"] == RECIPE
    assert dict(recipe.size) == document["size"]
    assert dict(recipe.nodes) == document["nodes"]
    assert all(recipe.node(role) in graph for role in registry.REQUIRED_NODES)
    assert recipe.digest == registry.recipe_digest(RECIPE)


@pytest.mark.spec("video:recipe:a-tracked-recipe-loads")
def test_video_recipe_listing_holds_each_directory_with_a_manifest(
    tmp_path: Path,
) -> None:
    root = _recipe_scratch(tmp_path)
    (root / "stray").mkdir()

    assert registry.tracked_recipes(root) == [RECIPE]
    assert registry.tracked_recipes(tmp_path / "absent") == []


@pytest.mark.spec("video:recipe:a-wrong-key-is-refused")
def test_video_recipe_refuses_a_key_it_does_not_read(tmp_path: Path) -> None:
    root = _recipe_scratch(tmp_path, lambda document: document.update(lenght=81))

    with pytest.raises(Refusal, match="lenght") as refused:
        registry.load_recipe(RECIPE, root)

    assert ", ".join(registry.KNOWN) in str(refused.value)


@pytest.mark.spec("video:recipe:a-wrong-key-is-refused")
@pytest.mark.parametrize("key", registry.REQUIRED)
def test_video_recipe_refuses_a_key_it_lacks_naming_it(
    key: str, tmp_path: Path
) -> None:
    root = _recipe_scratch(tmp_path, lambda document: document.pop(key))

    with pytest.raises(Refusal, match=key):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec("video:recipe:a-wrong-key-is-refused")
@pytest.mark.parametrize(
    ("block", "name"),
    [
        *(("size", name) for name in registry.REQUIRED_SIZE),
        *(("nodes", name) for name in registry.REQUIRED_NODES),
    ],
)
def test_video_recipe_refuses_a_block_that_lacks_a_value_naming_it(
    block: str, name: str, tmp_path: Path
) -> None:
    root = _recipe_scratch(tmp_path, lambda document: document[block].pop(name))

    with pytest.raises(Refusal, match=f"`{block}` declares no {name}"):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec_exempt("structural: a manifest of another version is refused")
def test_video_recipe_refuses_a_manifest_version_it_does_not_read(
    tmp_path: Path,
) -> None:
    root = _recipe_scratch(
        tmp_path,
        lambda document: document.update(
            manifest_version=registry.MANIFEST_VERSION + 1
        ),
    )

    with pytest.raises(Refusal, match="manifest version"):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec_exempt("structural: a recipe is named by its directory")
def test_video_recipe_refuses_a_manifest_that_names_another_recipe(
    tmp_path: Path,
) -> None:
    root = _recipe_scratch(tmp_path, lambda document: document.update(video="other"))

    with pytest.raises(Refusal, match="calls itself 'other'"):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec("video:recipe:a-wrong-key-is-refused")
def test_video_recipe_refuses_a_role_whose_node_the_graph_lacks(
    tmp_path: Path,
) -> None:
    root = _recipe_scratch(
        tmp_path, lambda document: document["nodes"].update(save="nowhere")
    )

    with pytest.raises(Refusal, match="save -> nowhere"):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec_exempt("structural: a recipe is a manifest and its graph")
def test_video_recipe_refuses_a_directory_without_its_graph(tmp_path: Path) -> None:
    root = _recipe_scratch(tmp_path)
    (root / RECIPE / registry.GRAPH_NAME).unlink()

    with pytest.raises(Refusal, match=registry.GRAPH_NAME):
        registry.load_recipe(RECIPE, root)


@pytest.mark.spec_exempt("structural: an untracked recipe names the tracked ones")
def test_video_recipe_refuses_an_untracked_name_naming_the_tracked_ones() -> None:
    with pytest.raises(Refusal, match=RECIPE):
        registry.load_recipe("no-such-recipe")


@pytest.mark.spec_exempt("structural: a role the recipe lacks is refused by name")
def test_video_recipe_refuses_a_role_it_declares_no_node_for() -> None:
    with pytest.raises(Refusal, match="'upscale'"):
        registry.load_recipe(RECIPE).node("upscale")


# --- the models ----------------------------------------------------------------


def _graph_files() -> list[str]:
    """Return every model file the recipe's graph names."""
    return graph_model_files(registry.load_recipe(RECIPE).graph())


def _unnamed(manifest: Manifest, named: list[str]) -> list[str]:
    """Return each destination of the manifest that no name of `named` reaches."""
    reached = {manifest_dest(name, manifest) for name in named}
    return [e["dest"] for e in manifest["entries"] if e["dest"] not in reached]


@pytest.mark.spec("video:models:the-graph-and-the-manifest-name-the-same-files")
def test_video_manifest_declares_the_files_the_graph_names_and_no_other() -> None:
    manifest = load_manifest(derive_video_models.MANIFEST_PATH)
    named = _graph_files()

    assert named, "the graph names no model file at all"
    assert undeclared_files(named, manifest) == []
    assert _unnamed(manifest, named) == []
    assert entries_with_missing_keys(manifest) == []
    assert sources_on_a_mutable_ref(manifest) == []
    assert undeclared_files(named, load_manifest()) == named


@pytest.mark.spec("video:models:the-graph-and-the-manifest-name-the-same-files")
def test_video_manifest_a_file_on_one_side_alone_is_named() -> None:
    manifest = load_manifest(derive_video_models.MANIFEST_PATH)
    named = _graph_files()
    dropped = manifest["entries"].pop()

    assert undeclared_files(named, manifest) == [Path(dropped["dest"]).name]

    manifest["entries"].append({**dropped, "dest": "loras/unused.safetensors"})

    assert _unnamed(manifest, named) == ["loras/unused.safetensors"]


@pytest.mark.spec("video:models:a-rerun-is-byte-identical")
def test_video_manifest_a_rerun_writes_the_committed_bytes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    committed = derive_video_models.MANIFEST_PATH
    held = {
        e["sources"][0]: (e["sha256"], e["bytes"])
        for e in load_manifest(committed)["entries"]
    }
    written = tmp_path / "video_models.json"
    monkeypatch.setattr(shared, "published_digest", lambda source: held[source.url()])
    monkeypatch.setattr(derive_video_models, "MANIFEST_PATH", written)

    derive_video_models.main()

    assert written.read_bytes() == committed.read_bytes()
