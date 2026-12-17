"""Declare the video session's JSON answers, one `TypedDict` each.

`shapes.py` imports them where its answers hold them; `tools/derive_wire.py` writes
them to `ui/src/wireVideo.ts`, which `ui/src/wire.ts` imports. No web framework is
imported, as for `shapes.py`.
"""

from typing import Literal, TypedDict


class SessionVideo(TypedDict):
    """One video of a video session, as its job holds it.

    `name` is its source's, `edit` the bake it is made from, or None for the render.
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
