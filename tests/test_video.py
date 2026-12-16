"""A video: its recipe, the models the recipe's graph names, and its files."""

import json
import os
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
from isekai.foundation.artifacts import VIDEO_FILE, VideoRecord, read
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    FRAME_NAME,
    VIDEO_CLIP,
    VIDEO_RAW,
    VIDEO_RECORD,
    VIDEO_SUFFIXES,
    Run,
    VideoRef,
    is_sidecar,
    is_video_file,
    next_video,
    rendered_seeds,
    video_at,
    video_file,
    video_numbers,
    video_stem,
)
from isekai.pipeline.video import publish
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


# --- the files -----------------------------------------------------------------

FLOW = "summon-anime-wai"


def _group(tmp_path: Path) -> Path:
    """Return an empty outputs group of a run that holds its frame."""
    run = tmp_path / "0123_ada"
    group = run / FLOW / "outputs" / "001"
    group.mkdir(parents=True)
    (run / FRAME_NAME).write_text("{}")
    return group


def _held(group: Path, *names: str) -> None:
    for name in names:
        (group / name).write_bytes(b"x")


@pytest.mark.spec_exempt(
    "structural: a video's file names, in the order a delete takes"
)
def test_video_files_are_named_for_the_seed_and_the_number(tmp_path: Path) -> None:
    assert video_stem(42, 2) == "42.video-2"
    assert [video_file(tmp_path, 42, 1, suffix) for suffix in VIDEO_SUFFIXES] == [
        tmp_path / "42.video-1.mp4",
        tmp_path / "42.video-1.raw.mp4",
        tmp_path / "42.video-1.json",
    ]
    assert VIDEO_SUFFIXES == (VIDEO_CLIP, VIDEO_RAW, VIDEO_RECORD)


@pytest.mark.spec_exempt("structural: the names a video's file takes, and no other")
@pytest.mark.parametrize(
    ("name", "is_video"),
    [
        ("42.video-1.mp4", True),
        ("42.video-1.raw.mp4", True),
        ("42.video-12.json", True),
        ("42.video-1", False),
        ("42.video-1.png", False),
        ("42.video-0.mp4", False),
        ("042.video-1.mp4", False),
        ("x.video-1.json", False),
        ("42.edit-1.json", False),
    ],
)
def test_video_files_are_told_by_their_name(name: str, is_video: bool) -> None:
    assert is_video_file(name) is is_video


@pytest.mark.spec("video:files:a-video-is-no-render")
def test_video_files_count_as_no_render(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    for seed in (42, 7):
        _held(group, *(f"{seed}.video-1{suffix}" for suffix in VIDEO_SUFFIXES))

    assert rendered_seeds(group, ".png") == [42]
    assert rendered_seeds(group, ".mp4") == []
    assert not any(is_sidecar(path) for path in group.iterdir())


@pytest.mark.spec_exempt("structural: a clip's path names its run and its video")
@pytest.mark.parametrize("on_disk", [VIDEO_CLIP, VIDEO_RECORD])
def test_video_files_a_clips_path_names_its_video(on_disk: str, tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, f"42.video-2{on_disk}")
    run = group.parent.parent.parent

    assert video_at(group / "42.video-2.mp4") == VideoRef(
        Run(run.name, run), FLOW, 1, 42, 2
    )


@pytest.mark.spec_exempt("structural: any other path is refused as no video's")
@pytest.mark.parametrize(
    ("held", "given"),
    [
        (("42.video-1.json",), "42.video-1.json"),
        (("42.video-1.raw.mp4",), "42.video-1.raw.mp4"),
        (("042.video-1.mp4",), "042.video-1.mp4"),
        (("42.video-1.raw.mp4",), "42.video-1.mp4"),
    ],
)
def test_video_files_a_path_of_no_video_is_refused(
    held: tuple[str, ...], given: str, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, *held)

    with pytest.raises(Refusal, match=r"<seed>\.video-<k>\.mp4"):
        video_at(group / given)


@pytest.mark.spec_exempt("structural: a video is read from a run's group alone")
def test_video_files_a_clip_outside_a_runs_group_is_refused(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.video-1.mp4")
    (group.parent.parent.parent / FRAME_NAME).unlink()

    with pytest.raises(Refusal, match="is not a video's path"):
        video_at(group / "42.video-1.mp4")


# --- the numbers ----------------------------------------------------------------


def _record() -> VideoRecord:
    """Return a queued video's record, as a request writes it."""
    return {
        "schema": VIDEO_FILE.schema,
        "recipe": RECIPE,
        "recipe_digest": "a" * 64,
        "source": "42.png",
        "source_sha256": "b" * 64,
        "size": [416, 608],
        "prompt": "she turns her head",
        "motion": None,
        "edited": False,
        "seed": 5,
        "outcome": "queued",
        "at": "2026-12-16T09:12:00Z",
    }


@pytest.mark.spec("video:files:a-number-is-never-taken-twice")
@pytest.mark.parametrize("suffix", VIDEO_SUFFIXES)
def test_video_number_follows_any_one_file_of_the_seeds_videos(
    suffix: str, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, f"42.video-1{suffix}", f"42.video-3{suffix}")
    _held(group, f"7.video-9{suffix}", "42.edit-5.json", "42.video-5")

    assert video_numbers(group, 42) == [1, 3]
    assert next_video(group, 42) == 4
    assert next_video(tmp_path / "absent", 42) == 1


@pytest.mark.spec("video:files:a-number-is-never-taken-twice")
def test_video_number_a_rivals_record_is_not_overwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    group = _group(tmp_path)
    rival = group / "42.video-1.json"
    link = os.link

    def raced(source: str, destination: Path) -> None:
        # Another request takes the number after this one has chosen it.
        if not rival.exists():
            rival.write_bytes(b"rival")
        link(source, destination)

    monkeypatch.setattr(os, "link", raced)

    number, path = publish(group, 42, _record())

    assert (number, path) == (2, group / "42.video-2.json")
    assert rival.read_bytes() == b"rival"
    assert read(path, VIDEO_FILE) == _record()
    assert sorted(held.name for held in group.iterdir()) == [rival.name, path.name]
