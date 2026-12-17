"""Finish a video's frames on this machine: the still's colours, then a loop's close.

`join(clips)` makes a chain's segments one clip, dropping each later one's first
frame. `finish(frames, still, loop=...)` takes each frame's channels to the still's
levels, first by a curve fitted on the pixels that did not move, then by the wide
differences left. For a loop it then fades the last `FADE` frames into the first.

Frames are `uint8` arrays, `(count, height, width, 3)`; the still is one frame at
their size, each side a multiple of `SHRINK`. Stdlib only at module scope: numpy and
Pillow are imported inside the functions, so `python -m isekai` loads no wheel.
"""

from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import numpy as np

# Levels of a channel the curve is read at, and the fewest pixels a level needs.
BINS = 32
ENOUGH = 200
# A pixel further than this from the fitted curve is taken to have moved.
MOVED = 12.0
ROUNDS = 4
# The local pass: worked at a quarter size, its blur's reach in those pixels.
SHRINK = 4
REACH = 8
# Frames at a loop's end that fade into the first, at 32 a second.
FADE = 12


def curve(frame: "np.ndarray", still: "np.ndarray") -> "np.ndarray":
    """Return the 256-entry table taking one channel of `frame` to `still`'s levels."""
    import numpy as np

    levels = np.arange(256, dtype=np.float64)
    table = levels + np.median(still - frame)
    for _ in range(ROUNDS):
        kept = np.abs(table[frame.astype(np.intp)] - still) < MOVED
        into = (frame[kept] * BINS / 256).astype(np.intp)
        count = np.bincount(into, minlength=BINS)
        seen = count >= ENOUGH
        if seen.sum() < 2:
            return table
        at = np.bincount(into, frame[kept], BINS)[seen] / count[seen]
        shift = np.bincount(into, (still - frame)[kept], BINS)[seen] / count[seen]
        # Past the levels seen, the nearest one's shift holds.
        table = levels + np.interp(levels, at, shift)
    return table


def blur(plane: "np.ndarray") -> "np.ndarray":
    """Return `plane` box-blurred three times over, near a Gaussian, edges held."""
    import numpy as np

    width = 2 * REACH + 1
    for _ in range(3):
        for axis in (0, 1):
            ends = [(0, 0)] * plane.ndim
            ends[axis] = (REACH + 1, REACH)
            total = np.cumsum(np.pad(plane, ends, mode="edge"), axis=axis)
            size = total.shape[axis]
            high = np.take(total, range(width, size), axis=axis)
            low = np.take(total, range(size - width), axis=axis)
            plane = (high - low) / width
    return plane


def shrink(image: "np.ndarray") -> "np.ndarray":
    """Return `image` averaged over blocks of `SHRINK` pixels a side."""
    height, width, channels = image.shape
    blocks = image.reshape(height // SHRINK, SHRINK, width // SHRINK, SHRINK, channels)
    return blocks.mean((1, 3))


def settle(frame: "np.ndarray", still: "np.ndarray") -> "np.ndarray":
    """Return `frame` with the wide differences from `still` taken off in place."""
    import numpy as np
    from PIL import Image

    left = shrink(still) - shrink(frame)
    stayed = (np.abs(left).max(-1, keepdims=True) < 2 * MOVED).astype(np.float64)
    # Where everything near has moved the weight is small, and so is the correction.
    offset = blur(left * stayed) / (blur(stayed) + 0.05)
    height, width = frame.shape[:2]
    wide = [
        np.asarray(
            Image.fromarray(offset[..., channel].astype(np.float32)).resize(
                (width, height), Image.Resampling.BICUBIC
            )
        )
        for channel in range(3)
    ]
    return frame + np.stack(wide, axis=-1)


def close(frames: "np.ndarray") -> "np.ndarray":
    """Return `frames` with the last `FADE` fading into the first."""
    import numpy as np

    closed = frames.copy()
    first = frames[0].astype(np.float64)
    for index in range(1, FADE + 1):
        share = (FADE + 1 - index) / (FADE + 1)
        closed[-index] = np.rint(frames[-index] * (1 - share) + first * share)
    return closed


def match(frames: "np.ndarray", still: "np.ndarray") -> "np.ndarray":
    """Return `frames` with each one's channels taken to `still`'s colours."""
    import numpy as np

    whole = still.astype(np.float64)
    target = whole[::2, ::2]
    matched = np.empty_like(frames)
    for index, frame in enumerate(frames):
        sample = frame[::2, ::2].astype(np.float64)
        level = np.empty_like(whole)
        for channel in range(3):
            table = curve(sample[..., channel].ravel(), target[..., channel].ravel())
            level[..., channel] = table[frame[..., channel]]
        matched[index] = np.clip(np.rint(settle(level, whole)), 0, 255)
    return matched


def join(clips: Sequence["np.ndarray"]) -> "np.ndarray":
    """Return `clips` as one, each after the first without its first frame (D5).

    A later segment starts at the frame the one before ended on.
    e.g. clips of 160 and 161 frames -> 320 frames
    """
    import numpy as np

    first, *later = clips
    return np.concatenate([first, *(clip[1:] for clip in later)])


def finish(frames: "np.ndarray", still: "np.ndarray", *, loop: bool) -> "np.ndarray":
    """Return `frames` in `still`'s colours, closed into a loop when `loop`."""
    matched = match(frames, still)
    return close(matched) if loop else matched
