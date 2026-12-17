"""Declare the video session's JSON answers, one `TypedDict` each.

`shapes.py` imports them where its answers hold them; `tools/derive_wire.py` writes
them to `ui/src/wireVideo.ts`, which `ui/src/wire.ts` imports. No web framework is
imported, as for `shapes.py`.
"""

from typing import Literal, NotRequired, TypedDict


class SessionVideo(TypedDict):
    """One video of a video session, as its job holds it.

    `name` is its source's, `edit` the bake it is made from, or None for the render.
    `segments` is how many passes it is made in, and `segment` the one its child
    reports running; a video of one pass reports none.
    """

    collection: str
    run: str
    digest: str
    flow: str
    version: int
    seed: str
    video: int
    edit: int | None
    name: str
    motion: str | None
    state: Literal["waiting", "made", "failed"]
    message: str | None
    segments: NotRequired[int]
    segment: NotRequired[int]


class VideoRow(TypedDict):
    """One collection's part of a video quote: its videos, and its first refusal."""

    collection: str
    videos: list[SessionVideo]
    refused: str | None


class VideoEstimate(TypedDict):
    """A video quote's seconds, its limit, its parts and the spec's ceiling."""

    seconds: float
    limit_s: int
    boot_s: float
    models_s: float
    teardown_s: float
    ceiling_s: int


class VideoPrice(TypedDict):
    """A video quote's price, about, at most, and with the volume kept open."""

    about: float
    at_most: float
    keep_open: float


class VideoQuote(TypedDict):
    """One video session as the video dialog quotes it."""

    collections: list[VideoRow]
    estimate: VideoEstimate
    price: VideoPrice
    disabled: str | None


class VideoRunOffer(TypedDict):
    """How many videos this collection and every other queue, and why none is made."""

    disabled: str | None
    queued: int
    others: int
