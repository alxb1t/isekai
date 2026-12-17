"""A video: its recipe, the models the recipe's graph names, and its files."""

import dataclasses
import io
import json
import os
import random
import shlex
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, cast

import numpy as np
import pytest
from PIL import Image as Picture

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
from isekai.foundation.artifacts import (
    EDIT_FILE,
    SEED_BITS,
    VIDEO_FILE,
    Runtime,
    VideoOutcome,
    VideoRecord,
    create,
    read,
    replace,
)
from isekai.foundation.discard import (
    Deleted,
    delete_edit,
    delete_render,
    delete_video,
    discard_edit,
    discard_render,
    discard_video,
)
from isekai.foundation.library import thumbnail_of
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    FRAME_NAME,
    VIDEO_CLIP,
    VIDEO_RAW,
    VIDEO_RECORD,
    VIDEO_SUFFIXES,
    Run,
    VideoRef,
    digest_of,
    is_sidecar,
    is_video_file,
    next_video,
    numbered_videos,
    rendered_seeds,
    segment_file,
    video_at,
    video_file,
    video_numbers,
    video_segments,
    video_stem,
)
from isekai.interface.cli import build_parser, dispatch
from isekai.interface.wiring import wiring_from
from isekai.pipeline.video import (
    LEAST,
    LOOP_MOST,
    MOST,
    RECIPES,
    SAMPLED,
    SECONDS,
    Offer,
    Queued,
    Video,
    _patched,
    again,
    compose,
    finish,
    offer,
    pass_frames,
    publish,
    request,
    seconds_of,
    segments_of,
    sentence,
    whole_record,
)
from isekai.shared.finish import FADE
from tests.conftest import tree
from tests.images import png_bytes
from tools import derive_video_models
from tools import manifest as shared

RECIPE = "loop-wan"
ONE_WAY = "oneway-wan"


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
@pytest.mark.parametrize("name", registry.tracked_recipes())
def test_video_recipe_reads_the_values_the_manifest_states(name: str) -> None:
    recipe = registry.load_recipe(name)
    document = json.loads((recipe.path / registry.MANIFEST_NAME).read_text())
    graph = recipe.graph()

    assert recipe.id == document["video"] == name
    assert dict(recipe.size) == document["size"]
    assert dict(recipe.nodes) == document["nodes"]
    assert all(recipe.node(role) in graph for role in registry.REQUIRED_NODES)
    assert recipe.digest == registry.recipe_digest(name)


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


@pytest.mark.spec_exempt("structural: a recipe without its graph is refused")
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


@pytest.mark.spec("video:oneway:the-graph-starts-at-the-still-alone")
def test_video_oneway_graph_starts_at_the_still_alone() -> None:
    recipe = registry.load_recipe(ONE_WAY)
    graph = recipe.graph()
    start = graph[recipe.node("loop")]

    assert start["class_type"] == "WanImageToVideo"
    assert start["inputs"]["start_image"] == [recipe.node("half"), 0]
    assert "end_image" not in start["inputs"]
    assert start["inputs"]["length"] == 81
    for sampler in ("sample_high", "sample_low"):
        inputs = graph[recipe.node(sampler)]["inputs"]
        assert inputs["positive"] == [recipe.node("loop"), 0]
        assert inputs["negative"] == [recipe.node("loop"), 1]
    assert graph["sample_high"]["inputs"]["latent_image"] == [recipe.node("loop"), 2]
    assert graph["double"]["inputs"]["images"] == ["decode", 0]
    assert graph["kept"]["inputs"]["image"] == ["double", 0]
    assert graph["kept"]["inputs"]["length"] == 160
    assert graph["video"]["inputs"] == {"images": ["kept", 0], "fps": 32.0}


# --- the length ----------------------------------------------------------------


def _lengths(recipe: registry.Recipe, seconds: int, segment: int) -> dict[str, int]:
    """Return each length role's frames in `recipe`'s graph patched for a segment."""
    body: VideoRecord = {**_record(), "recipe": recipe.id, "seconds": seconds}
    graph = _patched(recipe, body, "still.png", "42.video-1", segment)
    roles = [role for role in ("loop", "kept", "unseamed") if role in recipe.nodes]
    return {role: graph[recipe.node(role)]["inputs"]["length"] for role in roles}


@pytest.mark.spec("video:length:a-pass-of-five-seconds-keeps-the-pinned-values")
@pytest.mark.parametrize("name", registry.tracked_recipes())
def test_a_pass_of_five_seconds_keeps_the_pinned_values(name: str) -> None:
    recipe = registry.load_recipe(name)
    committed = recipe.graph()
    pinned = {"loop": 81, "kept": 160, "unseamed": 80}

    lengths = _lengths(recipe, 5, 1)

    assert lengths == {role: pinned[role] for role in lengths}
    assert lengths == {
        role: committed[recipe.node(role)]["inputs"]["length"] for role in lengths
    }
    # Only a recipe that closes a ring declares the frames before it.
    assert ("unseamed" in recipe.nodes) == (name == RECIPE)


@pytest.mark.spec("video:length:a-shorter-pass-follows-the-roles")
@pytest.mark.parametrize("name", registry.tracked_recipes())
def test_a_pass_sets_its_length_by_role(name: str) -> None:
    recipe = registry.load_recipe(name)
    ring = {"unseamed": 48} if name == RECIPE else {}

    assert _lengths(recipe, 3, 1) == {"loop": 49, "kept": 96, **ring}
    # A clip of 10 s is two passes of 5 s, so each holds the pinned lengths.
    assert _lengths(recipe, 10, 1) == _lengths(recipe, 5, 1)
    assert [segments_of(s) for s in range(LEAST, MOST + 1)] == [1] * 4 + [2] * 5
    passes = [32, 48, 64, 80, 48, 56, 64, 72, 80]
    assert [pass_frames(s) for s in range(LEAST, MOST + 1)] == passes
    # Each segment's pass doubled is the whole clip at 32 frames a second.
    for s in range(LEAST, MOST + 1):
        assert segments_of(s) * 2 * pass_frames(s) == 32 * s


@pytest.mark.spec("video:length:a-later-segment-keeps-one-frame-more")
@pytest.mark.parametrize("name", registry.tracked_recipes())
def test_a_later_segment_keeps_one_frame_more(name: str) -> None:
    recipe = registry.load_recipe(name)
    first = _lengths(recipe, 10, 1)

    later = _lengths(recipe, 10, 2)

    assert later["kept"] == 161
    assert later == {**first, "kept": first["kept"] + 1}


# --- the motions ---------------------------------------------------------------


@pytest.mark.spec("video:motions:the-motions-load-in-order")
def test_video_motions_load_in_the_files_order() -> None:
    motions = registry.load_motions(RECIPE)

    assert motions.prefix == "Anime illustration, Live2D style, very limited motion."
    assert [motion.name for motion in motions.motions] == [
        "breathing",
        "hair in a breeze",
        "a slight head tilt",
        "a blink and a smile",
        "camera only",
    ]


@pytest.mark.spec("video:motions:the-one-way-motions-load-in-order")
def test_video_oneway_motions_load_in_the_files_order() -> None:
    motions = registry.load_motions(ONE_WAY)

    assert motions.prefix == "Anime illustration, smooth natural motion."
    assert [motion.name for motion in motions.motions] == [
        "walks away",
        "turns around",
        "raises both hands",
        "hands on the head",
        "waves",
        "walks toward the camera",
    ]


@pytest.mark.spec("video:motions:a-name-belongs-to-one-recipe")
def test_video_motions_each_name_belongs_to_one_recipe() -> None:
    recipes = [registry.load_recipe(name) for name in registry.tracked_recipes()]
    names = [
        motion.name
        for recipe in recipes
        for motion in registry.load_motions(recipe.id).motions
    ]
    sizes = {tuple(sorted(recipe.size.items())) for recipe in recipes}
    lengths = {recipe.graph()["kept"]["inputs"]["length"] for recipe in recipes}

    assert len(set(names)) == len(names)
    assert len(sizes) == 1
    assert len(lengths) == 1


def _motions_scratch(tmp_path: Path, change: Callable[[dict[str, Any]], None]) -> Path:
    """Copy `loop-wan` into a scratch videos root, its motions changed by `change`."""
    root = _recipe_scratch(tmp_path)
    motions = root / RECIPE / registry.MOTIONS_NAME
    document: dict[str, Any] = json.loads(motions.read_text())
    change(document)
    motions.write_text(json.dumps(document))
    return root


@pytest.mark.spec("video:motions:a-wrong-key-is-refused")
@pytest.mark.parametrize(
    ("change", "named"),
    [
        (lambda document: document.update(prefx="x"), "declares prefx"),
        (lambda document: document.pop("prefix"), "declares no prefix"),
        (lambda document: document.pop("motions"), "declares no motions"),
        (lambda document: document["motions"][1].update(txt="x"), "declares txt"),
        (lambda document: document["motions"][1].pop("name"), "declares no name"),
        (lambda document: document["motions"][1].pop("text"), "declares no text"),
    ],
)
def test_video_motions_refuse_a_wrong_key_naming_it(
    change: Callable[[dict[str, Any]], None], named: str, tmp_path: Path
) -> None:
    root = _motions_scratch(tmp_path, change)

    with pytest.raises(Refusal, match=named):
        registry.load_motions(RECIPE, root)


@pytest.mark.spec_exempt("structural: motions of another version are refused")
def test_video_motions_refuse_a_version_it_does_not_read(tmp_path: Path) -> None:
    root = _motions_scratch(
        tmp_path,
        lambda document: document.update(motions_version=registry.MOTIONS_VERSION + 1),
    )

    with pytest.raises(Refusal, match="motions version"):
        registry.load_motions(RECIPE, root)


@pytest.mark.spec_exempt("structural: a recipe with no motions file is refused")
def test_video_motions_refuse_a_recipe_without_them(tmp_path: Path) -> None:
    root = _recipe_scratch(tmp_path)
    (root / RECIPE / registry.MOTIONS_NAME).unlink()

    with pytest.raises(Refusal, match=registry.MOTIONS_NAME):
        registry.load_motions(RECIPE, root)


# --- the models ----------------------------------------------------------------


def _graph_files() -> list[str]:
    """Return every model file a tracked recipe's graph names, each once."""
    return sorted(
        {
            file
            for name in registry.tracked_recipes()
            for file in graph_model_files(registry.load_recipe(name).graph())
        }
    )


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


@pytest.mark.spec("video:files:a-segments-clip-holds-its-videos-number")
def test_a_segments_clip_holds_its_videos_number(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.png", "42.video-1.raw-2.mp4", "7.video-2.raw-1.mp4")

    assert segment_file(group, 42, 1, 2) == group / "42.video-1.raw-2.mp4"
    assert video_segments(group, 42, 1) == [group / "42.video-1.raw-2.mp4"]
    assert next_video(group, 42) == 2
    assert numbered_videos(group) == [(7, 2), (42, 1)]
    assert is_video_file("42.video-1.raw-2.mp4")
    for name in ("042.video-1.raw-2.mp4", "42.video-1.raw-0.mp4", "42.video-1.raw-"):
        assert not is_video_file(name)
    assert rendered_seeds(group, ".png") == [42]
    assert rendered_seeds(group, ".mp4") == []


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


def _rival_takes_video_1(
    group: Path, body: VideoRecord, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Have another request write `body` as video 1 once this one has chosen it."""
    rival = group / "42.video-1.json"
    link = os.link

    def raced(source: str, destination: Path) -> None:
        if not rival.exists():
            rival.write_text(json.dumps(body))
        link(source, destination)

    monkeypatch.setattr(os, "link", raced)
    return rival


@pytest.mark.spec("video:files:a-number-is-never-taken-twice")
def test_video_number_a_rivals_record_is_not_overwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    other: VideoRecord = {**_record(), "prompt": "she looks away"}
    rival = _rival_takes_video_1(group, other, monkeypatch)

    number, path = publish(group, 42, _record())

    assert (number, path) == (2, group / "42.video-2.json")
    assert rival.read_text() == json.dumps(other)
    assert read(path, VIDEO_FILE) == _record()
    assert _names(group) == ["42.png", rival.name, path.name]


@pytest.mark.spec("video:refusals:the-same-image-prompt-and-seed")
def test_video_request_a_rivals_same_request_is_not_queued_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    rival = _rival_takes_video_1(group, _record(), monkeypatch)

    with pytest.raises(Refusal, match="already holds this image, prompt and seed"):
        publish(group, 42, _record())

    assert _names(group) == ["42.png", rival.name]


@pytest.mark.spec("video:refusals:an-image-deleted-meanwhile")
def test_video_request_of_an_image_deleted_meanwhile_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    group = _group(tmp_path)
    _held(group, "7.png")

    with pytest.raises(Refusal, match=r"42\.png is gone"):
        publish(group, 42, _record())

    assert _names(group) == ["7.png"]

    # The whole group goes after the image was last seen, before the record lands.
    _held(group, "42.png")
    mkstemp = tempfile.mkstemp

    def deleted(*, dir: Path, prefix: str, suffix: str) -> tuple[int, str]:
        shutil.rmtree(group)
        return mkstemp(dir=dir, prefix=prefix, suffix=suffix)

    monkeypatch.setattr(tempfile, "mkstemp", deleted)

    with pytest.raises(Refusal, match=r"42\.png is gone"):
        publish(group, 42, _record())

    assert not group.exists()

    # The group goes right after the image is seen, before anything is written.
    monkeypatch.undo()
    group.mkdir()
    _held(group, "42.png")
    is_file = Path.is_file

    def gone_once_seen(path: Path) -> bool:
        found = is_file(path)
        if found and path == group / "42.png":
            shutil.rmtree(group)
        return found

    monkeypatch.setattr(Path, "is_file", gone_once_seen)

    with pytest.raises(Refusal, match=r"42\.png is gone"):
        publish(group, 42, _record())

    assert not group.exists()


@pytest.mark.spec("video:refusals:an-image-deleted-as-the-record-lands")
@pytest.mark.parametrize("taken", [False, True], ids=["record-left", "record-taken"])
def test_video_request_of_an_image_deleted_as_the_record_lands(
    taken: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    link = os.link

    def deleted(source: str, destination: Path) -> None:
        (group / "42.png").unlink()
        link(source, destination)
        # A delete may take the record first.
        if taken:
            destination.unlink()

    monkeypatch.setattr(os, "link", deleted)

    with pytest.raises(Refusal, match=r"42\.png is gone"):
        publish(group, 42, _record())

    assert _names(group) == []


# --- the request ----------------------------------------------------------------

PROMPT = "she turns her head"
# An hour ahead of UTC, so a record's time is told from a local one.
NOW = datetime(2026, 12, 16, 10, 12, tzinfo=timezone(timedelta(hours=1)))
LATER = datetime(2026, 12, 17, 8, 30, 5, tzinfo=UTC)


def _image(group: Path, name: str, width: int = 832, height: int = 1216) -> Path:
    """Write an image of this size in `group`, its header alone."""
    image = group / name
    image.write_bytes(png_bytes(width, height))
    return image


def _ask(
    image: Path,
    prompt: str = PROMPT,
    *,
    motion: str | None = None,
    edited: bool = False,
    seed: int | None = 5,
    recipe: str | None = None,
    seconds: int = SECONDS,
) -> Queued:
    """Request a video of `image` at `NOW`, any drawn seed from a fixed generator."""
    return request(
        image,
        prompt,
        motion=motion,
        edited=edited,
        seed=seed,
        rng=random.Random(7),
        now=NOW,
        recipe=recipe,
        seconds=seconds,
    )


def _names(group: Path) -> list[str]:
    return sorted(path.name for path in group.iterdir())


@pytest.mark.spec("video:request:a-render-is-queued")
def test_video_request_of_a_render_writes_its_queued_record(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")

    queued = _ask(image, motion="turn", edited=True)

    assert queued == Queued(group / "42.video-1.json", 1, 5)
    assert read(queued.record, VIDEO_FILE) == {
        "schema": VIDEO_FILE.schema,
        "recipe": RECIPE,
        "recipe_digest": registry.load_recipe(RECIPE).digest,
        "source": "42.png",
        "source_sha256": digest_of(image.read_bytes()),
        "size": [416, 608],
        "prompt": PROMPT,
        "motion": "turn",
        "edited": True,
        "seed": 5,
        "outcome": "queued",
        "at": "2026-12-16T09:12:00Z",
        "seconds": 5,
    }
    assert _names(group) == ["42.png", "42.video-1.json"]


@pytest.mark.spec("video:seconds:a-request-records-its-seconds")
def test_a_request_records_its_seconds(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")

    longer = _ask(image, recipe=ONE_WAY, seconds=8, seed=1)
    default = _ask(image, recipe=ONE_WAY, seed=2)

    assert read(longer.record, VIDEO_FILE)["seconds"] == 8
    assert read(default.record, VIDEO_FILE)["seconds"] == 5


@pytest.mark.spec("video:seconds:a-record-with-none-reads-as-five")
def test_a_record_with_no_seconds_reads_as_five(tmp_path: Path) -> None:
    body = _record()
    assert "seconds" not in body
    assert seconds_of(body) == SECONDS == 5
    assert seconds_of({**body, "seconds": 8}) == 8

    clip, held = _queued(tmp_path, "failed")
    record = clip.with_suffix(VIDEO_RECORD)
    older = {key: value for key, value in held.items() if key != "seconds"}
    record.write_text(json.dumps(older))

    again(clip, now=LATER)

    queued = read(record, VIDEO_FILE)
    assert "seconds" not in queued
    assert seconds_of(queued) == 5


@pytest.mark.spec("video:refusals:seconds-outside-two-to-ten")
@pytest.mark.parametrize("seconds", [LEAST - 1, MOST + 1, 0, -3, 2.5])
def test_a_request_refuses_seconds_outside_two_to_ten(
    seconds: float, tmp_path: Path
) -> None:
    group = _group(tmp_path)

    with pytest.raises(Refusal, match=f"{seconds} seconds.*2 to 10"):
        _ask(_image(group, "42.png"), recipe=ONE_WAY, seconds=cast(int, seconds))

    assert _names(group) == ["42.png"]


@pytest.mark.spec_exempt("structural: a damaged record is refused, not crashed on")
@pytest.mark.parametrize("seconds", [0, -2, 11, 2.5, "5", True])
def test_a_record_holding_damaged_seconds_is_refused(
    seconds: object, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    queued = _ask(_image(group, "42.png"), recipe=ONE_WAY)
    damaged = {**read(queued.record, VIDEO_FILE), "seconds": seconds}
    queued.record.write_text(json.dumps(damaged))

    with pytest.raises(Refusal, match="no whole number from 2 to 10; run `.*discard"):
        whole_record(group, 42, queued.number)
    with pytest.raises(Refusal, match="no whole number from 2 to 10"):
        seconds_of(read(queued.record, VIDEO_FILE))


@pytest.mark.spec_exempt("structural: a wrong remedy deletes nothing")
def test_a_chains_clips_with_no_record_are_named_to_delete(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.video-1.raw-1.mp4", "42.video-1.raw-2.mp4")

    with pytest.raises(Refusal) as refused:
        whole_record(group, 42, 1)

    raws = (shlex.quote(str(group / f"42.video-1.raw-{n}.mp4")) for n in (1, 2))
    assert f"delete {' '.join(raws)}" in str(refused.value)


@pytest.mark.spec("video:refusals:seconds-outside-two-to-ten")
@pytest.mark.parametrize("seconds", [LEAST, MOST])
def test_a_request_takes_the_least_and_the_most_seconds(
    seconds: int, tmp_path: Path
) -> None:
    group = _group(tmp_path)

    queued = _ask(_image(group, "42.png"), recipe=ONE_WAY, seconds=seconds)

    assert read(queued.record, VIDEO_FILE)["seconds"] == seconds


@pytest.mark.spec("video:refusals:a-loop-past-five-seconds")
def test_a_loop_past_five_seconds_is_refused(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")

    with pytest.raises(Refusal, match=f"loop runs {LEAST} to {LOOP_MOST} seconds"):
        _ask(image, recipe=RECIPE, seconds=LOOP_MOST + 1)

    assert _names(group) == ["42.png"]
    assert _ask(image, recipe=RECIPE, seconds=LOOP_MOST).number == 1
    # A one-way video of the same length is taken: the bound is the loop's alone.
    assert _ask(image, recipe=ONE_WAY, seconds=LOOP_MOST + 1, seed=6).number == 2


@pytest.mark.spec("video:request:a-render-is-queued")
def test_video_verb_takes_its_seconds(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = str(_image(group, "42.png"))

    code, _, err = _verb(
        tmp_path, image, "--prompt", PROMPT, "--recipe", ONE_WAY, "--seconds", "8"
    )

    assert (code, err) == (0, "")
    assert read(group / "42.video-1.json", VIDEO_FILE)["seconds"] == 8


@pytest.mark.spec("video:request:an-edit-image-is-queued")
def test_video_request_of_an_edits_image_counts_on_the_renders_seed(
    tmp_path: Path,
) -> None:
    group = _group(tmp_path)
    _ask(_image(group, "42.png"))

    queued = _ask(_image(group, "42.edit-1.png"), seed=None)

    drawn = random.Random(7).getrandbits(SEED_BITS)
    assert queued == Queued(group / "42.video-2.json", 2, drawn)
    body = read(queued.record, VIDEO_FILE)
    assert (body["source"], body["seed"]) == ("42.edit-1.png", drawn)


@pytest.mark.spec_exempt("structural: only a render or an edit's image is requested")
@pytest.mark.parametrize(
    ("given", "why"),
    [
        ("7.png", "not an image a render wrote"),
        ("notes.png", "not an image a render wrote"),
        ("42.edit-9.png", "not an edit's image"),
    ],
)
def test_video_request_of_any_other_path_is_refused(
    given: str, why: str, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, "notes.png")

    with pytest.raises(Refusal, match=why):
        _ask(group / given)

    assert _names(group) == ["notes.png"]


@pytest.mark.spec("video:refusals:an-empty-prompt")
@pytest.mark.parametrize("prompt", ["", " \n\t"])
def test_video_request_refuses_a_blank_prompt(prompt: str, tmp_path: Path) -> None:
    group = _group(tmp_path)

    with pytest.raises(Refusal, match="the prompt is empty"):
        _ask(_image(group, "42.png"), prompt)

    assert _names(group) == ["42.png"]


@pytest.mark.spec("video:refusals:an-edit-with-no-image")
def test_video_request_refuses_an_edit_with_no_image(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.edit-1.json")

    with pytest.raises(Refusal, match="edit 1 has no image yet") as refused:
        _ask(group / "42.edit-1.png")

    runs = shlex.quote(str(tmp_path))
    assert f"`python -m isekai render {runs}`" in str(refused.value)
    assert _names(group) == ["42.edit-1.json"]


@pytest.mark.spec("video:refusals:a-size-whose-half-is-no-multiple-of-16")
@pytest.mark.parametrize(("width", "height"), [(848, 1216), (832, 1232)])
def test_video_request_refuses_a_side_whose_half_is_no_multiple_of_16(
    width: int, height: int, tmp_path: Path
) -> None:
    group = _group(tmp_path)

    with pytest.raises(Refusal, match=f"{width}x{height}"):
        _ask(_image(group, "42.png", width, height))

    assert _names(group) == ["42.png"]


def _marked(record: Path, outcome: VideoOutcome) -> VideoRecord:
    """Rewrite the record at `record` with this outcome, and return what it holds."""
    body = read(record, VIDEO_FILE)
    body["outcome"] = outcome
    replace(record, VIDEO_FILE, body)
    return body


@pytest.mark.spec("video:refusals:the-same-image-prompt-and-seed")
@pytest.mark.parametrize("outcome", ["queued", "made", "failed"])
def test_video_request_refuses_the_same_image_prompt_and_seed(
    outcome: VideoOutcome, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")
    _marked(_ask(image).record, outcome)

    with pytest.raises(Refusal) as refused:
        _ask(image, motion="turn", edited=True)

    clip = shlex.quote(str(group / "42.video-1.mp4"))
    again_it = f"`python -m isekai video --again {clip}`"
    assert clip in str(refused.value)
    assert (again_it in str(refused.value)) is (outcome == "failed")
    assert _names(group) == ["42.png", "42.video-1.json"]


@pytest.mark.spec("video:refusals:the-same-image-prompt-and-seed")
@pytest.mark.parametrize(
    ("name", "prompt", "seed"),
    [
        ("42.edit-1.png", PROMPT, 5),
        ("42.png", "she looks away", 5),
        ("42.png", PROMPT, 6),
    ],
)
def test_video_request_takes_one_that_differs_in_image_prompt_or_seed(
    name: str, prompt: str, seed: int, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _ask(_image(group, "42.png"))

    assert _ask(_image(group, name), prompt, seed=seed).number == 2


@pytest.mark.spec("video:choice:a-one-way-motion-takes-the-one-way-recipe")
@pytest.mark.spec("video:choice:a-loop-motion-takes-the-loop-recipe")
@pytest.mark.spec("video:choice:no-motion-takes-the-loop-recipe")
@pytest.mark.parametrize(
    ("motion", "taken"),
    [("waves", ONE_WAY), ("breathing", RECIPE), (None, RECIPE), ("turn", RECIPE)],
)
def test_video_request_takes_the_recipe_its_motion_names(
    motion: str | None, taken: str, tmp_path: Path
) -> None:
    group = _group(tmp_path)

    body = read(_ask(_image(group, "42.png"), motion=motion).record, VIDEO_FILE)

    assert (body["recipe"], body["recipe_digest"]) == (
        taken,
        registry.load_recipe(taken).digest,
    )


@pytest.mark.spec("video:choice:no-motion-takes-the-loop-recipe")
@pytest.mark.parametrize("named", [None, RECIPE, ONE_WAY])
def test_video_request_with_no_motion_reads_no_motions_file(
    named: str | None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = Path.read_text

    def broken(path: Path, encoding: str | None = None) -> str:
        text = real(path, encoding)
        return f"{text}," if path.name == registry.MOTIONS_NAME else text

    group = _group(tmp_path)
    monkeypatch.setattr(Path, "read_text", broken)

    body = read(_ask(_image(group, "42.png"), recipe=named).record, VIDEO_FILE)

    assert body["recipe"] == (named or RECIPE)


@pytest.mark.spec("video:refusals:a-recipe-that-is-not-the-motions")
@pytest.mark.parametrize(
    ("named", "motion", "holder"),
    [(RECIPE, "waves", ONE_WAY), (ONE_WAY, "breathing", RECIPE)],
)
def test_video_request_refuses_a_recipe_that_is_not_the_motions(
    named: str, motion: str, holder: str, tmp_path: Path
) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")

    with pytest.raises(Refusal, match=f"is {holder}'s, not {named}'s") as refused:
        _ask(image, motion=motion, recipe=named)

    assert "drop --recipe, or give another --motion" in str(refused.value)
    assert _names(group) == ["42.png"]
    body = read(_ask(image, motion=motion, recipe=holder).record, VIDEO_FILE)
    assert body["recipe"] == holder


# --- the composed prompt ---------------------------------------------------------


@pytest.mark.spec("video:prompt:the-sentence-follows-the-sheet")
def test_video_sentence_follows_the_sheet_whatever_the_order_of_its_fields() -> None:
    fields = {
        "background": ["dark background"],
        "pose": ["leaning against a wall"],
        "clothes": ["black leather jacket"],
        "hair_colour": ["blonde hair"],
        "hair_silhouette": ["long hair", "wavy hair"],
        "count": ["1girl", "solo"],
        "framing": ["close portrait"],
        "eye_colour": ["blue eyes"],
        "expression": ["smile"],
    }

    assert sentence(fields) == (
        "Close portrait of a woman with long wavy blonde hair, in a black leather "
        "jacket, leaning against a wall, on a dark background."
    )


@pytest.mark.spec("video:prompt:the-sentence-follows-the-sheet")
@pytest.mark.parametrize(
    ("fields", "written"),
    [
        (
            {"framing": ["upper body", "from side"]},
            "Upper body, from side of a person.",
        ),
        (
            {"hair_silhouette": ["ponytail", "long hair", "bangs"]},
            "A person with long hair, ponytail, bangs.",
        ),
        ({"hair_silhouette": ["ponytail", "bangs"]}, "A person with ponytail, bangs."),
        ({"clothes": ["apron"]}, "A person, in an apron."),
        ({"clothes": ["dress"]}, "A person, in a dress."),
        ({"clothes": ["jeans"]}, "A person, in jeans."),
        (
            {"clothes": ["shirt", "jeans", "open jacket"]},
            "A person, in a shirt, jeans and an open jacket.",
        ),
        ({"clothes": ["hat", "scarf"]}, "A person, in a hat and a scarf."),
        (
            {"clothes": ["uniform", "one-piece swimsuit"]},
            "A person, in a uniform and a one-piece swimsuit.",
        ),
        ({"pose": ["sitting", "arms up"]}, "A person, sitting, arms up."),
        (
            {"background": ["simple background", "outdoors", "white background"]},
            "A person, on a simple white background, outdoors.",
        ),
        ({"background": ["outdoors", "night"]}, "A person, outdoors, night."),
    ],
)
def test_video_sentence_writes_each_part_as_words(
    fields: dict[str, list[str]], written: str
) -> None:
    assert sentence(fields) == written


@pytest.mark.spec("video:prompt:an-empty-field-is-skipped")
def test_video_sentence_skips_an_empty_field() -> None:
    empty: dict[str, list[str]] = {
        "framing": [],
        "hair_colour": [],
        "hair_silhouette": [],
        "clothes": [],
        "pose": [],
        "background": [],
    }

    assert sentence({"count": ["1girl"], **empty}) == "A woman."
    assert sentence({"count": ["1girl"]}) == "A woman."


@pytest.mark.spec("video:prompt:the-pronoun-follows-the-subject")
@pytest.mark.parametrize(
    ("count", "head", "begins"),
    [
        (["1girl", "solo"], "A woman.", "She breathes slowly and blinks once"),
        (["1boy"], "A man.", "He breathes slowly and blinks once"),
        (["2girls"], "Women.", "They breathe slowly and blink once"),
        (["multiple girls", "3girls"], "Women.", "They breathe"),
        (["2boys"], "Men.", "They breathe"),
        (["multiple boys"], "Men.", "They breathe"),
        (["1girl", "1boy"], "A person.", "They breathe"),
        (["1girl", "multiple boys"], "A person.", "They breathe"),
        (["solo"], "A person.", "They breathe"),
        ([], "A person.", "They breathe"),
    ],
)
def test_video_sentence_and_motion_take_the_subjects_pronoun(
    count: list[str], head: str, begins: str
) -> None:
    motions = registry.load_motions(RECIPE)

    breathing = compose({"count": count}, motions)["breathing"]

    assert breathing.startswith(f"{motions.prefix} {head} {begins}")


@pytest.mark.spec("video:prompt:the-pronoun-follows-the-subject")
@pytest.mark.parametrize(
    ("count", "text"),
    [
        ("1girl", "She tilts her head very slightly, then returns to her first pose."),
        ("1boy", "He tilts his head very slightly, then returns to his first pose."),
        (
            "2girls",
            "They tilt their head very slightly, then return to their first pose.",
        ),
    ],
)
def test_video_sentence_and_motion_take_the_subjects_possessive(
    count: str, text: str
) -> None:
    motions = registry.load_motions(RECIPE)

    composed = compose({"count": [count]}, motions)

    assert list(composed) == [motion.name for motion in motions.motions]
    assert text in composed["a slight head tilt"]
    assert not any("{" in prompt for prompt in composed.values())


# --- the offer -------------------------------------------------------------------


@pytest.mark.spec("video:offer:an-offer-carries-a-request")
def test_video_offer_holds_what_a_request_takes_and_writes_nothing(
    tmp_path: Path,
) -> None:
    group = _group(tmp_path)
    image = _image(group, "42.png")
    fields = {"count": ["1girl"], "clothes": ["dress"]}

    offered = offer(image, fields, random.Random(7))

    loop = compose(fields, registry.load_motions(RECIPE))
    one_way = compose(fields, registry.load_motions(ONE_WAY))
    assert offered == Offer(
        prompts={**loop, **one_way},
        recipes={**dict.fromkeys(loop, RECIPE), **dict.fromkeys(one_way, ONE_WAY)},
        size=[416, 608],
        fps=32,
        seconds=5,
        least=2,
        most=10,
        loop_most=5,
        seed=random.Random(7).getrandbits(SEED_BITS),
    )
    assert list(offered.prompts) == [*loop, *one_way]
    assert _names(group) == ["42.png"]
    assert sorted(RECIPES) == registry.tracked_recipes()
    for name in RECIPES:
        kept = registry.load_recipe(name).graph()["kept"]["inputs"]["length"]
        assert kept == 2 * SAMPLED * SECONDS


# --- again -----------------------------------------------------------------------

_RUNTIME: Runtime = {
    "comfyui_version": "0.3",
    "python_version": "3.12",
    "pytorch_version": "2.8",
}


def _queued(tmp_path: Path, outcome: VideoOutcome) -> tuple[Path, VideoRecord]:
    """Request a video and give it `outcome`; return its clip's path and record."""
    group = _group(tmp_path)
    queued = _ask(_image(group, "42.png"), motion="turn")
    body = _marked(queued.record, outcome)
    return queued.record.with_suffix(VIDEO_CLIP), body


@pytest.mark.spec("video:again:a-failed-video-is-queued-again")
def test_video_again_queues_a_failed_video_and_drops_what_its_run_recorded(
    tmp_path: Path,
) -> None:
    clip, asked = _queued(tmp_path, "queued")
    record = clip.with_suffix(VIDEO_RECORD)
    failed: VideoRecord = {
        **asked,
        "outcome": "failed",
        "at": "2026-12-16T11:00:00Z",
        "reason": "the pod ran out of memory",
        "graph_sha256": "c" * 64,
        "runtime": _RUNTIME,
        "duration": 12.5,
    }
    replace(record, VIDEO_FILE, failed)

    assert again(clip, now=LATER) == record

    body = read(record, VIDEO_FILE)
    assert body == {**asked, "at": "2026-12-17T08:30:05Z"}
    assert list(body) == list(asked)

    # A chain's kept segment was paid for: its seconds stay, and the rest add to them.
    replace(record, VIDEO_FILE, failed)
    _held(clip.parent, "42.video-1.raw-1.mp4")

    again(clip, now=LATER)

    chained = read(record, VIDEO_FILE)
    assert chained["duration"] == 12.5
    assert "graph_sha256" not in chained
    assert "runtime" not in chained


@pytest.mark.spec("video:again:a-failed-video-keeps-its-seconds")
@pytest.mark.spec("video:again:seconds-beside-again-are-refused")
def test_again_keeps_its_seconds(tmp_path: Path) -> None:
    group = _group(tmp_path)
    queued = _ask(_image(group, "42.png"), recipe=ONE_WAY, seconds=8)
    record = queued.record
    failed = _marked(record, "failed")
    clip = record.with_suffix(VIDEO_CLIP)

    refused = _verb(tmp_path, "--seconds", "8", "--again", str(clip))

    assert refused[0] == 1
    assert "drop --seconds from the command" in refused[2]
    assert read(record, VIDEO_FILE) == failed

    again(clip, now=LATER)

    assert read(record, VIDEO_FILE)["seconds"] == 8


@pytest.mark.spec("video:again:any-other-video-is-refused")
@pytest.mark.parametrize("outcome", ["queued", "made"])
def test_video_again_refuses_a_video_that_did_not_fail(
    outcome: VideoOutcome, tmp_path: Path
) -> None:
    clip, _ = _queued(tmp_path, outcome)
    record = clip.with_suffix(VIDEO_RECORD)
    before = record.read_bytes()

    with pytest.raises(Refusal, match=f"the video is {outcome}, not failed"):
        again(clip, now=LATER)

    assert record.read_bytes() == before


@pytest.mark.spec("video:again:a-video-of-a-changed-recipe-is-refused")
def test_video_again_refuses_a_video_of_a_changed_recipe(tmp_path: Path) -> None:
    clip, body = _queued(tmp_path, "failed")
    record = clip.with_suffix(VIDEO_RECORD)
    stale: VideoRecord = {**body, "recipe_digest": "a" * 64}
    replace(record, VIDEO_FILE, stale)
    before = record.read_bytes()

    with pytest.raises(Refusal, match="loop-wan has changed") as refused:
        again(clip, now=LATER)

    assert f"`python -m isekai discard {shlex.quote(str(clip))}`" in str(refused.value)
    assert record.read_bytes() == before


@pytest.mark.spec_exempt("structural: an unreadable record names a fix that works")
@pytest.mark.parametrize(
    "asked",
    [
        lambda clip: again(clip, now=LATER),
        lambda clip: _ask(clip.parent / "42.png"),
    ],
    ids=["again", "request"],
)
def test_video_an_unreadable_record_names_the_discard_of_its_video(
    asked: Callable[[Path], object], tmp_path: Path
) -> None:
    clip, _ = _queued(tmp_path, "failed")
    clip.with_suffix(VIDEO_RECORD).write_text("{ not json")

    with pytest.raises(Refusal) as refused:
        asked(clip)

    assert f"`python -m isekai discard {shlex.quote(str(clip))}`" in str(refused.value)


@pytest.mark.spec_exempt("structural: --again takes a video's path")
def test_video_again_refuses_a_path_of_no_video(tmp_path: Path) -> None:
    group = _group(tmp_path)

    with pytest.raises(Refusal, match="is not a video's path"):
        again(_image(group, "42.png"), now=LATER)


# --- the finish ------------------------------------------------------------------


@dataclass
class PatchedClip:
    """A `Codec` whose clip's first frame alone holds a patch, keeping what it gets."""

    written: bytes = b""

    def check(self) -> None:
        pass

    def read(self, clip: Path, width: int, height: int) -> bytes:
        frames = np.full((FADE + 4, height, width, 3), 100, np.uint8)
        frames[0, :16, :16] = 255
        return frames.tobytes()

    def write(
        self, path: Path, frames: bytes, width: int, height: int, fps: int
    ) -> None:
        self.written = frames


@pytest.mark.spec("video:finish:the-recipe-decides")
def test_video_finish_follows_the_records_recipe(tmp_path: Path) -> None:
    group = _group(tmp_path)
    source = group / "42.png"
    Picture.new("RGB", (64, 96), (200, 120, 60)).save(source)
    run = group.parent.parent.parent
    finished: dict[str, np.ndarray] = {}

    for number, recipe in enumerate((RECIPE, ONE_WAY), start=1):
        body: VideoRecord = {
            **_record(),
            "recipe": recipe,
            "source_sha256": digest_of(source.read_bytes()),
            "size": [32, 48],
        }
        video = Video(Run(run.name, run), FLOW, group, 42, number)
        create(video.record, VIDEO_FILE, body)
        video.raw.write_bytes(b"the pod's clip")
        codec = PatchedClip()
        finish(video, body, codec, now=LATER)
        finished[recipe] = np.frombuffer(codec.written, np.uint8).reshape(-1, 48, 32, 3)

    loop, one_way = finished[RECIPE], finished[ONE_WAY]
    # The patch fades into the loop's last frame, and into no frame of the other.
    assert loop[-1, 0, 0, 0] > loop[1, 0, 0, 0]
    assert (one_way[1:] == one_way[1]).all()
    assert (loop[0] == one_way[0]).all()


# --- the verb --------------------------------------------------------------------


def _verb(tmp_path: Path, *argv: str) -> tuple[int, str, str]:
    """Run `video` with `argv` through `dispatch`; return its exit and both streams."""
    args = build_parser().parse_args(["video", *argv])
    out, err = io.StringIO(), io.StringIO()
    wired = dataclasses.replace(
        wiring_from(runs=tmp_path), rng=random.Random(7), out=out, err=err
    )
    return dispatch(args, wired), out.getvalue(), err.getvalue()


@pytest.mark.spec("video:request:a-render-is-queued")
def test_video_verb_prints_the_record_it_wrote(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = str(_image(group, "42.png"))

    said = _verb(
        tmp_path,
        image,
        "--prompt",
        PROMPT,
        "--motion",
        "turn",
        "--edited",
        "--seed",
        "0",
    )

    assert said == (0, f"video wrote 0123_ada/{FLOW}/outputs/001/42.video-1.json\n", "")
    body = read(group / "42.video-1.json", VIDEO_FILE)
    assert (body["prompt"], body["motion"], body["edited"], body["seed"]) == (
        PROMPT,
        "turn",
        True,
        0,
    )


@pytest.mark.spec("video:choice:a-named-recipe-is-taken")
def test_video_verb_takes_a_named_recipe(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = str(_image(group, "42.png"))

    code, _, err = _verb(tmp_path, image, "--prompt", PROMPT, "--recipe", ONE_WAY)

    assert (code, err) == (0, "")
    body = read(group / "42.video-1.json", VIDEO_FILE)
    assert (body["recipe"], body["motion"]) == (ONE_WAY, None)


@pytest.mark.spec("video:again:a-failed-video-is-queued-again")
def test_video_verb_prints_the_record_it_queued_again(tmp_path: Path) -> None:
    clip, _ = _queued(tmp_path, "failed")

    said = _verb(tmp_path, "--again", str(clip))

    record = f"0123_ada/{FLOW}/outputs/001/42.video-1.json"
    assert said == (0, f"video queued again {record}\n", "")
    assert read(clip.with_suffix(VIDEO_RECORD), VIDEO_FILE)["outcome"] == "queued"


@pytest.mark.spec("video:refusals:an-empty-prompt")
def test_video_verb_reads_a_missing_prompt_as_empty(tmp_path: Path) -> None:
    group = _group(tmp_path)
    image = str(_image(group, "42.png"))

    code, out, err = _verb(tmp_path, image)

    assert (code, out) == (1, "")
    assert err.startswith(f"refused: {image}: the prompt is empty")
    assert _names(group) == ["42.png"]


@pytest.mark.spec_exempt("structural: --again takes the video alone")
@pytest.mark.parametrize(
    ("beside", "named"),
    [
        (("42.png",), "an image"),
        (("--prompt", ""), "--prompt"),
        (("--motion", "turn"), "--motion"),
        (("--recipe", ONE_WAY), "--recipe"),
        (("--edited",), "--edited"),
        (("--seed", "0"), "--seed"),
    ],
)
def test_video_verb_refuses_again_beside_a_requests_argument(
    beside: tuple[str, ...], named: str, tmp_path: Path
) -> None:
    clip, _ = _queued(tmp_path, "failed")
    record = clip.with_suffix(VIDEO_RECORD)
    before = record.read_bytes()

    code, out, err = _verb(tmp_path, *beside, "--again", str(clip))

    assert (code, out) == (1, "")
    assert f"drop {named} from the command" in err
    assert record.read_bytes() == before


@pytest.mark.spec_exempt("structural: a request names its image, or --again a video")
def test_video_verb_refuses_neither_an_image_nor_again(tmp_path: Path) -> None:
    code, out, err = _verb(tmp_path, "--prompt", PROMPT)

    assert (code, out) == (1, "")
    assert "`python -m isekai video <image> --prompt <text>`" in err


@pytest.mark.spec("video:again:any-other-video-is-refused")
def test_video_verb_names_the_video_it_refuses(tmp_path: Path) -> None:
    clip, _ = _queued(tmp_path, "queued")

    code, out, err = _verb(tmp_path, "--again", str(clip))

    assert (code, out) == (1, "")
    assert err.startswith(f"refused: {clip}: the video is queued, not failed")


# --- the delete ------------------------------------------------------------------


def _video(group: Path, number: int, source: str = "42.png", *held: str) -> None:
    """Write video `number` of seed 42, made from `source`, with the `held` files."""
    body: VideoRecord = {**_record(), "source": source}
    create(video_file(group, 42, number, VIDEO_RECORD), VIDEO_FILE, body)
    _held(group, *(f"42.video-{number}{suffix}" for suffix in held))


def _edit(group: Path, number: int, source: str) -> None:
    """Write edit `number` of seed 42, made from `source`, with its image."""
    record = {"schema": EDIT_FILE.schema, "source": source}
    (group / f"42.edit-{number}.json").write_text(json.dumps(record))
    _held(group, f"42.edit-{number}.png")


@pytest.mark.spec("video:discard:a-video-alone")
@pytest.mark.parametrize("held", [(), (VIDEO_CLIP,), (VIDEO_CLIP, VIDEO_RAW)])
def test_video_discard_of_one_video_leaves_every_other_file(
    held: tuple[str, ...], tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png", "42.render.json")
    _edit(group, 1, "42.png")
    _video(group, 1, "42.png", *held)
    _video(group, 2, "42.edit-1.png", VIDEO_CLIP)
    before = _names(group)
    gone = [video_file(group, 42, 1, suffix) for suffix in (*held, VIDEO_RECORD)]

    deleted = delete_video(group / "42.video-1.mp4")

    assert deleted == Deleted(gone, [])
    assert _names(group) == sorted(set(before) - {path.name for path in gone})


@pytest.mark.spec("video:discard:a-chains-raw-clips-go-with-it")
def test_a_discard_takes_a_chains_raw_clips(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    _video(group, 1, "42.png", ".raw-1.mp4")
    _video(group, 2, "42.png", VIDEO_CLIP)

    deleted = delete_video(group / "42.video-1.mp4")

    assert deleted == Deleted(
        [group / "42.video-1.raw-1.mp4", group / "42.video-1.json"], []
    )
    assert _names(group) == ["42.png", "42.video-2.json", "42.video-2.mp4"]

    # A chain with no record names each raw clip it holds, as the file to delete.
    _edit(group, 1, "42.png")
    _held(group, "42.video-3.raw-1.mp4", "42.video-3.raw-2.mp4")
    before = _names(group)

    with pytest.raises(Refusal, match="has no record") as refused:
        discard_edit(group / "42.edit-1.png")

    raws = (shlex.quote(str(group / f"42.video-3.raw-{n}.mp4")) for n in (1, 2))
    assert f"delete {' '.join(raws)}" in str(refused.value)
    assert _names(group) == before


@pytest.mark.spec_exempt("structural: a path naming no video deletes nothing")
def test_video_discard_of_a_path_of_no_video_is_refused(tmp_path: Path) -> None:
    group = _group(tmp_path)
    _video(group, 1)
    before = _names(group)

    with pytest.raises(Refusal, match="is not a video's path"):
        discard_video(group / "42.video-2.mp4")

    assert _names(group) == before


@pytest.mark.spec("video:discard:a-render-takes-its-videos")
@pytest.mark.parametrize(
    "owner",
    [discard_render, lambda image: delete_render(image).files],
    ids=["discard", "delete"],
)
def test_video_discard_takes_every_video_of_a_render(
    owner: Callable[[Path], list[Path]], tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png", "42.render.json", "7.png", "7.video-1.json")
    _edit(group, 1, "42.png")
    _video(group, 1, "42.png", VIDEO_CLIP)
    _video(group, 2, "42.edit-1.png", VIDEO_RAW)

    deleted = owner(group / "42.png")

    assert [path.name for path in deleted][-4:] == [
        "42.video-1.mp4",
        "42.video-1.json",
        "42.video-2.raw.mp4",
        "42.video-2.json",
    ]
    assert _names(group) == ["7.png", "7.video-1.json"]


@pytest.mark.spec("video:discard:a-render-takes-its-videos")
def test_video_discard_takes_the_group_of_a_last_render_with_videos(
    tmp_path: Path,
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png", "001.error.1.transient.json")
    _video(group, 1, "42.png", VIDEO_CLIP)

    deleted = discard_render(group / "42.png")

    assert deleted[-1] == group
    assert not group.exists()


@pytest.mark.spec("video:discard:an-edit-takes-its-videos")
@pytest.mark.parametrize(
    "owner",
    [discard_edit, lambda image: delete_edit(image).files],
    ids=["discard", "delete"],
)
def test_video_discard_takes_the_videos_of_each_edit_that_goes(
    owner: Callable[[Path], list[Path]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png")
    _edit(group, 1, "42.png")
    _edit(group, 2, "42.edit-1.png")
    _edit(group, 3, "42.png")
    sources = ["42.png", "42.edit-1.png", "42.edit-2.png", "42.edit-3.png"]
    for number, source in enumerate(sources, start=1):
        _video(group, number, source, VIDEO_CLIP)
    real = Path.unlink

    def requested_first(path: Path, missing_ok: bool = False) -> None:
        # A request lands after the records were read, while the image is there.
        late = video_file(group, 42, 5, VIDEO_RECORD)
        if path.name == "42.edit-1.png" and not late.exists():
            _video(group, 5, "42.edit-1.png")
        real(path, missing_ok)

    monkeypatch.setattr(Path, "unlink", requested_first)

    deleted = owner(group / "42.edit-1.png")

    assert [path.name for path in deleted] == [
        "42.edit-1.png",
        "42.edit-1.json",
        "42.edit-2.png",
        "42.edit-2.json",
        "42.video-2.mp4",
        "42.video-2.json",
        "42.video-3.mp4",
        "42.video-3.json",
        "42.video-5.json",
    ]
    assert video_numbers(group, 42) == [1, 4]


@pytest.mark.spec("video:discard:an-unreadable-record-refuses")
@pytest.mark.parametrize(
    "owner", [discard_edit, delete_edit], ids=["discard", "delete"]
)
def test_video_discard_takes_nothing_beside_an_unreadable_record(
    owner: Callable[[Path], object], tmp_path: Path
) -> None:
    library = tmp_path / "lib"
    (library / "b" / "sources").mkdir(parents=True)
    group = _group(library / "b" / "runs")
    _image(group, "42.png")
    _edit(group, 1, "42.png")
    _video(group, 1, "42.edit-1.png", VIDEO_CLIP)
    (group / "42.video-2.json").write_text("{ not json")
    run = group.parent.parent.parent
    thumbnail = thumbnail_of(library, Run(run.name, run), group / "42.edit-1.png")
    thumbnail.parent.mkdir(parents=True)
    thumbnail.write_bytes(b"jpg")
    before = tree(library)

    with pytest.raises(Refusal, match=r"42\.video-2\.json") as refused:
        owner(group / "42.edit-1.png")

    clip = shlex.quote(str(group / "42.video-2.mp4"))
    assert f"`python -m isekai discard {clip}`" in str(refused.value)
    assert tree(library) == before


@pytest.mark.spec("video:discard:an-unreadable-record-refuses")
@pytest.mark.parametrize("held", [(VIDEO_CLIP,), (VIDEO_CLIP, VIDEO_RAW), (VIDEO_RAW,)])
def test_video_discard_takes_nothing_beside_a_video_with_no_record(
    held: tuple[str, ...], tmp_path: Path
) -> None:
    group = _group(tmp_path)
    _held(group, "42.png", *(f"42.video-1{suffix}" for suffix in held))
    _edit(group, 1, "42.png")
    before = _names(group)

    with pytest.raises(Refusal, match="has no record") as refused:
        discard_edit(group / "42.edit-1.png")

    assert _names(group) == before
    named = shlex.quote(str(video_file(group, 42, 1, held[0])))
    fix = f"python -m isekai discard {named}" if VIDEO_CLIP in held else named
    assert fix in str(refused.value)
