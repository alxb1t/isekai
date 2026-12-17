"""What a rented job runs and reads: its verb line, its steps, its refusals, its lines.

A render and a video session are the rented kinds of job: each opens its project's
volume, runs `isekai render` as a child and closes the volume unless kept, through
the one loop of `jobs.py`. `RENTED` holds what differs between the two. A video
session's image line moves the video it names, and its segment line places it.

```
render --limit … --session … --progress json <runs>…           the render
render --videos --limit … --session … --progress json <runs>…  the video session
{"step": "image", …, "video": 2, "state": "failed"} ─▶ that video reads failed
{"step": "segment", "n": 2, "of": 2, …, "video": 2} ─▶ that video's segment is 2
```
"""

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from isekai.foundation.run import VIDEO_RAW, Run, group_of, segment_file, video_file
from isekai.interface.progress import ARGUMENT, DONE, IMAGE, LANDED, SEGMENT
from isekai.interface.render import REFUSALS
from isekai.interface.ui.library import LOG, RUNS
from isekai.interface.ui.shapes_video import SessionVideo

# What closes a window a stopping server could not wait for; gpunit reads no .env.
VOLUME_DOWN = "uv run --env-file .env gpunit volume down"
VIDEO_VOLUME_DOWN = "uv run --directory video --env-file ../.env gpunit volume down"

# A volume step no session takes: every paid clip is on disk already.
SKIPPED = "skipped"


@dataclass(frozen=True)
class Rented:
    """A rented kind: the steps its session takes, and how its messages name it.

    `verb` is what a failed child is called, `made` what nothing was of a window
    that never opened, `session` what a stopping server says it is in the middle of,
    and `close` the command that closes its window.
    """

    steps: tuple[str, ...]
    verb: str
    made: str
    session: str
    close: str


# Keyed by the job's kind.
RENTED: dict[str, Rented] = {
    "render": Rented(
        ("volume up", "pod", "teardown", "volume down"),
        "render",
        "rendered",
        "render",
        VOLUME_DOWN,
    ),
    "video": Rented(
        ("volume up", "pod", "models", "teardown", "volume down"),
        "render --videos",
        "made",
        "video session",
        VIDEO_VOLUME_DOWN,
    ),
}


def refusal(code: int, refused: str | None, collection: str) -> str | None:
    """Return a job's message for gpunit's exit `code` when it has a kind, else None.

    e.g. (4, "refused: no card in 'gpus' was placed", "b") -> "no card in stock;
    gpunit refused: no card in 'gpus' was placed; read b/log.txt for the cards it
    skipped"
    """
    lead = REFUSALS.get(code)
    if lead is None:
        return None
    quoted = "" if refused is None else f"; gpunit {refused}"
    return f"{lead}{quoted}; read {collection}/{LOG} for the cards it skipped"


# How a rented session is started: its limit, each collection's runs root, its id.
RenderCommand = Callable[[int, Sequence[Path], str], list[str]]


def render_command(limit: int, roots: Sequence[Path], session: str) -> list[str]:
    """Return the render verb line. e.g. `python -m isekai render --limit 1200 …`."""
    return [
        sys.executable,
        "-m",
        "isekai",
        "render",
        "--limit",
        str(limit),
        "--session",
        session,
        *ARGUMENT,
        *map(str, roots),
    ]


def video_command(limit: int, roots: Sequence[Path], session: str) -> list[str]:
    """Return the video session's verb line. e.g. `… render --videos --limit 1200 …`."""
    line = render_command(limit, roots, session)
    return [*line[:4], "--videos", *line[4:]]


def rents(videos: Sequence[SessionVideo], folders: Mapping[str, Path]) -> bool:
    """Return whether any of `videos` lacks a paid clip, so a pod is rented.

    A video with every clip it calls for on disk is finished free, before anything
    is rented. `folders` maps each collection to its folder.
    """
    return any(
        not all(raw.is_file() for raw in _raws(video, folders[video["collection"]]))
        for video in videos
    )


def _raws(video: SessionVideo, folder: Path) -> list[Path]:
    """Return the paths of `video`'s paid clips in collection `folder`, one a segment.

    e.g. one pass -> [7.video-1.raw.mp4]; two -> [7.video-1.raw-1.mp4, ….raw-2.mp4]
    """
    run = Run(video["run"], folder / RUNS / video["run"])
    group = group_of(run, video["flow"], video["version"])
    seed, k = int(video["seed"]), video["video"]
    segments = video.get("segments", 1)
    if segments == 1:
        return [video_file(group, seed, k, VIDEO_RAW)]
    return [segment_file(group, seed, k, n) for n in range(1, segments + 1)]


# What names a listed video in a child's line; the line names no collection.
NAMED = ("digest", "flow", "version", "seed", "video")


def _named(
    videos: Sequence[SessionVideo], line: Mapping[str, Any]
) -> SessionVideo | None:
    """Return the first video still `waiting` that `line` names, or None."""
    return next(
        (
            video
            for video in videos
            if video["state"] == "waiting"
            and all(video[key] == line.get(key) for key in NAMED)
        ),
        None,
    )


def moved(videos: Sequence[SessionVideo], line: Mapping[str, Any]) -> bool:
    """Move the video an image `line` names to its outcome; return whether one moved.

    The line names no collection, so the first listed video with its names still
    `waiting` takes it, and its running segment is cleared.
    e.g. {"digest": "ab12", "flow": "f", "version": 1, "seed": "7", "video": 2,
         "state": "failed", "message": "…"} -> that video reads failed, with "…"
    """
    video = _named(videos, line)
    if video is None:
        return False
    made = line.get("state") == DONE
    video["state"] = "made" if made else "failed"
    message = line.get("message")
    video["message"] = None if made or message is None else str(message)
    video.pop("segment", None)
    return True


def placed(videos: Sequence[SessionVideo], line: Mapping[str, Any]) -> bool:
    """Place the video a segment `line` names at its segment; return whether one was.

    e.g. {"step": "segment", "n": 2, "of": 2, "digest": "ab12", "flow": "f",
         "version": 1, "seed": "7", "video": 2} -> that video's `segment` is 2
    """
    video = _named(videos, line)
    if video is None:
        return False
    video["segment"] = int(line["n"])
    return True


def take(session: dict[str, Any], line: Mapping[str, Any], now: str) -> None:
    """Take one line of a rented session's child into `session`, read at `now`.

    A step line sets its step; an image line lands its image, or moves a video
    session's video, and a segment line sets none and places that video's segment.
    A video session's `since` is when its last line was read.
    """
    if "videos" in session:
        session["since"] = now
    if line.get("step") == SEGMENT:
        if "videos" in session:
            placed(session["videos"], line)
    elif line.get("step") != IMAGE:
        session["steps"][str(line.get("step"))] = line.get("state")
    elif "videos" in session:
        moved(session["videos"], line)
    else:
        session["images"].append({key: line.get(key) for key in LANDED})
