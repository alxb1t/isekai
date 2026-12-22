"""The Civitai manifest: how it is read, what it refuses, and the files found."""

import json
from pathlib import Path
from typing import Any

import pytest

from isekai.foundation.civitai import (
    CIVITAI_PATH,
    CivitaiFile,
    civitai_dest,
    civitai_files_of,
    load_civitai_models,
)
from isekai.foundation.flow import Choice, LoraChoice
from isekai.foundation.refusal import Refusal

DIGEST = "ab" * 32
ENTRY: dict[str, Any] = {
    "dest": "loras/a.safetensors",
    "sha256": DIGEST,
    "bytes": 10,
    "version": 3,
    "file": 4,
}


def _written(tmp_path: Path, entries: list[Any], version: object = 1) -> Path:
    """Return a scratch manifest holding `entries`."""
    path = tmp_path / "civitai_models.json"
    path.write_text(json.dumps({"manifest_version": version, "entries": entries}))
    return path


@pytest.mark.spec("model-provisioning:civitai:the-manifest-is-read")
def test_the_civitai_manifest_is_read() -> None:
    files = load_civitai_models()

    assert files
    assert CIVITAI_PATH.is_file()
    assert [file.dest for file in files] == sorted(file.dest for file in files)
    for file in files:
        assert file.dest.startswith(("loras/", "checkpoints/"))
        assert len(file.sha256) == 64
        assert file.bytes > 0
        assert file.version > 0
        assert file.file > 0


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
@pytest.mark.parametrize(
    ("entries", "named"),
    [
        pytest.param(
            [{k: v for k, v in ENTRY.items() if k != "file"}],
            ["entry 1", "loras/a.safetensors", "file"],
            id="lacks-a-key",
        ),
        pytest.param(
            [{**ENTRY, "sources": []}],
            ["entry 1", "sources"],
            id="carries-an-unread-key",
        ),
        pytest.param(
            [ENTRY, {**ENTRY, "file": 5}],
            ["entry 2", "loras/a.safetensors", "repeats"],
            id="repeats-a-destination",
        ),
        pytest.param(
            [{**ENTRY, "dest": "vae/a.safetensors"}],
            ["entry 1", "vae/a.safetensors", "dest"],
            id="destination-outside-the-folders",
        ),
        pytest.param(
            [{**ENTRY, "dest": "loras/../a.safetensors"}],
            ["entry 1", "dest"],
            id="destination-that-climbs",
        ),
        pytest.param(
            [{**ENTRY, "dest": "/loras/a.safetensors"}],
            ["entry 1", "dest"],
            id="destination-that-is-absolute",
        ),
        pytest.param(
            [{**ENTRY, "sha256": "g" * 64}], ["entry 1", "sha256"], id="digest-not-hex"
        ),
        pytest.param(
            [{**ENTRY, "sha256": DIGEST.upper()}],
            ["entry 1", "sha256"],
            id="digest-in-capitals",
        ),
        pytest.param(
            [{**ENTRY, "sha256": "ab" * 31}],
            ["entry 1", "sha256"],
            id="digest-too-short",
        ),
        pytest.param(
            [{**ENTRY, "bytes": "10"}], ["entry 1", "bytes"], id="size-not-a-number"
        ),
        pytest.param(
            [{**ENTRY, "bytes": 1.5}], ["entry 1", "bytes"], id="size-not-whole"
        ),
        pytest.param(
            [{**ENTRY, "bytes": True}], ["entry 1", "bytes"], id="size-a-flag"
        ),
        pytest.param([{**ENTRY, "bytes": 0}], ["entry 1", "bytes"], id="size-zero"),
        pytest.param(
            [{**ENTRY, "version": 0}], ["entry 1", "version"], id="version-zero"
        ),
        pytest.param([{**ENTRY, "file": -2}], ["entry 1", "file"], id="file-negative"),
        pytest.param(
            ["loras/a.safetensors"], ["entry 1", "not an object"], id="not-an-entry"
        ),
    ],
)
def test_an_entry_that_cannot_be_read_is_refused(
    tmp_path: Path, entries: list[Any], named: list[str]
) -> None:
    with pytest.raises(Refusal) as refused:
        load_civitai_models(_written(tmp_path, entries))

    message = str(refused.value)
    assert "civitai_models.json" in message
    for part in named:
        assert part in message


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
@pytest.mark.parametrize("version", [0, 2, "1", True, None])
def test_a_manifest_of_another_version_is_refused(
    tmp_path: Path, version: object
) -> None:
    with pytest.raises(Refusal) as refused:
        load_civitai_models(_written(tmp_path, [ENTRY], version))

    assert "manifest_version" in str(refused.value)


@pytest.mark.spec("model-provisioning:civitai:an-entry-that-cannot-be-read-is-refused")
def test_an_entry_that_can_be_read_loads(tmp_path: Path) -> None:
    """The twin: every refusal above holds its fire for an entry that reads."""
    nested = {**ENTRY, "dest": "checkpoints/sub/b-1.safetensors", "file": 9}

    files = load_civitai_models(_written(tmp_path, [ENTRY, nested]))

    assert files == (
        CivitaiFile("loras/a.safetensors", DIGEST, 10, 3, 4),
        CivitaiFile("checkpoints/sub/b-1.safetensors", DIGEST, 10, 3, 9),
    )


@pytest.mark.spec_exempt(
    "structural: a choice's file names, matched as the models manifest's are"
)
def test_the_files_a_choice_names_are_found_by_the_tail_of_a_destination() -> None:
    lora = CivitaiFile("loras/a.safetensors", DIGEST, 10, 3, 4)
    base = CivitaiFile("checkpoints/b.safetensors", DIGEST, 10, 3, 5)
    other = CivitaiFile("loras/sub/c.safetensors", DIGEST, 10, 3, 6)
    files = [lora, base, other]

    assert civitai_dest("a.safetensors", files) == "loras/a.safetensors"
    assert civitai_dest("loras/a.safetensors", files) == "loras/a.safetensors"
    assert civitai_dest("sub/c.safetensors", files) == "loras/sub/c.safetensors"
    assert civitai_dest("c.safetensors", files) == "loras/sub/c.safetensors"
    assert civitai_dest("a.safetensor", files) is None
    assert civitai_dest("ra.safetensors", files) is None
    assert civitai_dest("b.safetensors", []) is None

    named = Choice("x", "X", "b.safetensors", LoraChoice("a.safetensors", 0.5), {}, {})
    assert civitai_files_of(named, files) == (base, lora)
    plain = Choice("y", "Y", None, None, {}, {})
    assert civitai_files_of(plain, files) == ()
    loraless = Choice(
        "z", "Z", "elsewhere.safetensors", LoraChoice("c.safetensors", 1), {}, {}
    )
    assert civitai_files_of(loraless, files) == (other,)
