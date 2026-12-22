"""The run directory's contract: what every run file holds, and how it is read.

Each kind of file a run writes has its shape declared here once, as a
`TypedDict`, and its name and version in an `Artifact` descriptor. One `write`
and one `read` serve every kind, so a writer and its reader are checked against
the same declaration rather than each spelling the file by string key.

**A shape is a declaration for the type checker, not a check at run time.** A
`TypedDict` is a plain dict, so no byte a run writes depends on this module
beyond `write_json`'s one form.

Stdlib only, and on `python -m isekai`'s import graph.
"""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import (
    Any,
    Generic,
    Literal,
    NewType,
    NotRequired,
    TypedDict,
    TypeGuard,
    TypeVar,
)

from isekai.foundation.atomic_write import write_atomically
from isekai.foundation.refusal import Refusal

# A tag in Danbooru's spelling, `long_hair`, as WD14 emits it. The router
# accepts only this, so a space-spelled stand-in for WD14's output is a type
# error rather than a silent miss.
DanbooruTag = NewType("DanbooruTag", str)

T = TypeVar("T", bound=Mapping[str, object])


# --- the records a file carries -----------------------------------------------


class SchemaBlock(TypedDict):
    """The kind a file is, and the version of that kind's shape."""

    name: str
    version: int


class InstructionsRecord(TypedDict):
    """An instruction file a producer read: where it is, and its digest."""

    path: str
    sha256: str


class DigestRecord(TypedDict):
    """A digest with no path: a pinned file, or a text this build holds."""

    sha256: str


class VocabularyRecord(TypedDict):
    """Which vocabulary a sheet's tags were checked against."""

    name: str
    revision: str
    sha256: str


class FieldMapRecord(TypedDict):
    """Which table routed a sheet's tags into its fields."""

    name: str
    revision: int
    sha256: str


class PhotoRecord(TypedDict):
    """What the photograph's copy in a run is."""

    name: str
    sha256: str
    bytes: int
    media_type: str


class SchemaDocument(TypedDict):
    """Which flow schema a sheet was filled against."""

    name: str


class Runtime(TypedDict):
    """The versions a ComfyUI endpoint reports, and its first device's name."""

    comfyui_version: str
    python_version: str
    pytorch_version: str
    device: NotRequired[str]


class ScoredTag(TypedDict):
    """One tag WD14 emitted, and its confidence."""

    tag: DanbooruTag
    confidence: float


# --- the producers ------------------------------------------------------------


class CaptionProducer(TypedDict):
    """What read a photograph into prose, and the briefing it read.

    `artifacts` is present when the model was verified against its pinned files.
    """

    implementation: str
    models: list[str]
    pinned: bool
    briefing: InstructionsRecord
    artifacts: NotRequired[dict[str, DigestRecord]]
    options: NotRequired[dict[str, Any]]


class Wd14Producer(TypedDict):
    """The local tagger, and the digests its session was verified against."""

    implementation: str
    models: list[str]
    pinned: bool
    artifacts: dict[str, DigestRecord]
    floor: NotRequired[float]


class TagsProducer(TypedDict):
    """The hosted tagger, and the digest of the prompt it was sent.

    `artifacts` is present when the model was verified against its pinned files.
    """

    implementation: str
    models: list[str]
    pinned: bool
    prompt: DigestRecord
    artifacts: NotRequired[dict[str, DigestRecord]]
    options: NotRequired[dict[str, Any]]


# The functional form below, because `from` is a Python keyword. `from` is
# absent from a sheet no tag list filled (D31), and names a list in `photo/wd14/`.
SheetProducer = TypedDict(
    "SheetProducer",
    {
        "implementation": str,
        "models": list[str],
        "pinned": bool,
        "artifacts": dict[str, DigestRecord],
        "from": NotRequired[int],
        "floor": NotRequired[float],
    },
)


class DraftImage(TypedDict):
    """The rendered image a draft was written from: its flow, version and seed."""

    flow: str
    version: int
    seed: int


ChainProducer = TypedDict(
    "ChainProducer",
    {
        "implementation": str,
        "from": int,
        "source": str,
        "image": NotRequired[DraftImage],
    },
)


class ApprovedProducer(ChainProducer):
    """The draft's producer, and what approving it recorded."""

    edited: bool
    approved_from: int
    copied: NotRequired[bool]


# --- the kinds ----------------------------------------------------------------


class Frame(TypedDict):
    """The run's frame, written once when the run is created.

    `id` is the id it was created with; the directory's name is the run's id,
    and a rename leaves `id` as it was.
    """

    schema: SchemaBlock
    id: str
    photo: PhotoRecord


class Failure(TypedDict):
    """What a failed attempt records beyond its number, attempt and kind."""

    stage: str
    seed: NotRequired[int]
    detail: str


class ErrorRecord(Failure):
    """One failed attempt, beside where its artifact would have gone."""

    schema: SchemaBlock
    version: int
    attempt: int
    kind: str


class Caption(TypedDict):
    """A photograph, read into prose."""

    schema: SchemaBlock
    producer: CaptionProducer
    prose: str


class Wd14(TypedDict):
    """The local tagger's list, in Danbooru's spelling."""

    schema: SchemaBlock
    producer: Wd14Producer
    tags: list[ScoredTag]


class Tags(TypedDict):
    """The hosted tagger's list, exactly as it came."""

    schema: SchemaBlock
    producer: TagsProducer
    tags: list[str]


# Today's shape. Older runs hold earlier sheet shapes under the same version;
# readers use only `vocabulary` and `fields`, which every one has. A key that
# only records is `NotRequired` under its kind's version, so a file written
# before it existed still reads (D32).
class Sheet(TypedDict):
    """A tag list, routed into a flow's fields."""

    schema: SchemaBlock
    producer: SheetProducer
    schema_document: SchemaDocument
    vocabulary: VocabularyRecord
    field_map: FieldMapRecord
    fields: dict[str, list[str]]
    flow_digest: NotRequired[str]


class Renders(TypedDict):
    """How many images an approval renders, and the seeds it renders first."""

    count: int
    seeds: list[int]


# A draft or approval without `renders` reads as this: one drawn seed.
ONE_RENDER: Renders = {"count": 1, "seeds": []}

# What the sampler takes: an unsigned 64-bit integer.
SEED_BITS = 64
SEED_RANGE = range(2**SEED_BITS)


class ReviewDraft(TypedDict):
    """The operator's editable copy of a sheet."""

    schema: SchemaBlock
    producer: ChainProducer
    flow: str
    sheet: int
    vocabulary: VocabularyRecord
    fields: dict[str, list[str]]
    schema_document: NotRequired[SchemaDocument]
    field_map: NotRequired[FieldMapRecord]
    renders: NotRequired[Renders]
    model: NotRequired[str]


class ReviewApproved(TypedDict):
    """A draft the operator approved: what is rendered."""

    schema: SchemaBlock
    producer: ApprovedProducer
    flow: str
    sheet: int
    vocabulary: VocabularyRecord
    fields: dict[str, list[str]]
    schema_document: NotRequired[SchemaDocument]
    field_map: NotRequired[FieldMapRecord]
    renders: NotRequired[Renders]
    model: NotRequired[str]


class Prompt(TypedDict):
    """The prompt assembled from an approved sheet."""

    schema: SchemaBlock
    producer: ChainProducer
    flow: str
    positive: str
    negative: str
    edited: bool
    flow_digest: NotRequired[str]
    sheet: NotRequired[int]


class Render(TypedDict):
    """The sidecar beside one rendered image.

    `sheet` is the sheet the approval was made from; an older sidecar carries
    `sheet_version`, the approval's number, instead. `image` is absent when no
    render session named one. `seeds_from` names the flow whose seeds were taken.
    `duration` is the seconds from submission to the image's arrival. `model` is
    the id of the choice applied; a render older than choices names none.
    """

    schema: SchemaBlock
    producer: ChainProducer
    flow: str
    seed: int
    sheet_version: NotRequired[int]
    graph_sha256: str
    flow_graph_sha256: str
    edited: bool
    flow_digest: NotRequired[str]
    model: NotRequired[str]
    sheet: NotRequired[int]
    image: NotRequired[str]
    pinned: NotRequired[bool]
    runtime: NotRequired[Runtime]
    duration: NotRequired[float]
    seeds_from: NotRequired[str]


class CropRecord(TypedDict):
    """The box an edit samples: `box` as left, top, right, bottom in the source.

    `size` is the sampling size, width then height. `widened` and `grown` say
    whether a guard moved the box.
    """

    box: list[int]
    size: list[int]
    widened: bool
    grown: bool


class EditRecord(TypedDict):
    """The record beside an edit's image, written when the edit is requested.

    `source` is the file of the same group the edit was made from, `dials` every
    dial as it ran and `overridden` the names a request changed. A sampling
    completes the record with the graph it submitted, the runtime it ran on and
    the seconds it took, before the image is written.
    """

    schema: SchemaBlock
    edit: str
    edit_digest: str
    source: str
    source_sha256: str
    composite_sha256: str
    seed: int
    dials: dict[str, Any]
    overridden: list[str]
    crop: CropRecord
    graph_sha256: NotRequired[str]
    runtime: NotRequired[Runtime]
    duration: NotRequired[float]


# Where a video stands: waiting for a session, finished by one, or failed in one.
VideoOutcome = Literal["queued", "made", "failed"]


class VideoRecord(TypedDict):
    """The record beside a video's clip, written when the video is requested.

    `source` is the image of the same group the video is made from and `size` the
    video's width and height. `outcome` says where it stands and `at` when that was
    set, as `2026-12-16T09:12:00Z`; a video whose clip is gone is still `made`.
    `seconds` is the length asked for, and a record that holds none reads as 5. A
    session adds the reason it failed, or the graph it submitted, the runtime it ran
    on and the seconds it took.
    """

    schema: SchemaBlock
    recipe: str
    recipe_digest: str
    source: str
    source_sha256: str
    size: list[int]
    prompt: str
    motion: str | None
    edited: bool
    seed: int
    outcome: VideoOutcome
    at: str
    seconds: NotRequired[int]
    reason: NotRequired[str]
    graph_sha256: NotRequired[str]
    runtime: NotRequired[Runtime]
    duration: NotRequired[float]


class OutlineValues(TypedDict):
    """The outline a bake read: its points and the tone its ink was extracted with."""

    points: list[list[float]]
    white: float
    neutral: bool
    depth: float


class PlacementValues(TypedDict):
    """What a bake placed: every field of the placement record the bake itself knows.

    `stage1` is a copy of the tattoo's pairs with the photograph the bake used, None
    when it used none; a pair is `[[ax, ay], [bx, by]]`, the tattoo's point first for
    stage 1 and the direct stage. `pairs` are the stage's own.
    """

    tattoo: str
    kind: str
    cut_from: str | None
    mode: str
    outline: OutlineValues
    stage1: list[list[list[float]]] | None
    pairs: list[list[list[float]]]
    limb: list[list[float]] | None
    exclusions: list[list[list[float]]]


class PlacementRecord(PlacementValues):
    """The record beside an edit's record for a tattoo placed by clicks.

    `places_on` is the number of the edit the bake is placed on, None for the render.
    """

    schema: SchemaBlock
    places_on: int | None


class SessionImage(TypedDict):
    """One image a render session landed: its run's digest, flow, approval and seed.

    The seed is a string, as the session's line carries it: a 64-bit seed is past
    what a page's number holds.
    """

    digest: str
    flow: str
    version: int
    seed: str


class SessionPlan(TypedDict):
    """The images a render session plans for one run, by its digest, in one flow."""

    digest: str
    flow: str
    images: int


class SessionRecord(TypedDict):
    """A render session, `<collection>/sessions/<id>.json`, kept current to its end.

    A collection's file beside its log, not a run's. `asked` is the images per flow and
    `planned` per run and flow; a record written before `planned` reads as no plan.
    `collections` names the session's other collections, each holding a record of
    this id; a session of one collection has none. `collection_order` names every
    collection in traversal order, including this record's own; older records
    without it retain their scan order. `steps` are the pod's and the
    teardown's states. `outcome` is `running` until the session ends `done`,
    `stopped` or `failed`, with `message`. No price.
    """

    schema: SchemaBlock
    id: str
    started: str
    ended: str | None
    limit: int
    asked: dict[str, int]
    planned: NotRequired[list[SessionPlan]]
    collections: NotRequired[list[str]]
    collection_order: NotRequired[list[str]]
    steps: dict[str, str]
    images: list[SessionImage]
    outcome: str
    message: str | None


# --- the descriptors ----------------------------------------------------------


@dataclass(frozen=True)
class Artifact(Generic[T]):
    """One kind of run file: its name, and the version of its shape.

    e.g. `CAPTION_FILE.schema` -> `{"name": "caption", "version": 1}`
    """

    name: str
    version: int

    @property
    def schema(self) -> SchemaBlock:
        """Return the block a file of this kind opens with."""
        return {"name": self.name, "version": self.version}


RUN_FILE: Artifact[Frame] = Artifact("run", 1)
ERROR_FILE: Artifact[ErrorRecord] = Artifact("error", 1)
CAPTION_FILE: Artifact[Caption] = Artifact("caption", 1)
WD14_FILE: Artifact[Wd14] = Artifact("wd14", 1)
TAGS_FILE: Artifact[Tags] = Artifact("tags", 1)
SHEET_FILE: Artifact[Sheet] = Artifact("sheet", 1)
DRAFT_FILE: Artifact[ReviewDraft] = Artifact("review", 1)
# A draft and its approval are one kind at two stages, so they share a version.
APPROVED_FILE: Artifact[ReviewApproved] = Artifact("review", DRAFT_FILE.version)
PROMPT_FILE: Artifact[Prompt] = Artifact("prompt", 1)
RENDER_FILE: Artifact[Render] = Artifact("render", 1)
# A render's sidecar is `<seed>` and this; its image is `<seed>` and the flow's suffix.
SIDECAR = ".render.json"
EDIT_FILE: Artifact[EditRecord] = Artifact("edit", 1)
PLACEMENT_FILE: Artifact[PlacementRecord] = Artifact("placement", 1)
SESSION_FILE: Artifact[SessionRecord] = Artifact("session", 1)
VIDEO_FILE: Artifact[VideoRecord] = Artifact("video", 1)
# A collection's session records, beside its log; each is named by its session's id.
SESSIONS = "sessions"
# A collection's video session records, in a session record's form, beside its log.
VIDEO_SESSIONS = "video-sessions"
# A session's id is a start in UTC; `session_id` writes it and this reads it.
SESSION_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z")


def session_id(moment: datetime) -> str:
    """Return the id a session started at `moment` takes, e.g. 20261024T091200Z."""
    return moment.strftime("%Y%m%dT%H%M%SZ")


# The version this build reads of each kind, by name: for a reader that learns
# the kind from the file rather than being told it, as `show` does.
# Every descriptor above, so a new kind cannot be left out by hand.
VERSIONS: Mapping[str, int] = {
    kind.name: kind.version
    for kind in list(globals().values())
    if isinstance(kind, Artifact)
}


# --- reading and writing ------------------------------------------------------


def write_json(path: Path, payload: Mapping[str, Any]) -> None:
    """Write `payload` as the one JSON form every artifact in a run is written in."""
    write_atomically(path, (json.dumps(payload, indent=2) + "\n").encode())


def write(path: Path, kind: Artifact[T], artifact: T) -> None:
    """Write one whole file of `kind`; the dict's key order is the file's.

    The caller annotates the dict with the kind's shape, `frame: Frame = {...}`.
    `ty` solves `T` from a bare literal as well as from `kind`, and then checks
    nothing; an annotated one is checked key by key.
    """
    write_json(path, artifact)


def create(path: Path, kind: Artifact[T], body: T, *, make_parent: bool = True) -> None:
    """Publish one complete file of `kind`, refusing an already occupied path."""
    text = json.dumps(body, indent=2) + "\n"
    write_atomically(path, text.encode(), exclusive=True, make_parent=make_parent)


def replace(path: Path, kind: Artifact[T], body: T) -> None:
    """Write `body` whole over the file of `kind` at `path`, as often as it changes.

    Every run file is written once but a session record, which is kept current, and a
    video's record, rewritten when its outcome is set. Each write replaces the file
    atomically, so a reader never sees half of one.
    """
    write_json(path, body)


def read(path: Path, kind: Artifact[T], *, remedy: str | None = None) -> T:
    """Parse a file of `kind`, refusing another kind or a version this build lacks.

    A best-effort parse of a file this build does not know produces fields that
    look fine and mean nothing, so the declared kind, then the version, is
    checked before any other key is touched. A file that cannot be read, or is
    not a JSON object with an object `schema`, is refused by name, never raised.
    `remedy` replaces the default for a file no stage writes.
    """
    # A rerun is a no-op while the file exists, so the remedy deletes it first.
    remedy = remedy or f"delete {path}, then run the stage that wrote it again"
    try:
        text = path.read_text()
        parsed: Any = json.loads(text)
    except OSError as unreadable:
        raise Refusal(
            f"{path.name}: cannot be read ({unreadable.strerror}); {remedy}"
        ) from unreadable
    except ValueError as unreadable:
        raise Refusal(
            f"{path.name}: is not valid JSON ({unreadable}); {remedy}"
        ) from unreadable
    if not isinstance(parsed, dict):
        raise Refusal(f"{path.name}: is not a JSON object; {remedy}")
    schema = parsed.get("schema", {})
    if not isinstance(schema, dict):
        raise Refusal(f"{path.name}: its schema block is not an object; {remedy}")
    # A kind is not a newer build's, so this refusal offers no upgrade.
    named = schema.get("name")
    if named != kind.name:
        declares = "no kind" if named is None else f"kind {named!r}"
        raise Refusal(
            f"{path.name}: declares {declares} and this build reads it as "
            f"{kind.name!r}; {remedy}"
        )
    declared = schema.get("version")
    if declared != kind.version:
        raise Refusal(
            f"{path.name}: declares schema version {declared!r} and this build "
            f"reads version {kind.version}; upgrade isekai to a build that "
            f"declares version {declared!r}, or {remedy}"
        )
    return parsed


# What a refusal calls a value of each shape `require` checks.
_NOUNS: Mapping[type, str] = {int: "number", bool: "flag", dict: "object", list: "list"}


def require(
    path: Path, body: Mapping[str, object], key: str, shape: type, remedy: str
) -> None:
    """Refuse by name when `body[key]` is missing or not a `shape`.

    A hand-edited file can lose any key, and `read` checks only the kind and the
    version. Only the outer shape is checked; what is inside is the file's word,
    as in `read`.
    e.g. no `sheet` -> "001.draft.json: records no `sheet` number; <remedy>"
    """
    if not isinstance(body.get(key), shape):
        noun = _NOUNS.get(shape, "value")
        raise Refusal(f"{path.name}: records no `{key}` {noun}; {remedy}")


def renders_of(path: Path, body: Mapping[str, object], remedy: str) -> Renders:
    """Return a draft's or approval's `renders`, refusing a value no render takes.

    An absent block is one drawn seed, as every review before it rendered. The
    count may not fall below the seeds it lists, a seed is the sampler's, and a
    seed listed twice would render one image twice.
    e.g. `{"count": 1, "seeds": [1, 2]}` -> "…: its renders count 1 is below …"
    """
    held = body.get("renders")
    if held is None:
        return {"count": ONE_RENDER["count"], "seeds": list(ONE_RENDER["seeds"])}
    if not isinstance(held, dict):
        raise Refusal(f"{path.name}: its `renders` is not an object; {remedy}")
    count, seeds = held.get("count"), held.get("seeds", [])
    if not _whole(count):
        raise Refusal(
            f"{path.name}: its renders count {count!r} is not a number; {remedy}"
        )
    if not isinstance(seeds, list):
        raise Refusal(f"{path.name}: its renders seeds is not a list; {remedy}")
    listed: list[int] = []
    for seed in seeds:
        if not _whole(seed) or seed not in SEED_RANGE:
            raise Refusal(
                f"{path.name}: its renders seed {seed!r} is outside 0 to "
                f"{SEED_RANGE.stop - 1}, the range a render accepts; {remedy}"
            )
        if seed in listed:
            raise Refusal(
                f"{path.name}: its renders seed {seed} is listed twice; {remedy}"
            )
        listed.append(seed)
    if count < 1:
        raise Refusal(
            f"{path.name}: its renders count {count} renders nothing; {remedy}"
        )
    if count < len(listed):
        raise Refusal(
            f"{path.name}: its renders count {count} is below the {len(listed)} "
            f"seeds it lists; {remedy}"
        )
    return {"count": count, "seeds": listed}


def _whole(value: object) -> TypeGuard[int]:
    """Return whether `value` is an int that is not a flag."""
    return isinstance(value, int) and not isinstance(value, bool)
