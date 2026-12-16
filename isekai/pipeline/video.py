"""A video's request: its record beside the render it is made from, free and local.

A request takes a render or an edit's image and a whole prompt, and writes one queued
record; no endpoint is used. **Everything that can refuse is checked before anything is
written**, since each refusal would otherwise waste a paid clip. A failed video is
queued again only when a person asks (D21).

A record takes the next number of its render's seed, and a number a concurrent request
took is chosen again, the repeat and the image checked anew each time.

Stdlib only at module scope.
"""

import random
import shlex
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from isekai.foundation.artifacts import (
    SEED_BITS,
    VIDEO_FILE,
    VideoRecord,
    create,
    read,
    replace,
)
from isekai.foundation.discard import discard_remedy
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    EDIT_STEM,
    VIDEO_CLIP,
    VIDEO_RECORD,
    command,
    digest_of,
    edit_at,
    next_video,
    rendered_at,
    video_at,
    video_file,
    video_numbers,
)
from isekai.foundation.video import Recipe, load_recipe
from isekai.shared.image import dimensions_or_refuse

# The recipe every request is made under.
RECIPE = "loop-wan"


@dataclass(frozen=True)
class Queued:
    """What a request wrote: its record, its number and its sampling seed."""

    record: Path
    number: int
    seed: int


def publish(group: Path, seed: int, record: VideoRecord) -> tuple[int, Path]:
    """Create `record` as the next free video of `seed`; return its number and path.

    Before each try, a video already holding the record's image, prompt and seed is
    refused, as is an image deleted meanwhile; no directory is made.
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
) -> Queued:
    """Write the queued record of a video of `image`, a render or an edit's image.

    The sampling seed is `seed`, else drawn from `rng` as a render's is. A blank
    prompt, an edit with no image, a size no video takes and a video already holding
    this image, prompt and seed are refused, and nothing is written.
    e.g. outputs/001/42.edit-1.png -> outputs/001/42.video-1.json
    """
    if not prompt.strip():
        raise Refusal("the prompt is empty; give the video's prompt with `--prompt`")
    render_seed = _seed_of(image)
    image = image.absolute()
    recipe = load_recipe(RECIPE)
    size = _size(image, recipe)
    sampling_seed = rng.getrandbits(SEED_BITS) if seed is None else seed
    record: VideoRecord = {
        "schema": VIDEO_FILE.schema,
        "recipe": recipe.id,
        "recipe_digest": recipe.digest,
        "source": image.name,
        "source_sha256": digest_of(image.read_bytes()),
        "size": size,
        "prompt": prompt,
        "motion": motion,
        "edited": edited,
        "seed": sampling_seed,
        "outcome": "queued",
        "at": _stamp(now),
    }
    number, path = publish(image.parent, render_seed, record)
    return Queued(path, number, sampling_seed)


def again(video: Path, *, now: datetime) -> Path:
    """Queue the failed video at `video` again, and return its record's path.

    Its number, prompt and seed stay; its reason and what its run recorded go. A
    video in any other state, or of a recipe changed since its request, is refused,
    its record unchanged.
    e.g. outputs/001/42.video-1.mp4 -> outputs/001/42.video-1.json, queued
    """
    video_at(video)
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
    queued.pop("duration", None)
    replace(path, VIDEO_FILE, queued)
    return path


def _stamp(moment: datetime) -> str:
    """Return `moment` as a record states a time.

    e.g. 10:12 at +01:00 on 2026-12-16 -> "2026-12-16T09:12:00Z"
    """
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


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
