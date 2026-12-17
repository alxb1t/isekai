"""The app's videos: listed from their records, queued and taken back by the CLI (D4).

Neither verb rents anything, so each runs as a short child the server waits for,
apart from the job slots. **Imports no web framework.**
"""

import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, get_args

from isekai.foundation.artifacts import (
    VIDEO_FILE,
    VideoOutcome,
    VideoRecord,
    read,
    require,
)
from isekai.foundation.discard import discard_remedy
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    EDIT_STEM,
    REPOSITORY,
    VIDEO_CLIP,
    VIDEO_RAW,
    VIDEO_RECORD,
    VIDEO_STEM,
    command,
    video_at,
    video_file,
    video_numbers,
)

# How the verb line says a refusal, and how `video` names the record it wrote.
REFUSED = "refused: "
WROTE = "video wrote "

# The keys a record holds whatever its outcome, each of its shape.
_HELD = {"source": str, "prompt": str, "edited": bool, "seed": int, "size": list}


@dataclass(frozen=True)
class Listed:
    """One video of a render's seed, as the render's chain lists it.

    `edit` is the number of the edit whose image it is made from, None for the
    render. A damaged one has no `edit` and no `motion`, and `refusal` says why.
    """

    k: int
    state: Literal["queued", "made", "failed", "damaged"]
    edit: int | None
    motion: str | None
    refusal: str | None


def held(group: Path, seed: int, k: int) -> VideoRecord:
    """Return video `k` of `seed`'s record, refusing one that cannot be read whole.

    e.g. a record with no `source` -> "42.video-1.json: records no `source` ..."
    """
    record = video_file(group, seed, k, VIDEO_RECORD)
    clip = video_file(group, seed, k, VIDEO_CLIP)
    # A pod's clip alone is no video's path, so `discard` cannot take it.
    if record.is_file() or clip.is_file():
        remedy = discard_remedy(clip)
    else:
        remedy = f"delete {video_file(group, seed, k, VIDEO_RAW)}"
    body = read(record, VIDEO_FILE, remedy=remedy)
    for key, shape in _HELD.items():
        require(record, body, key, shape, remedy)
    require(record, body, "at", str, remedy)
    if body.get("outcome") not in get_args(VideoOutcome):
        raise Refusal(f"{record.name}: records no `outcome` it can have; {remedy}")
    return body


def source_edit(source: str) -> int | None:
    """Return the number of the edit whose image `source` names, None for a render's.

    e.g. the name of edit 2's image of seed 42 -> 2, "42.png" -> None
    """
    named = EDIT_STEM.fullmatch(Path(source).stem)
    return None if named is None else int(named["k"])


def listed(group: Path, seed: int) -> list[Listed]:
    """Return `seed`'s videos in `group` by number, each from its own record.

    One record that cannot be read is listed damaged, so it costs only its own row.
    e.g. video 1 queued and video 2's record not JSON -> [queued, damaged]
    """
    found: list[Listed] = []
    for k in video_numbers(group, seed):
        try:
            body = held(group, seed, k)
        except Refusal as refused:
            found.append(Listed(k, "damaged", None, None, str(refused)))
            continue
        edit = source_edit(body["source"])
        motion = body.get("motion")
        found.append(Listed(k, body["outcome"], edit, motion, None))
    return found


def queue(image: Path, *, motion: str, prompt: str, edited: bool, seed: int) -> int:
    """Queue a video of `image` by `isekai video`, and return its number.

    e.g. outputs/001/42.png -> 1, for 42.video-1.json
    """
    # `=` joins a value to its flag, so one that opens with `-` is no flag.
    argv = ["video", f"--motion={motion}", f"--prompt={prompt}", f"--seed={seed}"]
    if edited:
        argv.append("--edited")
    written = _child(*argv, str(image.absolute()))
    named = VIDEO_STEM.fullmatch(Path(written.partition(WROTE)[2].strip()).stem)
    assert named, written
    return int(named["k"])


def take_back(clip: Path) -> None:
    """Delete the queued video at `clip` by `isekai discard`.

    A made or failed video, one whose paid clip waits and one whose record cannot
    be read are refused, naming what to run, and every file stays.
    e.g. outputs/001/42.video-1.mp4, queued -> 42.video-1.json is gone
    """
    clip = clip.absolute()
    try:
        ref = video_at(clip)
    except Refusal as unnamed:
        raise Refusal(f"{clip}: {unnamed}") from unnamed
    body = held(clip.parent, ref.seed, ref.k)
    if body["outcome"] != "queued":
        discarding = command("discard", shlex.quote(str(clip)))
        raise Refusal(
            f"{clip.name}: the video is {body['outcome']}, and Take back takes a "
            f"queued one; run `{discarding}` to delete it"
        )
    if video_file(clip.parent, ref.seed, ref.k, VIDEO_RAW).is_file():
        runs = shlex.quote(str(ref.run.path.parent))
        rendering = command("render", "--videos", runs)
        raise Refusal(
            f"{clip.name}: its paid clip waits to be finished; run `{rendering}`, "
            "which finishes it free"
        )
    _child("discard", str(clip))


def _child(*argv: str) -> str:
    """Run `python -m isekai <argv>`, wait for it, and return what it printed.

    Its `refused:` line is raised as a `Refusal`; any other failure is a defect.
    """
    done = subprocess.run(
        [sys.executable, "-m", "isekai", *argv],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode == 0:
        return done.stdout
    for line in done.stderr.splitlines():
        if line.startswith(REFUSED):
            raise Refusal(line.removeprefix(REFUSED))
    raise RuntimeError(f"isekai {argv[0]} exited {done.returncode}: {done.stderr}")
