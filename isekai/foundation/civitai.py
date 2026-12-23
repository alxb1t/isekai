"""The Civitai manifest: the files a pod lands at session time, each pinned by digest.

`config/civitai_models.json` declares a file a flow's choice names that Civitai
serves only to a bearer of a key. A link to one lives for hours, so the entry holds
the digest and size the pod checks the bytes against, never a source (D80).

Stdlib, `config`, `refusal` and `flow` only.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from isekai.foundation.config import keyed, read_keyed
from isekai.foundation.flow import Choice
from isekai.foundation.refusal import Refusal

CIVITAI_PATH = (
    Path(__file__).resolve().parent.parent.parent / "config" / "civitai_models.json"
)

MANIFEST_VERSION = 1
KEYS = ("manifest_version", "entries")
ENTRY_KEYS = ("dest", "sha256", "bytes", "version", "file")

# A destination is relative, under a folder the pod's ComfyUI reads, and climbs nowhere.
DEST = re.compile(r"^(loras|checkpoints)(/[A-Za-z0-9_.+-]+)+$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class CivitaiFile:
    """One file the pod lands: its place, digest and size, and Civitai's ids."""

    dest: str
    sha256: str
    bytes: int
    version: int
    file: int


def _whole(value: object) -> bool:
    """Return whether `value` is a positive whole number."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _bad(where: str, key: str, value: object, wanted: str, name: str) -> Refusal:
    """Return the refusal for an entry's `key` that declares `value`."""
    return Refusal(
        f"{where}: `{key}` declares {value!r}; it is {wanted} "
        f"-- correct the entry in {name}"
    )


def _entry(name: str, number: int, entry: Any) -> CivitaiFile:  # noqa: ANN401 -- read from a JSON document
    """Return the file `entry` declares, refusing naming the file and the entry."""
    where = f"{name} entry {number}"
    if not isinstance(entry, dict):
        raise Refusal(
            f"{where} is {entry!r}, not an object -- correct the entry in {name}"
        )
    if isinstance(entry.get("dest"), str):
        where = f"{where} ({entry['dest']})"
    keyed(entry, ENTRY_KEYS, where)
    dest, digest = entry["dest"], entry["sha256"]
    if (
        not isinstance(dest, str)
        or not DEST.match(dest)
        or {".", ".."} & set(dest.split("/"))
    ):
        raise _bad(
            where,
            "dest",
            dest,
            "a path under `loras/` or `checkpoints/`, climbing nowhere",
            name,
        )
    if not isinstance(digest, str) or not DIGEST.match(digest):
        raise _bad(where, "sha256", digest, "sixty-four lowercase hex digits", name)
    for key in ("bytes", "version", "file"):
        if not _whole(entry[key]):
            raise _bad(where, key, entry[key], "a positive whole number", name)
    return CivitaiFile(dest, digest, entry["bytes"], entry["version"], entry["file"])


def load_civitai_models(path: Path = CIVITAI_PATH) -> tuple[CivitaiFile, ...]:
    """Return the manifest's files in its order, refusing naming the file and the entry.

    e.g. a manifest of one entry -> `(CivitaiFile("loras/a.safetensors", ...),)`
    """
    document = read_keyed(path, KEYS)
    declared = document["manifest_version"]
    if not _whole(declared) or declared != MANIFEST_VERSION:
        raise _bad(
            path.name,
            "manifest_version",
            declared,
            f"{MANIFEST_VERSION}, the one version this build reads",
            path.name,
        )
    entries = document["entries"]
    if not isinstance(entries, list):
        raise _bad(path.name, "entries", entries, "a list of entries", path.name)
    files = tuple(
        _entry(path.name, number, entry) for number, entry in enumerate(entries, 1)
    )
    seen: set[str] = set()
    for number, file in enumerate(files, 1):
        if file.dest in seen:
            raise Refusal(
                f"{path.name} entry {number} ({file.dest}) repeats a destination "
                f"an earlier entry holds -- keep one entry in {path.name}"
            )
        seen.add(file.dest)
    return files


def civitai_dest(filename: str, files: Sequence[CivitaiFile]) -> str | None:
    """Return the destination `files` declare for a graph filename, if any.

    A graph name is matched against the tail of a destination, as the models
    manifest's are.
    e.g. "a.safetensors" -> "loras/a.safetensors"
    """
    for file in files:
        if file.dest == filename or file.dest.endswith(f"/{filename}"):
            return file.dest
    return None


def civitai_files_of(
    choice: Choice, files: Sequence[CivitaiFile]
) -> tuple[CivitaiFile, ...]:
    """Return the files `choice` names that `files` declare, its checkpoint first."""
    names = [choice.checkpoint, choice.lora.name if choice.lora is not None else None]
    found = (civitai_dest(name, files) for name in names if name is not None)
    return tuple(file for dest in found for file in files if file.dest == dest)
