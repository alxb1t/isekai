"""The video's codec and finish: `Ffmpeg`'s checks and commands, the finish on arrays.

No test runs `ffmpeg`: `run` and `which` are fakes that record what they were asked.
Every frame is a small array built here, so what the finish must carry is known.
"""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pytest

from isekai.boundary.ffmpeg import Ffmpeg
from isekai.foundation.refusal import Refusal
from isekai.pipeline.video import finish as finish_video
from isekai.shared.finish import FADE, close, finish, join, match
from tests.test_video_session import HEIGHT, NOW, STILL, WIDTH, _group, _video

ENCODERS = b"""Encoders:
 V..... = Video
 ------
 V....D libx265              libx265 H.265 / HEVC (codec hevc)
 V....D mpeg4                MPEG-4 part 2
"""
WITH_X264 = ENCODERS + b" V....D libx264              libx264 H.264 / AVC\n"


class Runs:
    """A fake `subprocess.run` that records each call and answers from a queue."""

    def __init__(self, *answers: tuple[int, bytes]) -> None:
        """Answer each call with the next `(exit, stdout)`."""
        self.answers = list(answers)
        self.calls: list[tuple[list[str], dict[str, object]]] = []

    def __call__(
        self, argv: list[str], **options: object
    ) -> subprocess.CompletedProcess[bytes]:
        """Record the call and return the next answer."""
        self.calls.append((argv, options))
        code, out = self.answers.pop(0)
        return subprocess.CompletedProcess(argv, code, out, b"some line\nlast line\n")


def _found(name: str) -> str:
    return f"/opt/homebrew/bin/{name}"


def _missing(name: str) -> None:
    return None


@pytest.mark.spec("video:ffmpeg:missing-is-refused")
def test_ffmpeg_missing_is_refused_naming_brew_and_running_nothing() -> None:
    runs = Runs()

    with pytest.raises(Refusal, match="brew install ffmpeg"):
        Ffmpeg(run=runs, which=_missing).check()
    assert runs.calls == []

    Ffmpeg(run=Runs((0, WITH_X264)), which=_found).check()


@pytest.mark.spec("video:ffmpeg:no-libx264-is-refused")
def test_ffmpeg_without_libx264_is_refused_naming_brew() -> None:
    runs = Runs((0, ENCODERS))

    with pytest.raises(Refusal, match="no libx264 .*brew install ffmpeg"):
        Ffmpeg(run=runs, which=_found).check()
    assert runs.calls[0][0] == ["ffmpeg", "-hide_banner", "-encoders"]

    with pytest.raises(Refusal, match="brew install ffmpeg"):
        Ffmpeg(run=Runs((1, WITH_X264)), which=_found).check()
    Ffmpeg(run=Runs((0, WITH_X264)), which=_found).check()


@pytest.mark.spec("video:ffmpeg:a-clip-is-read-as-a-file")
def test_ffmpeg_a_clip_is_read_as_an_mp4_file_alone_in_whole_frames() -> None:
    frames = bytes(range(24)) * 2
    runs = Runs((0, frames))

    assert Ffmpeg(run=runs, which=_found).read(Path("c.raw.mp4"), 4, 2) == frames
    argv = runs.calls[0][0]
    at = argv.index("-i")
    assert argv[at + 1] == "c.raw.mp4"
    assert argv[:at] == [*"ffmpeg -v error -protocol_whitelist file -f mp4".split()]
    # The decoded size is bounded: the asked size, and one frame past the most.
    assert argv[at + 2 :] == [
        *"-vf scale=4:2 -frames:v 321".split(),
        *"-f rawvideo -pix_fmt rgb24 -".split(),
    ]

    for answer in [(0, frames + b"\0"), (0, b""), (1, frames)]:
        with pytest.raises(Refusal, match="c.raw.mp4"):
            Ffmpeg(run=Runs(answer), which=_found).read(Path("c.raw.mp4"), 4, 2)

    with pytest.raises(Refusal, match="more than 320 frames.*delete it"):
        long = Runs((0, bytes(24) * 321))
        Ffmpeg(run=long, which=_found).read(Path("c.raw.mp4"), 4, 2)


class Writes(Runs):
    """A fake `subprocess.run` that leaves bytes at the output path, then answers."""

    def __call__(
        self, argv: list[str], **options: object
    ) -> subprocess.CompletedProcess[bytes]:
        """Write the output file as `ffmpeg` would, then record and answer."""
        Path(argv[-1]).write_bytes(b"mp4")
        return super().__call__(argv, **options)


class Interrupted(Writes):
    """A fake `subprocess.run` interrupted after it started the output file."""

    def __call__(
        self, argv: list[str], **options: object
    ) -> subprocess.CompletedProcess[bytes]:
        """Start the output file, then be interrupted."""
        super().__call__(argv, **options)
        raise KeyboardInterrupt


@pytest.mark.spec("video:ffmpeg:a-video-is-written-whole")
def test_ffmpeg_a_video_is_written_whole_or_not_at_all(tmp_path: Path) -> None:
    video = tmp_path / "7.video-1.mp4"
    runs = Writes((0, b""))

    Ffmpeg(run=runs, which=_found).write(video, b"\1" * 24, 4, 2, 32)

    argv, options = runs.calls[0]
    assert argv == [
        *"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 4x2 -r 32 -i - -an".split(),
        *"-c:v libx264 -crf 14 -pix_fmt yuv420p -f mp4".split(),
        str(tmp_path / ".7.video-1.mp4.partial"),
    ]
    assert options["input"] == b"\1" * 24
    assert video.read_bytes() == b"mp4"
    assert sorted(tmp_path.iterdir()) == [video]

    video.unlink()
    with pytest.raises(Refusal, match="last line"):
        Ffmpeg(run=Writes((1, b"")), which=_found).write(video, b"", 4, 2, 32)
    with pytest.raises(KeyboardInterrupt):
        Ffmpeg(run=Interrupted((0, b"")), which=_found).write(video, b"", 4, 2, 32)
    assert list(tmp_path.iterdir()) == []


def _still() -> np.ndarray:
    """Return a 64-pixel square still with gradients and texture in every channel."""
    rows, cols = np.mgrid[0:64, 0:64]
    texture = np.random.default_rng(7).integers(0, 30, (64, 64))
    planes = [40 + 2 * rows + texture, 50 + 2 * cols + texture, 60 + rows + cols]
    return np.clip(np.stack(planes, axis=-1), 0, 255).astype(np.uint8)


@pytest.mark.spec("video:finish:the-colours-are-the-stills")
def test_finish_shifted_channels_come_back_to_the_stills_levels() -> None:
    still = _still()
    shifted = np.clip(still.astype(int) + [14, -9, 6], 0, 255).astype(np.uint8)
    frames = np.stack([shifted] * 16)

    finished = finish(frames, still, loop=True)

    assert finished.shape == frames.shape and finished.dtype == np.uint8
    off = np.abs(finished.astype(float) - still).mean(axis=(1, 2))
    assert off.max() < 2
    assert np.abs(frames.astype(float) - still).mean(axis=(1, 2)).min() > 5


@pytest.mark.spec("video:finish:the-loop-is-closed")
def test_finish_the_last_frames_step_evenly_into_the_first() -> None:
    frames = np.zeros((FADE + 8, 4, 4, 3), dtype=np.uint8)
    frames[0] = 260 - FADE - 1

    closed = close(frames)

    levels = closed[-FADE:, 0, 0, 0].astype(int)
    steps = np.diff([0, *levels, int(frames[0, 0, 0, 0])])
    assert steps.max() - steps.min() <= 1
    assert (closed[0] == frames[0]).all()
    assert (closed[:-FADE] == frames[:-FADE]).all()


@pytest.mark.spec("video:finish:a-one-way-clip-is-not-faded")
def test_finish_a_one_way_clip_is_not_faded() -> None:
    still = _still()
    frames = np.stack([still] * (FADE + 4))
    # The first frame alone holds a patch, so a fade would carry it into the last.
    frames[0, 16:32, 16:32] = 255
    matched = match(frames, still)

    assert (finish(frames, still, loop=False) == matched).all()
    assert (finish(frames, still, loop=True) == close(matched)).all()
    assert (close(matched) != matched).any()


def _levels(*levels: int) -> np.ndarray:
    """Return a clip of one 4-pixel square frame for each of `levels`."""
    return np.stack([np.full((4, 4, 3), level, np.uint8) for level in levels])


@pytest.mark.spec("video:finish:a-chain-is-joined-then-matched")
def test_join_drops_each_later_segments_first_frame() -> None:
    # Each later clip starts on the frame the one before ended on.
    clips = [_levels(1, 2, 3), _levels(3, 4, 5, 6), _levels(6, 7)]

    assert join(clips)[:, 0, 0, 0].tolist() == [1, 2, 3, 4, 5, 6, 7]
    assert (join(clips[:1]) == clips[0]).all()


@dataclass
class Segments:
    """A `Codec` reading each clip as `counts` names, in a colour off the still's."""

    counts: dict[str, int]
    writes: list[bytes] = field(default_factory=list)

    def check(self) -> None:
        pass

    def read(self, clip: Path, width: int, height: int) -> bytes:
        return np.full(
            (self.counts[clip.name], height, width, 3), 100, np.uint8
        ).tobytes()

    def write(
        self, path: Path, frames: bytes, width: int, height: int, fps: int
    ) -> None:
        self.writes.append(frames)
        path.write_bytes(b"the finished video")


@pytest.mark.spec("video:finish:a-chain-is-joined-then-matched")
def test_a_chain_is_joined_then_matched(tmp_path: Path) -> None:
    video = _video(_group(tmp_path / "runs"), recipe="oneway-wan", seconds=10)
    raws = video.raws(video.read())
    for raw in raws:
        raw.write_bytes(b"a segment")
    codec = Segments({raws[0].name: 160, raws[1].name: 161})

    assert finish_video(video, video.read(), codec, now=NOW) == video.clip

    (written,) = codec.writes
    frames = np.frombuffer(written, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)
    assert len(frames) == 320
    assert np.abs(frames.mean((1, 2)) - STILL).max() < 2
    assert video.read()["outcome"] == "made"
    assert not any(raw.exists() for raw in raws)
