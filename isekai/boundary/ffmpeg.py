"""Read a clip and write a video with this machine's `ffmpeg`.

`Codec` is the seam a session reads and writes through; `Ffmpeg` runs the tool, with
`run` and `which` passed in so a test runs none. A clip is a rented machine's bytes,
so it is read as an MP4 file over the `file` protocol alone (D35). Stdlib only.
"""

import os
import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from isekai.foundation.refusal import Refusal

INSTALL = "brew install ffmpeg"

# The quality the video is encoded at; lower is closer to the frames.
CRF = 14
# The most frames a clip is read with, twice the recipe's 160: it bounds the memory.
MOST_FRAMES = 320


class UnfinishableClip(Refusal):
    """A clip that no retry can finish; its message names the remedy."""


class Codec(Protocol):
    """What a session reads a clip and writes a video through."""

    def check(self) -> None:
        """Refuse unless a clip can be read and an h264 video written."""
        ...

    def read(self, clip: Path, width: int, height: int) -> bytes:
        """Return the clip's frames as packed RGB bytes, one frame after another."""
        ...

    def write(
        self, path: Path, frames: bytes, width: int, height: int, fps: int
    ) -> None:
        """Write packed RGB `frames` to `path` as an h264 video, whole or not at all."""
        ...


def _reason(done: subprocess.CompletedProcess[bytes]) -> str:
    """Return the last line `ffmpeg` wrote to its standard error, or its exit."""
    lines = (done.stderr or b"").decode(errors="replace").strip().splitlines()
    return lines[-1] if lines else f"exit {done.returncode}"


@dataclass(frozen=True)
class Ffmpeg:
    """The `Codec` over the `ffmpeg` on this machine's PATH."""

    run: Callable[..., subprocess.CompletedProcess[bytes]] = subprocess.run
    which: Callable[[str], str | None] = shutil.which

    def check(self) -> None:
        """Refuse when no `ffmpeg` is found, or the one found lists no `libx264`."""
        if self.which("ffmpeg") is None:
            raise Refusal(f"no ffmpeg on PATH; install it: {INSTALL}")
        done = self.run(
            ["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, check=False
        )
        names = {
            line.split()[1]
            for line in (done.stdout or b"").decode(errors="replace").splitlines()
            if len(line.split()) > 1
        }
        if done.returncode != 0 or "libx264" not in names:
            raise Refusal(f"the ffmpeg on PATH lists no libx264 encoder; {INSTALL}")

    def read(self, clip: Path, width: int, height: int) -> bytes:
        """Return the clip's frames as packed RGB bytes, refusing a partial frame.

        The frames are scaled to `width`x`height` and one past `MOST_FRAMES` at most
        is decoded, so a pod's clip cannot choose how much memory the read takes.
        """
        argv = [
            *"ffmpeg -v error -protocol_whitelist file -f mp4 -i".split(),
            str(clip),
            "-vf",
            f"scale={width}:{height}",
            "-frames:v",
            str(MOST_FRAMES + 1),
            *"-f rawvideo -pix_fmt rgb24 -".split(),
        ]
        done = self.run(argv, capture_output=True, check=False)
        if done.returncode != 0:
            raise Refusal(f"ffmpeg could not read {clip}: {_reason(done)}")
        frame = width * height * 3
        if not done.stdout or len(done.stdout) % frame:
            raise Refusal(
                f"{clip} read as {len(done.stdout)} bytes, "
                f"no whole number of {width}x{height} frames"
            )
        if len(done.stdout) > MOST_FRAMES * frame:
            raise UnfinishableClip(
                f"{clip} holds more than {MOST_FRAMES} frames; delete it, and a "
                "session renders the video again"
            )
        return done.stdout

    def write(
        self, path: Path, frames: bytes, width: int, height: int, fps: int
    ) -> None:
        """Write `frames` to `path` through a temporary file, removed on any failure."""
        temp = path.with_name(f".{path.name}.partial")
        argv = [
            *"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s".split(),
            f"{width}x{height}",
            "-r",
            str(fps),
            *f"-i - -an -c:v libx264 -crf {CRF} -pix_fmt yuv420p -f mp4".split(),
            str(temp),
        ]
        try:
            done = self.run(argv, input=frames, capture_output=True, check=False)
            if done.returncode != 0:
                raise Refusal(f"ffmpeg could not write {path}: {_reason(done)}")
            os.replace(temp, path)
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
