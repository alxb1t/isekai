"""A video: its request beside the render it is made from, and its making in a session.

A request takes a render or an edit's image and a whole prompt, and writes one queued
record, free and local, under the recipe it names, else the one holding its motion,
else `RECIPE`. **Everything that can refuse is checked before anything is
written**, since each refusal would otherwise waste a paid clip. A failed video is
queued again only when a person asks (D21).

A record takes the next number of its render's seed, and a number a concurrent request
took is chosen again, the repeat and the image checked anew each time.

A session samples a queued video on the endpoint, a segment at a time, keeps each pod's
clip as a raw file before anything reads it, then joins and finishes them here and
deletes the raw files (D78).

An offer is what a person sees before a request: each motion's prompt, composed from
the still's approved sheet with no model call, and its recipe, the clip's shape and a
seed. It writes nothing.

Stdlib only at module scope: numpy and Pillow are imported inside the functions.
"""

import io
import random
import re
import shlex
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, get_args

from isekai.boundary.comfy import ComfyTransport, submit_and_wait
from isekai.boundary.ffmpeg import Codec, UnfinishableClip
from isekai.foundation.artifacts import (
    SEED_BITS,
    VIDEO_FILE,
    Runtime,
    VideoOutcome,
    VideoRecord,
    create,
    read,
    replace,
    require,
)
from isekai.foundation.atomic_write import write_atomically
from isekai.foundation.discard import discard_remedy
from isekai.foundation.flow import Workflow, graph_digest
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    EDIT_STEM,
    VIDEO_CLIP,
    VIDEO_RAW,
    VIDEO_RECORD,
    Run,
    command,
    digest_of,
    edit_at,
    next_video,
    numbered_videos,
    render_groups,
    rendered_at,
    runs_in,
    segment_file,
    video_at,
    video_file,
    video_numbers,
    video_segments,
)
from isekai.foundation.video import Motions, Recipe, load_motions, load_recipe
from isekai.shared.finish import FADE, join
from isekai.shared.finish import finish as finished_frames
from isekai.shared.image import dimensions_or_refuse, strip_metadata, upright_image

if TYPE_CHECKING:
    import numpy as np

# The recipe a request takes when neither `recipe` nor its motion names another.
RECIPE = "loop-wan"
ONE_WAY = "oneway-wan"
# The recipes a request can take, in the offer's order.
RECIPES = (RECIPE, ONE_WAY)

# The seconds a video's graph may run before the endpoint is taken to have failed it.
VIDEO_DEADLINE = 1800.0
# The frames a second a finished video plays at.
FPS = 32
# The seconds a video runs when none is asked for, the fewest and the most it may
# run, the most a loop may run, and the longest one segment of a chain runs.
SECONDS = 5
LEAST = 2
MOST = 10
LOOP_MOST = 5
SEGMENT = 5
# The frames a second a pass samples, which RIFE doubles to `FPS`.
SAMPLED = FPS // 2
# The fewest frames a clip is finished from, one past what a loop's fade takes. A
# one-way clip is held to it too: a shorter one is broken either way.
FEWEST = FADE + 1

# A subject of more than one: its noun, what each count tag of it names, and the
# tags of which one says there are several.
_SEVERAL = (
    ("women", "girl", ("2girls", "multiple girls")),
    ("men", "boy", ("2boys", "multiple boys")),
)
# A motion's pronoun token, `{Her}`, or its verb's two forms, `{breathes|breathe}`.
_TOKEN = re.compile(r"\{([^{}]+)\}")
# The keys a record holds whatever its outcome, each of its shape.
_HELD = {"source": str, "prompt": str, "edited": bool, "seed": int, "size": list}


@dataclass(frozen=True)
class Video:
    """One video of a run's render group, named by its seed and number."""

    run: Run
    flow: str
    group: Path
    seed: int
    k: int

    @property
    def clip(self) -> Path:
        """Return the finished video's path, the one a person names the video by."""
        return video_file(self.group, self.seed, self.k, VIDEO_CLIP)

    @property
    def raw(self) -> Path:
        """Return the path of the pod's clip, kept until the video is finished."""
        return video_file(self.group, self.seed, self.k, VIDEO_RAW)

    def raws(self, body: VideoRecord) -> list[Path]:
        """Return the pod's clips `body`'s seconds call for, one per segment (D4).

        e.g. 5 s -> [42.video-1.raw.mp4]; 10 s -> [….raw-1.mp4, ….raw-2.mp4]
        """
        segments = segments_of(seconds_of(body))
        if segments == 1:
            return [self.raw]
        return [
            segment_file(self.group, self.seed, self.k, n)
            for n in range(1, segments + 1)
        ]

    @property
    def record(self) -> Path:
        """Return the path of the video's record."""
        return video_file(self.group, self.seed, self.k, VIDEO_RECORD)

    def read(self) -> VideoRecord:
        """Return the video's record; one that cannot be read is refused."""
        remedy = discard_remedy(self.clip)
        body = read(self.record, VIDEO_FILE, remedy=remedy)
        seconds_of(body, remedy)
        return body


def videos_of(runs: Path) -> list[Video]:
    """Return every video of every run under `runs`, from listings alone.

    By run, flow, group, seed and number; a video holding any one file is found.
    e.g. <run>/f/outputs/001/{42.video-2.json, 7.video-1.raw.mp4} -> [7·1, 42·2]
    """
    return [
        Video(run, flow, group, seed, k)
        for run in runs_in(runs)
        for flow in run.flows
        for group in render_groups(run, flow)
        for seed, k in numbered_videos(group)
    ]


def whole_record(group: Path, seed: int, k: int) -> VideoRecord:
    """Return video `k` of `seed`'s record, refusing one that cannot be read whole.

    e.g. a record with no `source` -> "42.video-1.json: records no `source` ..."
    """
    record = video_file(group, seed, k, VIDEO_RECORD)
    clip = video_file(group, seed, k, VIDEO_CLIP)
    # A pod's clip alone is no video's path, so `discard` cannot take it.
    if record.is_file() or clip.is_file():
        remedy = discard_remedy(clip)
    else:
        raw = video_file(group, seed, k, VIDEO_RAW)
        held = [*([raw] if raw.is_file() else []), *video_segments(group, seed, k)]
        named = " ".join(shlex.quote(str(path)) for path in held or [raw])
        remedy = f"delete {named}"
    body = read(record, VIDEO_FILE, remedy=remedy)
    for key, shape in _HELD.items():
        require(record, body, key, shape, remedy)
    require(record, body, "at", str, remedy)
    if body.get("outcome") not in get_args(VideoOutcome):
        raise Refusal(f"{record.name}: records no `outcome` it can have; {remedy}")
    seconds_of(body, remedy)
    return body


def source_of(video: Video, body: VideoRecord) -> Path:
    """Return the image `video` is made from, refusing one gone or changed since.

    The record names a file of the video's own group; any other name is refused, as
    the source is uploaded to a rented machine.
    e.g. a record whose source is 42.edit-1.png -> outputs/001/42.edit-1.png
    """
    name = body["source"]
    discarding = command("discard", shlex.quote(str(video.clip.absolute())))
    if name in ("", ".", "..") or "/" in name or "\\" in name:
        raise Refusal(
            f"{video.record}: names its source {name!r}, which is not one plain "
            f"filename of its group; run `{discarding}`, then request it anew"
        )
    source = video.group / name
    if source.is_symlink() or not source.is_file():
        raise Refusal(
            f"{video.clip.name}: its source {name} is gone; run `{discarding}`, then "
            "request a video of an image on disk"
        )
    if digest_of(source.read_bytes()) != body["source_sha256"]:
        raise Refusal(
            f"{video.clip.name}: its source {name} has changed since the video was "
            f"requested; run `{discarding}`, then request it anew"
        )
    return source


def seconds_of(body: VideoRecord, remedy: str = "discard the video") -> int:
    """Return the seconds a record's video runs, `SECONDS` for a record holding none.

    A value that is no whole number from `LEAST` to `MOST` is refused, with `remedy`.
    e.g. a record with no `seconds` -> 5; "seconds": 0 -> refused
    """
    seconds = body.get("seconds", SECONDS)
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        held = False
    else:
        held = LEAST <= seconds <= MOST
    if not held:
        raise Refusal(
            f"the record holds {seconds!r} seconds, which is no whole number from "
            f"{LEAST} to {MOST}; {remedy}"
        )
    return seconds


def segments_of(seconds: int) -> int:
    """Return the passes a video of `seconds` is made in, each of at most `SEGMENT`.

    e.g. 5 -> 1; 6 -> 2
    """
    return -(-seconds // SEGMENT)


def pass_frames(seconds: int) -> int:
    """Return the frames each pass of a video of `seconds` samples, an equal split.

    e.g. 3 -> 48; 7 -> 56
    """
    return SAMPLED * seconds // segments_of(seconds)


@dataclass(frozen=True)
class Sampled:
    """What the endpoint gave a video: the clip, the graph's digest, the seconds."""

    clip: bytes
    graph_sha256: str
    duration: float


def _patched(
    recipe: Recipe, body: VideoRecord, still: str, prefix: str, segment: int
) -> Workflow:
    """Return the recipe's graph with the still, size, length, prompt and seed set.

    A later segment keeps one frame more, its start, which the join drops (D3).
    e.g. 5 s, segment 1 -> loop 81, kept 160, a ring's unseamed 80
    """
    graph = recipe.graph()
    width, height = body["size"]
    frames = pass_frames(seconds_of(body))

    def patch(role: str, **inputs: object) -> None:
        graph[recipe.node(role)]["inputs"].update(inputs)

    patch("still", image=still)
    patch("half", width=width, height=height)
    patch("loop", width=width, height=height, length=frames + 1)
    patch("kept", length=2 * frames + (1 if segment > 1 else 0))
    if "unseamed" in recipe.nodes:
        patch("unseamed", length=frames)
    patch("positive", text=body["prompt"])
    patch("sample_high", noise_seed=body["seed"])
    patch("sample_low", noise_seed=body["seed"])
    patch("save", filename_prefix=prefix)
    return graph


def last_frame(clip: Path, codec: Codec, size: Sequence[int]) -> bytes:
    """Return the last frame of `clip`, read through `codec`, as PNG bytes in memory.

    e.g. 42.video-1.raw-1.mp4 at 416x608 -> its 160th frame, a 416x608 PNG
    """
    from PIL import Image

    width, height = size
    held = io.BytesIO()
    Image.fromarray(_frames(clip, codec, width, height)[-1]).save(held, format="PNG")
    return held.getvalue()


def _frames(clip: Path, codec: Codec, width: int, height: int) -> "np.ndarray":
    """Return `clip`'s frames read through `codec`, `(count, height, width, 3)`."""
    import numpy as np

    data = codec.read(clip, width, height)
    return np.frombuffer(data, np.uint8).reshape(-1, height, width, 3)


def sample(
    client: ComfyTransport,
    video: Video,
    body: VideoRecord,
    *,
    segment: int = 1,
    start: bytes | None = None,
    poll: float = 1.0,
    deadline: float = VIDEO_DEADLINE,
    clock: Callable[[], float] = time.monotonic,
) -> Sampled:
    """Run `video`'s graph for `segment` on `client`; return its clip, writing nothing.

    The start is uploaded as the still, else the source with its metadata stripped,
    and the recipe's graph patched with it, the size, the length, the prompt, the seed
    and the output's name alone (D4).
    e.g. 42.video-1, queued -> the clip's bytes, the graph's digest and 231.4 s
    """
    stem = video.clip.stem
    if start is None:
        source = source_of(video, body)
        stored = client.upload_image(f"{stem}{source.suffix}", strip_metadata(source))
    else:
        stored = client.upload_image(f"{stem}.start-{segment}.png", start)
    graph = _patched(load_recipe(body["recipe"]), body, stored, stem, segment)
    started = clock()
    clip = submit_and_wait(client, graph, poll, deadline)
    return Sampled(clip, graph_digest(graph), round(clock() - started, 1))


def keep(
    video: Video,
    body: VideoRecord,
    sampled: Sampled,
    runtime: Runtime,
    *,
    segment: int = 1,
) -> VideoRecord:
    """Write the pod's clip as `segment`'s raw file, then record what shaped it.

    The raw file is written whole or not at all, so no session finds half a clip; the
    video stays queued until it is finished. A later segment adds its seconds to the
    record's `duration`. Return the record as written.
    """
    write_atomically(video.raws(body)[segment - 1], sampled.clip, make_parent=False)
    before = body.get("duration", 0.0) if segment > 1 else 0.0
    kept: VideoRecord = {
        **body,
        "graph_sha256": sampled.graph_sha256,
        "runtime": runtime,
        "duration": round(before + sampled.duration, 1),
    }
    replace(video.record, VIDEO_FILE, kept)
    return kept


def finish(video: Video, body: VideoRecord, codec: Codec, *, now: datetime) -> Path:
    """Finish `video`'s raw clips into its video, record it made, and delete the raws.

    A chain's clips are joined first (D5). The frames take the colours of the source
    scaled to the clip's size by lanczos, and the clip is closed into a loop unless the
    record's recipe is `ONE_WAY`. A clip of fewer than `FEWEST` frames is refused, and
    a refusal leaves the raw files and the record as they were.
    e.g. 42.video-1.raw.mp4 -> 42.video-1.mp4, the record `made`
    """
    import numpy as np
    from PIL import Image

    width, height = body["size"]
    raws = video.raws(body)
    frames = join([_frames(raw, codec, width, height) for raw in raws])
    if len(frames) < FEWEST:
        names = ", ".join(raw.name for raw in raws)
        raise UnfinishableClip(
            f"{names} holds {len(frames)} frames, and a video is finished "
            f"from at least {FEWEST}; delete it, and a session renders the video again"
        )
    scaled = upright_image(source_of(video, body)).resize(
        (width, height), Image.Resampling.LANCZOS
    )
    still = np.asarray(scaled, dtype=np.uint8)
    done = finished_frames(frames, still, loop=body["recipe"] != ONE_WAY)
    codec.write(video.clip, done.tobytes(), width, height, FPS)
    made: VideoRecord = {**body, "outcome": "made", "at": _stamp(now)}
    replace(video.record, VIDEO_FILE, made)
    for raw in raws:
        raw.unlink()
    return video.clip


def fail(video: Video, body: VideoRecord, reason: str, *, now: datetime) -> None:
    """Record `video` failed for `reason`; it waits until a person queues it again."""
    failed: VideoRecord = {**body, "outcome": "failed", "at": _stamp(now)}
    failed["reason"] = reason
    replace(video.record, VIDEO_FILE, failed)


@dataclass(frozen=True)
class Queued:
    """What a request wrote: its record, its number and its sampling seed."""

    record: Path
    number: int
    seed: int


def publish(group: Path, seed: int, record: VideoRecord) -> tuple[int, Path]:
    """Create `record` as the next free video of `seed`; return its number and path.

    Before each try, a video already holding the record's image, prompt and seed is
    refused, as is an image deleted meanwhile; no directory is made. An image gone
    once the record is linked is refused too, and the record unlinked.
    e.g. 42.video-1.json taken since it was chosen -> (2, 42.video-2.json)
    """
    image = group / record["source"]
    gone = f"{image.name} is gone, so no video was requested; give an image on disk"
    body: VideoRecord = record
    while True:
        # The number first: a rival that lands after the checks holds this one.
        number = next_video(group, seed)
        path = video_file(group, seed, number, VIDEO_RECORD)
        _refuse_repeat(image, seed, record["prompt"], record["seed"])
        if not image.is_file():
            raise Refusal(gone)
        try:
            create(path, VIDEO_FILE, body, make_parent=False)
        except FileExistsError:
            continue
        except FileNotFoundError as deleted:
            raise Refusal(gone) from deleted
        # A delete may land between the check and the link, and takes the image first.
        if not image.is_file():
            path.unlink(missing_ok=True)
            raise Refusal(gone)
        return number, path


def request(
    image: Path,
    prompt: str,
    *,
    motion: str | None,
    edited: bool,
    seed: int | None,
    rng: random.Random,
    now: datetime,
    recipe: str | None = None,
    seconds: int = SECONDS,
) -> Queued:
    """Write the queued record of a video of `image`, a render or an edit's image.

    The recipe is `recipe`, else the one holding `motion`, else `RECIPE`. The sampling
    seed is `seed`, else drawn from `rng` as a render's is. A blank prompt, a motion
    another recipe than `recipe` holds, seconds outside `LEAST` to `MOST` or past
    `LOOP_MOST` for a loop, an edit with no image, a size no video takes and a video
    already holding this image, prompt and seed are refused, and nothing is written.
    e.g. outputs/001/42.edit-1.png -> outputs/001/42.video-1.json
    """
    if not prompt.strip():
        raise Refusal("the prompt is empty; give the video's prompt with `--prompt`")
    chosen = load_recipe(_recipe_for(motion, recipe))
    _refuse_seconds(seconds, chosen.id)
    render_seed = _seed_of(image)
    image = image.absolute()
    size = _size(image, chosen)
    sampling_seed = rng.getrandbits(SEED_BITS) if seed is None else seed
    record: VideoRecord = {
        "schema": VIDEO_FILE.schema,
        "recipe": chosen.id,
        "recipe_digest": chosen.digest,
        "source": image.name,
        "source_sha256": digest_of(image.read_bytes()),
        "size": size,
        "prompt": prompt,
        "motion": motion,
        "edited": edited,
        "seed": sampling_seed,
        "outcome": "queued",
        "at": _stamp(now),
        "seconds": seconds,
    }
    number, path = publish(image.parent, render_seed, record)
    return Queued(path, number, sampling_seed)


def again(video: Path, *, now: datetime) -> Path:
    """Queue the failed video at `video` again, and return its record's path.

    Its number, prompt and seed stay; its reason and what its run recorded go, save
    the `duration` of a chain's kept segments, which the rest add to. A
    video in any other state, or of a recipe changed since its request, is refused,
    its record unchanged.
    e.g. outputs/001/42.video-1.mp4 -> outputs/001/42.video-1.json, queued
    """
    ref = video_at(video)
    path = video.absolute().with_suffix(VIDEO_RECORD)
    body = read(path, VIDEO_FILE, remedy=discard_remedy(video))
    discarding = command("discard", shlex.quote(str(video.absolute())))
    if body["outcome"] != "failed":
        raise Refusal(
            f"the video is {body['outcome']}, not failed, and --again takes a failed "
            f"video alone; to request it anew, run `{discarding}` first"
        )
    if body["recipe_digest"] != load_recipe(body["recipe"]).digest:
        raise Refusal(
            f"the recipe {body['recipe']} has changed since this video was requested; "
            f"run `{discarding}`, then request it anew"
        )
    queued: VideoRecord = {**body, "outcome": "queued", "at": _stamp(now)}
    queued.pop("reason", None)
    queued.pop("graph_sha256", None)
    queued.pop("runtime", None)
    # A chain's kept segments were paid for: their seconds stay for the rest to join.
    if not video_segments(path.parent, ref.seed, ref.k):
        queued.pop("duration", None)
    replace(path, VIDEO_FILE, queued)
    return path


@dataclass(frozen=True)
class Offer:
    """What a request can take: each motion's prompt and recipe, the clip, a seed."""

    prompts: dict[str, str]
    recipes: dict[str, str]
    size: list[int]
    fps: int
    seconds: int
    least: int
    most: int
    loop_most: int
    seed: int


def offer(
    image: Path, fields: Mapping[str, Sequence[str]], rng: random.Random
) -> Offer:
    """Return the offer for a video of `image`, whose approved sheet holds `fields`.

    The prompts are by motion name, each recipe's of `RECIPES` in turn, and `recipes`
    names each motion's recipe. The seed is drawn from `rng` as a request draws one.
    An image of a size no video takes is refused, and nothing is written.
    e.g. "breathing" -> its prompt, recipes["breathing"] == "loop-wan"
    """
    prompts: dict[str, str] = {}
    recipes: dict[str, str] = {}
    for name in RECIPES:
        composed = compose(fields, load_motions(name))
        prompts.update(composed)
        recipes.update(dict.fromkeys(composed, name))
    return Offer(
        prompts=prompts,
        recipes=recipes,
        size=_size(image, load_recipe(RECIPE)),
        fps=FPS,
        seconds=SECONDS,
        least=LEAST,
        most=MOST,
        loop_most=LOOP_MOST,
        seed=rng.getrandbits(SEED_BITS),
    )


def compose(fields: Mapping[str, Sequence[str]], motions: Motions) -> dict[str, str]:
    """Return each motion's prompt for a still whose sheet holds `fields`, by name.

    e.g. count 1girl, motion "{She} {stays|stay} still."
    -> "<prefix> A woman. She stays still."
    """
    _, pronouns = _subject(fields.get("count", ()))
    opening = f"{motions.prefix} {sentence(fields)}"
    return {
        motion.name: f"{opening} {_voiced(motion.text, pronouns)}"
        for motion in motions.motions
    }


def sentence(fields: Mapping[str, Sequence[str]]) -> str:
    """Return one sentence saying what a still holds, from its sheet's `fields`.

    e.g. count 1girl, clothes dress, background dark background
    -> "A woman, in a dress, on a dark background."
    """
    subject, _ = _subject(fields.get("count", ()))
    framing = ", ".join(fields.get("framing", ()))
    said = f"{framing} of {subject}" if framing else subject

    hair = [*fields.get("hair_silhouette", ()), *fields.get("hair_colour", ())]
    adjectives, others = _split(hair, "hair")
    if adjectives:
        said += f" with {' '.join([*adjectives, 'hair'])}"
        said += "".join(f", {tag}" for tag in others)
    elif others:
        said += f" with {', '.join(others)}"

    if clothes := [_with_article(tag) for tag in fields.get("clothes", ())]:
        said += f", in {_listed(clothes)}"
    said += "".join(f", {tag}" for tag in fields.get("pose", ()))

    adjectives, others = _split(fields.get("background", ()), "background")
    if adjectives:
        said += f", on a {' '.join([*adjectives, 'background'])}"
    said += "".join(f", {tag}" for tag in others)
    return f"{said[0].upper()}{said[1:]}."


def _subject(count: Sequence[str]) -> tuple[str, tuple[str, str]]:
    """Return who a `count` field holds, with the subject and possessive pronouns.

    e.g. ["1boy", "solo"] -> ("a man", ("he", "his"))
    """
    held = [tag for tag in count if tag != "solo"]
    if held == ["1girl"]:
        return "a woman", ("she", "her")
    if held == ["1boy"]:
        return "a man", ("he", "his")
    for noun, kind, several in _SEVERAL:
        if set(held) & set(several) and all(
            tag.removesuffix("s").endswith(kind) for tag in held
        ):
            return noun, ("they", "their")
    return "a person", ("they", "their")


def _voiced(text: str, pronouns: tuple[str, str]) -> str:
    """Return a motion's `text` with each token written for these pronouns.

    e.g. "{She} {tilts|tilt} {her} head", ("he", "his") -> "He tilts his head"
    """
    subject, possessive = pronouns

    def written(token: re.Match[str]) -> str:
        word = token[1]
        if "|" in word:
            singular, plural = word.split("|", 1)
            return plural if subject == "they" else singular
        chosen = {"she": subject, "her": possessive}[word.lower()]
        return chosen.capitalize() if word[0].isupper() else chosen

    return _TOKEN.sub(written, text)


def _split(tags: Sequence[str], noun: str) -> tuple[list[str], list[str]]:
    """Return the adjectives of `noun` among `tags`, and the tags that are none.

    e.g. ["long hair", "ponytail"], "hair" -> (["long"], ["ponytail"])
    """
    end = f" {noun}"
    return (
        [tag.removesuffix(end) for tag in tags if tag.endswith(end)],
        [tag for tag in tags if not tag.endswith(end)],
    )


def _with_article(tag: str) -> str:
    """Return a garment with its article, a plural with none.

    e.g. "apron" -> "an apron"; "jeans" -> "jeans"; "dress" -> "a dress"
    """
    if tag.endswith("s") and not tag.endswith("ss"):
        return tag
    # "uniform" and "one-piece swimsuit" open with a consonant's sound.
    vowel = tag.startswith(tuple("aeiou")) and not tag.startswith(("uni", "one"))
    return f"{'an' if vowel else 'a'} {tag}"


def _listed(words: Sequence[str]) -> str:
    """Return `words` as a sentence lists them, e.g. "x, y and z"."""
    *before, last = words
    return f"{', '.join(before)} and {last}" if before else last


def _stamp(moment: datetime) -> str:
    """Return `moment` as a record states a time.

    e.g. 10:12 at +01:00 on 2026-12-16 -> "2026-12-16T09:12:00Z"
    """
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _recipe_for(motion: str | None, named: str | None) -> str:
    """Return the recipe a request takes, refusing one that is not its motion's.

    A recipe no `videos/` directory holds is refused as it loads.
    e.g. ("waves", None) -> "oneway-wan"; ("turn", None) -> "loop-wan"
    """
    if motion is None:
        return named or RECIPE
    holder = next(
        (
            name
            for name in RECIPES
            if any(held.name == motion for held in load_motions(name).motions)
        ),
        None,
    )
    if named is None:
        return holder or RECIPE
    if holder is not None and holder != named:
        raise Refusal(
            f"the motion {motion!r} is {holder}'s, not {named}'s; drop --recipe, or "
            "give another --motion"
        )
    return named


def _refuse_seconds(seconds: int, recipe: str) -> None:
    """Refuse seconds outside `LEAST` to `MOST`, and past `LOOP_MOST` for a loop.

    e.g. (11, "loop-wan") -> "11 seconds: a video runs 2 to 10 seconds ..."
    """
    if (
        isinstance(seconds, bool)
        or not isinstance(seconds, int)
        or not LEAST <= seconds <= MOST
    ):
        raise Refusal(
            f"{seconds} seconds: a video runs {LEAST} to {MOST} seconds; give a whole "
            "number of seconds with `--seconds`"
        )
    if recipe == RECIPE and seconds > LOOP_MOST:
        raise Refusal(
            f"{seconds} seconds: a loop runs {LEAST} to {LOOP_MOST} seconds, as it "
            "closes on its still; give fewer seconds, or a one-way motion"
        )


def _seed_of(image: Path) -> int:
    """Return the render's seed `image` belongs to, refusing a pending edit's.

    e.g. outputs/001/42.edit-1.png -> 42
    """
    if not EDIT_STEM.match(image.stem):
        return rendered_at(image).seed
    ref = edit_at(image)
    if not image.is_file():
        rendering = command("render", shlex.quote(str(ref.run.path.parent)))
        raise Refusal(
            f"edit {ref.k} has no image yet, so no video can be made from it; run "
            f"`{rendering}` to sample it, then request the video"
        )
    return ref.seed


def _size(image: Path, recipe: Recipe) -> list[int]:
    """Return a video's width and height for `image`, refusing a side it cannot take.

    e.g. an 832x1216 image under divisor 2, multiple 16 -> [416, 608]
    """
    width, height = dimensions_or_refuse(image, "give a render's or an edit's image")
    divisor, multiple = recipe.size["divisor"], recipe.size["multiple"]
    step = divisor * multiple
    if width % step or height % step:
        raise Refusal(
            f"{width}x{height}: a video is its image's size over {divisor}, each side "
            f"a multiple of {multiple}, so each side of the image must be a multiple "
            f"of {step}; give an image of such a size"
        )
    return [width // divisor, height // divisor]


def _refuse_repeat(image: Path, render_seed: int, prompt: str, seed: int) -> None:
    """Refuse a request a video of `image` already holds the prompt and seed of."""
    group = image.parent
    for number in video_numbers(group, render_seed):
        record = video_file(group, render_seed, number, VIDEO_RECORD)
        if not record.is_file():
            continue
        clip = video_file(group, render_seed, number, VIDEO_CLIP)
        body = read(record, VIDEO_FILE, remedy=discard_remedy(clip))
        if (body["source"], body["prompt"], body["seed"]) != (image.name, prompt, seed):
            continue
        video = shlex.quote(str(clip.absolute()))
        held = f"{video} already holds this image, prompt and seed"
        if body["outcome"] == "failed":
            queueing = command("video", "--again", video)
            raise Refusal(f"{held}, and it failed; run `{queueing}` to queue it again")
        raise Refusal(
            f"{held}, and it is {body['outcome']}; give another --prompt or --seed"
        )
