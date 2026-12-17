"""What a rented job runs and reads: its verb line, its steps, its refusals, its lines.

A render and a video session are the rented kinds of job: each opens its project's
volume, runs `isekai render` as a child and closes the volume unless kept, through
the one loop of `jobs.py`. `RENTED` holds what differs between the two. A video
session's image line moves the video it names.

```
render --limit … --session … --progress json <runs>…           the render
render --videos --limit … --session … --progress json <runs>…  the video session
{"step": "image", …, "video": 2, "state": "failed"} ─▶ that video reads failed
```
"""

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from isekai.foundation.run import VIDEO_RAW, Run, group_of, video_file
from isekai.interface.progress import ARGUMENT, DONE, IMAGE, LANDED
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
    """Return whether any of `videos` lacks its paid clip, so a pod is rented.

    A clip on disk is finished free, before anything is rented. `folders` maps each
    collection to its folder.
    """
    return any(
        not _raw(video, folders[video["collection"]]).is_file() for video in videos
    )


def _raw(video: SessionVideo, folder: Path) -> Path:
    """Return the path of `video`'s paid clip in collection `folder`."""
    run = Run(video["run"], folder / RUNS / video["run"])
    group = group_of(run, video["flow"], video["version"])
    return video_file(group, int(video["seed"]), video["video"], VIDEO_RAW)


def moved(videos: Sequence[SessionVideo], line: Mapping[str, Any]) -> bool:
    """Move the video an image `line` names to its outcome; return whether one moved.

    The line names no collection, so the first listed video with its names still
    `waiting` takes it.
    e.g. {"digest": "ab12", "flow": "f", "version": 1, "seed": "7", "video": 2,
         "state": "failed", "message": "…"} -> that video reads failed, with "…"
    """
    named = tuple(
        line.get(key) for key in ("digest", "flow", "version", "seed", "video")
    )
    for video in videos:
        held = (
            video["digest"],
            video["flow"],
            video["version"],
            video["seed"],
            video["video"],
        )
        if video["state"] == "waiting" and held == named:
            made = line.get("state") == DONE
            video["state"] = "made" if made else "failed"
            message = line.get("message")
            video["message"] = None if made or message is None else str(message)
            return True
    return False


def take(session: dict[str, Any], line: Mapping[str, Any], now: str) -> None:
    """Take one line of a rented session's child into `session`, read at `now`.

    A step line sets its step; an image line lands its image, or moves a video
    session's video, whose `since` is when its last line was read.
    """
    if "videos" in session:
        session["since"] = now
    if line.get("step") != IMAGE:
        session["steps"][str(line.get("step"))] = line.get("state")
    elif "videos" in session:
        moved(session["videos"], line)
    else:
        session["images"].append({key: line.get(key) for key in LANDED})
