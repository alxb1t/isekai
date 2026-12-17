"""The video routes: what a video of an image can be asked with, and its queueing.

An image is a render, or its baked edit `edit`. Both take the render's approval.
"""

from dataclasses import asdict
from pathlib import Path
from typing import Any, TypeGuard

from fastapi import FastAPI

from isekai.foundation.refusal import Refusal
from isekai.foundation.run import is_seed
from isekai.interface.ui.routes.common import _approved, _needs, _whole
from isekai.interface.ui.routes.keys import VIDEO_KEYS
from isekai.interface.ui.routes.table import Route, register
from isekai.interface.ui.surface import Surface
from isekai.interface.ui.videos import queue
from isekai.pipeline.video import offer

VIDEOS = "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/videos"


def _argument(value: object) -> TypeGuard[str]:
    """Return whether `value` is text a child takes: no NUL, no lone surrogate."""
    if not isinstance(value, str) or "\x00" in value:
        return False
    try:
        value.encode()
    except UnicodeEncodeError:
        return False
    return True


def _asked(payload: dict[str, Any]) -> tuple[str, str, bool, int, int | None]:
    """Return a queue body's motion, prompt, edited mark, seed and bake number.

    What the child could not be passed, or its parser would not read, is refused
    by the key that holds it. A body naming no `edit` asks of the render.
    """
    _needs(payload, VIDEO_KEYS)
    motion, prompt, edited, seed = (payload[key] for key in VIDEO_KEYS)
    edit = payload.get("edit")
    if not _argument(motion):
        raise Refusal("motion is the motion's name; send it as text")
    if not _argument(prompt):
        raise Refusal("prompt is the video's whole prompt; send it as text")
    if not isinstance(edited, bool):
        raise Refusal("edited says whether a person edited the prompt; send a boolean")
    if not isinstance(seed, str) or not is_seed(seed):
        raise Refusal("seed is the sampling seed; send it as the offer states it")
    if edit is not None and not (_whole(edit) and edit >= 1):
        raise Refusal("edit is a baked edit's number; send it, or none for the render")
    return motion, prompt, edited, int(seed), edit


class VideoRoutes:
    """The routes of an image's videos: the offer and the queue."""

    def __init__(self, surface: Surface) -> None:
        """Hold the surface whose renders and bakes the routes read."""
        self.surface = surface

    def _image(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        edit: str | None,
    ) -> tuple[Path, Path]:
        """Return the image a video is made from, and its render's approval."""
        _, image, approval = self.surface.rendered(
            collection, digest, flow, version, seed
        )
        if edit is not None:
            _, image = self.surface.bake_image(
                collection, digest, flow, version, seed, edit
            )
        return image, approval

    def read_offer(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        edit: str | None = None,
    ) -> dict[str, Any]:
        """Return the offer for a video of the render, or of bake `edit`."""
        image, approval = self._image(collection, digest, flow, version, seed, edit)
        _, fields = _approved(approval)
        made = offer(image, fields, self.surface.wired.rng)
        return {**asdict(made), "seed": str(made.seed)}

    def post_video(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Queue the video the body asks for by `isekai video`; answer its number."""
        motion, prompt, edited, sampling_seed, edit = _asked(payload)
        named = None if edit is None else str(edit)
        image, _ = self._image(collection, digest, flow, version, seed, named)
        k = queue(
            image, motion=motion, prompt=prompt, edited=edited, seed=sampling_seed
        )
        return {"k": k}


ROUTES = (
    Route("GET", f"{VIDEOS}/offer", "read_offer"),
    Route("POST", VIDEOS, "post_video"),
)


def mount(app: FastAPI, surface: Surface) -> None:
    """Register the video routes on `app`, over `surface`."""
    register(app, VideoRoutes(surface), ROUTES)
