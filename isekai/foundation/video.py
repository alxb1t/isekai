"""A video recipe: a directory whose manifest declares, and never computes.

A recipe shapes the clip made from a finished image. It is no flow and no edit: it
takes one image and a prompt.

**A recipe is flat, and its files are the manifest, its graph and its motions.**
The manifest names no other file, and each sits directly in the directory, because
the digest that freezes a recipe covers regular files alone. The suite holds each
tracked directory against a committed digest, as it does an edit's. The digest
leaves the motions out: each is words for a prompt, which a record keeps whole, so
a retuned motion makes no queued video stale.

Stdlib only.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from isekai.foundation.config import keyed
from isekai.foundation.flow import Workflow, manifest_digest
from isekai.foundation.refusal import Refusal

VIDEOS_DIR = Path(__file__).resolve().parent.parent.parent / "videos"

# The only version of `video.json`'s own format this build reads.
MANIFEST_VERSION = 1

MANIFEST_NAME = "video.json"
GRAPH_NAME = "graph.json"
MOTIONS_NAME = "motions.json"

# The only version of `motions.json`'s own format this build reads, its keys and
# each motion's.
MOTIONS_VERSION = 1
MOTIONS_KEYS = ("motions_version", "prefix", "motions")
MOTION_KEYS = ("name", "text")

# Every key a recipe must declare, checked as a set so one missing is named.
REQUIRED = ("video", "manifest_version", "size", "nodes")

# Every top-level key this build reads: exactly `REQUIRED`, there is no optional key.
KNOWN = REQUIRED

# The video is each side of its source over `divisor`, a multiple of `multiple`.
REQUIRED_SIZE = ("divisor", "multiple")

# The roles a request patches, each named by its id in the recipe's graph. A recipe
# that closes a ring also names `unseamed`, the frames before it.
REQUIRED_NODES = (
    "still",
    "half",
    "loop",
    "positive",
    "sample_high",
    "sample_low",
    "kept",
    "save",
)


@dataclass(frozen=True)
class Recipe:
    """One recipe, loaded: the size rule and the nodes its clip is made through."""

    id: str
    path: Path
    size: Mapping[str, int]
    nodes: Mapping[str, str]

    def graph(self) -> Workflow:
        """Return a fresh copy of this recipe's graph, parsed."""
        parsed: Any = json.loads((self.path / GRAPH_NAME).read_text())
        return parsed

    @cached_property
    def digest(self) -> str:
        """Return `recipe_digest` for this recipe, read once per loaded recipe."""
        return recipe_digest(self.id, self.path.parent)

    def node(self, role: str) -> str:
        """Return the graph id the manifest gives a role, or refuse naming the role."""
        if role not in self.nodes:
            raise Refusal(
                f"video recipe {self.id} declares no node for {role!r}; add it to "
                f"{MANIFEST_NAME}'s `nodes`, under a new recipe identifier"
            )
        return self.nodes[role]


@dataclass(frozen=True)
class Motion:
    """One motion: its name, and its text with the still's pronouns left open."""

    name: str
    text: str


@dataclass(frozen=True)
class Motions:
    """A recipe's motions in order, and the words each composed prompt opens with."""

    prefix: str
    motions: tuple[Motion, ...]


def tracked_recipes(videos_dir: Path = VIDEOS_DIR) -> list[str]:
    """Return every recipe this repository tracks, by identifier."""
    if not videos_dir.is_dir():
        return []
    return sorted(
        path.name for path in videos_dir.iterdir() if (path / MANIFEST_NAME).is_file()
    )


def recipe_digest(name: str, videos_dir: Path = VIDEOS_DIR) -> str:
    """Return the digest of a recipe's files but its motions, as bytes on disk."""
    return manifest_digest(name, videos_dir, skip=MOTIONS_NAME)


def load_motions(name: str, videos_dir: Path = VIDEOS_DIR) -> Motions:
    """Read one recipe's motions in order, refusing naming the key that is wrong."""
    path = videos_dir / name / MOTIONS_NAME
    where = f"{name}/{MOTIONS_NAME}"
    if not path.is_file():
        raise Refusal(
            f"video recipe {name} has no {MOTIONS_NAME}; add the file, or point at "
            "a recipe that is complete"
        )
    document: Any = keyed(json.loads(path.read_text()), MOTIONS_KEYS, where)
    declared = document["motions_version"]
    if declared != MOTIONS_VERSION:
        raise Refusal(
            f"{where}: declares motions version {declared!r} and this build reads "
            f"version {MOTIONS_VERSION}; upgrade isekai, or point at a recipe this "
            "build reads"
        )
    motions = [
        keyed(motion, MOTION_KEYS, f"{where}: motion {number}")
        for number, motion in enumerate(document["motions"], start=1)
    ]
    return Motions(
        prefix=str(document["prefix"]),
        motions=tuple(Motion(str(m["name"]), str(m["text"])) for m in motions),
    )


def load_recipe(name: str, videos_dir: Path = VIDEOS_DIR) -> Recipe:
    """Read one recipe's manifest, refusing naming the field that is wrong.

    Every value returned is a value the manifest states. A key this build does not
    read is refused, and the allowlist runs before the missing-key check so a
    misspelling names the key the operator wrote.
    """
    directory = videos_dir / name
    manifest = directory / MANIFEST_NAME
    if not manifest.is_file():
        raise Refusal(
            f"video recipe {name} has no {MANIFEST_NAME}; the recipes this build "
            f"carries are {', '.join(tracked_recipes(videos_dir)) or '(none)'}"
        )
    document: Any = json.loads(manifest.read_text())

    if "manifest_version" not in document:
        raise Refusal(
            f"{name}/{MANIFEST_NAME} declares no manifest_version; add the field "
            "to the manifest, which declares every value and derives none"
        )
    declared = document["manifest_version"]
    if declared != MANIFEST_VERSION:
        raise Refusal(
            f"{name}/{MANIFEST_NAME}: declares manifest version {declared!r} and "
            f"this build reads version {MANIFEST_VERSION}; upgrade isekai, or "
            "point at a recipe this build reads"
        )
    unknown = [key for key in document if key not in KNOWN]
    if unknown:
        raise Refusal(
            f"{name}/{MANIFEST_NAME} declares {', '.join(sorted(unknown))}, which "
            f"this build does not read; the keys it reads are "
            f"{', '.join(KNOWN)} -- correct the spelling, or point at a recipe "
            "this build reads"
        )
    missing = [key for key in REQUIRED if key not in document]
    if missing:
        raise Refusal(
            f"{name}/{MANIFEST_NAME} declares no {', '.join(missing)}; add the "
            "field to the manifest, which declares every value and derives none"
        )
    if document["video"] != name:
        raise Refusal(
            f"{name}/{MANIFEST_NAME} calls itself {document['video']!r}; a recipe's "
            "identifier is its directory name, and the two must agree"
        )
    for key, required in (("size", REQUIRED_SIZE), ("nodes", REQUIRED_NODES)):
        absent = [value for value in required if value not in document[key]]
        if absent:
            raise Refusal(
                f"{name}/{MANIFEST_NAME}: `{key}` declares no {', '.join(absent)}; "
                "a request reads each of them, so add it to the manifest"
            )
    if not (directory / GRAPH_NAME).is_file():
        raise Refusal(
            f"{name}/ has no {GRAPH_NAME}; a recipe is {MANIFEST_NAME} and "
            f"{GRAPH_NAME}, flat in one directory -- add the file, or point at "
            "a recipe that is complete"
        )
    committed: Any = json.loads((directory / GRAPH_NAME).read_text())
    dangling = sorted(
        f"{role} -> {node}"
        for role, node in document["nodes"].items()
        if str(node) not in committed
    )
    if dangling:
        raise Refusal(
            f"{name}/{MANIFEST_NAME}: `nodes` names {', '.join(dangling)}, and "
            f"{GRAPH_NAME} carries no such node; the manifest names every node "
            "a request patches, by role, so correct the id -- under a new recipe "
            "identifier"
        )
    return Recipe(
        id=name,
        path=directory,
        size={key: int(value) for key, value in document["size"].items()},
        nodes={key: str(value) for key, value in document["nodes"].items()},
    )
