"""The app's videos: listed and played from their records, queued and deleted (D4).

The CLI queues, queues again and deletes. No such verb rents anything, so each runs as
a short child the server waits for, apart from the job slots.
**Imports no web framework.**
"""

import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from isekai.foundation.artifacts import VideoRecord
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    EDIT_STEM,
    REPOSITORY,
    VIDEO_CLIP,
    VIDEO_RAW,
    VIDEO_STEM,
    VideoRef,
    command,
    video_at,
    video_file,
    video_numbers,
    video_segments,
)
from isekai.pipeline.video import whole_record

# How the verb line says a refusal, and how `video` names the record it wrote.
REFUSED = "refused: "
WROTE = "video wrote "


@dataclass(frozen=True)
class Listed:
    """One video of a render's seed, as the render's chain lists it.

    `edit` is the number of the edit whose image it is made from, None for the
    render. A damaged one has no `edit` and no `motion`, and `refusal` says why.
    """

    k: int
    state: Literal["queued", "made", "failed", "missing", "damaged"]
    edit: int | None
    motion: str | None
    refusal: str | None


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
            body = whole_record(group, seed, k)
        except Refusal as refused:
            found.append(Listed(k, "damaged", None, None, str(refused)))
            continue
        edit = source_edit(body["source"])
        motion = body.get("motion")
        state, _ = standing(video_file(group, seed, k, VIDEO_CLIP), body)
        found.append(Listed(k, state, edit, motion, None))
    return found


def standing(
    clip: Path, body: VideoRecord
) -> tuple[Literal["queued", "made", "failed", "missing"], str | None]:
    """Return the state the app gives the video at `clip`, and why.

    A made video whose clip is gone is `missing`, the reason naming its delete; its
    record is left as it is. Any other is its record's outcome and reason.
    e.g. made, no 42.video-1.mp4 -> ("missing", "its record is there, its clip ...")
    """
    if body["outcome"] == "made" and not clip.is_file():
        discarding = command("discard", shlex.quote(str(clip.absolute())))
        return "missing", (
            f"its record is there, its clip is gone; run `{discarding}` to delete it"
        )
    return body["outcome"], body.get("reason")


def numbered(group: Path, seed: int, n: str, at: str) -> int:
    """Return the number `n` spells of a video of `seed`, refusing one `at` lacks.

    `n` is text, so no number a request spells is a 422. `at` names the image in
    the refusal.
    e.g. "2" beside 42.video-2.json -> 2
    """
    held = {str(k): k for k in video_numbers(group, seed)}.get(n)
    if held is None:
        raise Refusal(
            f"{at} holds no video {n!r}; go back to its large view to choose one"
        )
    return held


def playable(group: Path, seed: int, k: int) -> Path:
    """Return the clip of video `k` of `seed`, refusing a video with none to play.

    A video that is not made, one whose clip is gone and one whose record cannot
    be read are refused.
    e.g. (outputs/001, 42, 1), made -> outputs/001/42.video-1.mp4
    """
    body = whole_record(group, seed, k)
    clip = video_file(group, seed, k, VIDEO_CLIP)
    state, reason = standing(clip, body)
    if state == "missing":
        raise Refusal(f"{clip.name}: {reason}")
    if state != "made":
        raise Refusal(f"{clip.name}: the video is {state}; it has no clip to play")
    return clip


def queue(
    image: Path, *, motion: str, prompt: str, edited: bool, seed: int, seconds: int
) -> int:
    """Queue a video of `image` by `isekai video`, and return its number.

    e.g. outputs/001/42.png -> 1, for 42.video-1.json
    """
    # `=` joins a value to its flag, so one that opens with `-` is no flag.
    argv = [
        "video",
        f"--motion={motion}",
        f"--prompt={prompt}",
        f"--seed={seed}",
        f"--seconds={seconds}",
    ]
    if edited:
        argv.append("--edited")
    written = _child(*argv, str(image.absolute()))
    named = VIDEO_STEM.fullmatch(Path(written.partition(WROTE)[2].strip()).stem)
    assert named, written
    return int(named["k"])


def take_back(clip: Path, *, prompt: str, seed: int, edit: int | None) -> None:
    """Delete the queued video at `clip` by `isekai discard`, if it is the one shown.

    A made or failed video, one holding any paid clip, a segment's too, and one whose
    record cannot be read are refused, naming what to run. A refusal leaves every file.
    e.g. outputs/001/42.video-1.mp4, queued -> 42.video-1.json is gone
    """
    clip, ref, body = _shown(clip, prompt=prompt, seed=seed, edit=edit)
    if body["outcome"] != "queued":
        discarding = command("discard", shlex.quote(str(clip)))
        raise Refusal(
            f"{clip.name}: the video is {body['outcome']}, and Take back takes a "
            f"queued one; run `{discarding}` to delete it"
        )
    runs = shlex.quote(str(ref.run.path.parent))
    rendering = command("render", "--videos", runs)
    if video_file(clip.parent, ref.seed, ref.k, VIDEO_RAW).is_file():
        raise Refusal(
            f"{clip.name}: its paid clip waits to be finished; run `{rendering}`, "
            "which finishes it free"
        )
    if video_segments(clip.parent, ref.seed, ref.k):
        raise Refusal(
            f"{clip.name}: it holds a paid segment of its chain; run `{rendering}`, "
            "which makes the rest and finishes it"
        )
    _child("discard", str(clip))


def discard(clip: Path, *, prompt: str, seed: int, edit: int | None) -> None:
    """Delete the finished video at `clip` by `isekai discard`, if it is the one shown.

    Finished is made, failed or missing. A queued one is refused, as *Take back*
    takes it, and every file stays.
    e.g. outputs/001/42.video-1.mp4, made -> its clip and record are gone
    """
    clip, _, body = _shown(clip, prompt=prompt, seed=seed, edit=edit)
    if body["outcome"] == "queued":
        raise Refusal(
            f"{clip.name}: the video is queued; reload, and Take back takes it"
        )
    _child("discard", str(clip))


def queue_again(clip: Path, *, prompt: str, seed: int, edit: int | None) -> None:
    """Queue the failed video at `clip` by `video --again`, if it is the one shown.

    The verb refuses a video that is not failed, or whose recipe has changed.
    e.g. outputs/001/42.video-1.mp4, failed -> 42.video-1.json reads queued
    """
    clip, _, _ = _shown(clip, prompt=prompt, seed=seed, edit=edit)
    _child("video", "--again", str(clip))


def _shown(
    clip: Path, *, prompt: str, seed: int, edit: int | None
) -> tuple[Path, VideoRef, VideoRecord]:
    """Return the video at `clip`, its path made absolute, if it is the one shown.

    `prompt`, `seed` and `edit` are what the page showed: a freed number goes to
    the next video, so a record holding others is refused.
    """
    clip = clip.absolute()
    try:
        ref = video_at(clip)
    except Refusal as unnamed:
        raise Refusal(f"{clip}: {unnamed}") from unnamed
    body = whole_record(clip.parent, ref.seed, ref.k)
    # What no two videos of a seed share, and first: a later refusal names a delete.
    held = (body["prompt"], body["seed"], source_edit(body["source"]))
    if held != (prompt, seed, edit):
        raise Refusal(
            f"{clip.name}: its number now holds another video than the one shown; "
            "reload to see it"
        )
    return clip, ref, body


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
