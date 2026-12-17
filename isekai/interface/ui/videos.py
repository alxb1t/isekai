"""The app's videos: queued and taken back through the CLI's own verbs (D4).

Neither verb rents anything, so each runs as a short child the server waits for,
apart from the job slots. **Imports no web framework.**
"""

import shlex
import subprocess
import sys
from pathlib import Path

from isekai.foundation.artifacts import VIDEO_FILE, read
from isekai.foundation.discard import discard_remedy
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    REPOSITORY,
    VIDEO_RAW,
    VIDEO_RECORD,
    VIDEO_STEM,
    command,
    video_at,
    video_file,
)

# How the verb line says a refusal, and how `video` names the record it wrote.
REFUSED = "refused: "
WROTE = "video wrote "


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
    record = video_file(clip.parent, ref.seed, ref.k, VIDEO_RECORD)
    body = read(record, VIDEO_FILE, remedy=discard_remedy(clip))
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
