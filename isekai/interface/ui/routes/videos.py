"""The video routes: a video's offer, queueing, record, clip, delete and requeue.

An image is a render, or its baked edit `edit`. Both take the render's approval.
"""

from dataclasses import asdict
from pathlib import Path
from typing import Any, TypeGuard

from fastapi import FastAPI, Response

from isekai.foundation.refusal import Refusal
from isekai.foundation.run import VIDEO_CLIP, is_seed, video_file
from isekai.interface.ui.routes.common import _approved, _needs, _whole
from isekai.interface.ui.routes.keys import TAKE_BACK_KEYS, VIDEO_KEYS
from isekai.interface.ui.routes.table import Route, register
from isekai.interface.ui.surface import Surface
from isekai.interface.ui.videos import (
    discard,
    numbered,
    playable,
    queue,
    queue_again,
    source_edit,
    standing,
    take_back,
)
from isekai.pipeline.video import offer, seconds_of, whole_record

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


def _asked(payload: dict[str, Any]) -> tuple[str, str, bool, int, int, int | None]:
    """Return a queue body's motion, prompt, edited mark, seed, seconds and edit.

    What the child could not be passed, or its parser would not read, is refused
    by the key that holds it. A body naming no `edit` asks of the render.
    """
    _needs(payload, VIDEO_KEYS)
    motion, prompt, edited, seed, seconds = (payload[key] for key in VIDEO_KEYS)
    edit = payload.get("edit")
    if not _argument(motion):
        raise Refusal("motion is the motion's name; send it as text")
    if not _argument(prompt):
        raise Refusal("prompt is the video's whole prompt; send it as text")
    if not isinstance(edited, bool):
        raise Refusal("edited says whether a person edited the prompt; send a boolean")
    if not _whole(seconds):
        raise Refusal("seconds is the video's length; send a whole number")
    return motion, prompt, edited, _sampling_seed(seed), seconds, _edit_number(edit)


def _sampling_seed(seed: object) -> int:
    """Return the sampling seed a body spells."""
    if not isinstance(seed, str) or not is_seed(seed):
        raise Refusal("seed is the sampling seed; send it as the server states it")
    return int(seed)


def _edit_number(edit: object) -> int | None:
    """Return a body's bake number, None for the render."""
    if edit is not None and not (_whole(edit) and edit >= 1):
        raise Refusal("edit is a baked edit's number; send it, or none for the render")
    return edit


def _shown(payload: dict[str, Any]) -> dict[str, Any]:
    """Return what a body says its video's view showed: prompt, seed and edit."""
    _needs(payload, TAKE_BACK_KEYS)
    prompt, sampling_seed, edit = (payload[key] for key in TAKE_BACK_KEYS)
    if not isinstance(prompt, str):
        raise Refusal("prompt is the video's whole prompt; send it as text")
    return {
        "prompt": prompt,
        "seed": _sampling_seed(sampling_seed),
        "edit": _edit_number(edit),
    }


class VideoRoutes:
    """The routes of an image's videos: the offer, the queue and each video."""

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
        motion, prompt, edited, sampling_seed, seconds, edit = _asked(payload)
        named = None if edit is None else str(edit)
        image, _ = self._image(collection, digest, flow, version, seed, named)
        k = queue(
            image,
            motion=motion,
            prompt=prompt,
            edited=edited,
            seed=sampling_seed,
            seconds=seconds,
        )
        return {"k": k}

    def _video(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
    ) -> tuple[Path, int]:
        """Return the render's group and the number `n` spells, or refuse it."""
        _, image, _ = self.surface.rendered(collection, digest, flow, version, seed)
        at = f"{flow} {version} · {seed}"
        return image.parent, numbered(image.parent, seed, n, at)

    def _unheld(self, collection: str, act: str) -> None:
        """Refuse to `act` while a video session holds `collection`.

        The video job holds it from before its volume is up, when no verb's lock is.
        """
        held = self.surface.filming(collection)
        if held is not None:
            raise Refusal(f"{held} Wait for it to end, then {act} again.")

    def read_video(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
    ) -> dict[str, Any]:
        """Return video `n`'s record as its view shows it, refusing a damaged one."""
        group, k = self._video(collection, digest, flow, version, seed, n)
        body = whole_record(group, seed, k)
        state, reason = standing(video_file(group, seed, k, VIDEO_CLIP), body)
        return {
            "state": state,
            "motion": body.get("motion"),
            "recipe": body["recipe"],
            "prompt": body["prompt"],
            "edited": body["edited"],
            "seed": str(body["seed"]),
            "seconds": seconds_of(body),
            "size": body["size"],
            "edit": source_edit(body["source"]),
            "at": body["at"],
            "reason": reason,
        }

    def read_video_clip(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
    ) -> Response:
        """Serve video `n`'s clip, whole or the byte range asked for.

        A freed number goes to the next video, so the browser checks the clip again
        before it reuses one.
        """
        group, k = self._video(collection, digest, flow, version, seed, n)
        return self.surface.file_response(
            playable(group, seed, k),
            media_type="video/mp4",
            headers={"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"},
        )

    def delete_video(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
        *,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Take queued video `n` back, as `discard` does, if it is the one shown."""
        shown = _shown(payload)
        group, k = self._video(collection, digest, flow, version, seed, n)
        self._unheld(collection, "take the video back")
        take_back(video_file(group, seed, k, VIDEO_CLIP), **shown)
        return {"deleted": True}

    def post_discard(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
        *,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Delete finished video `n`, as `discard` does, if it is the one shown."""
        shown = _shown(payload)
        group, k = self._video(collection, digest, flow, version, seed, n)
        self._unheld(collection, "delete the video")
        discard(video_file(group, seed, k, VIDEO_CLIP), **shown)
        return {"deleted": True}

    def post_again(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str,
        *,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Queue failed video `n` again, if it is the one shown; answer its number."""
        shown = _shown(payload)
        group, k = self._video(collection, digest, flow, version, seed, n)
        self._unheld(collection, "queue the video")
        queue_again(video_file(group, seed, k, VIDEO_CLIP), **shown)
        return {"k": k}


ROUTES = (
    Route("GET", f"{VIDEOS}/offer", "read_offer"),
    Route("POST", VIDEOS, "post_video"),
    Route("GET", f"{VIDEOS}/{{n}}", "read_video"),
    Route("GET", f"{VIDEOS}/{{n}}/clip", "read_video_clip"),
    Route("DELETE", f"{VIDEOS}/{{n}}", "delete_video"),
    Route("POST", f"{VIDEOS}/{{n}}/discard", "post_discard"),
    Route("POST", f"{VIDEOS}/{{n}}/again", "post_again"),
)


def mount(app: FastAPI, surface: Surface) -> None:
    """Register the video routes on `app`, over `surface`."""
    register(app, VideoRoutes(surface), ROUTES)
