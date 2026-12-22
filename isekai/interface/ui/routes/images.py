"""The images' routes: a render's large view, its compare, its files, and its delete."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Response

from isekai.foundation.artifacts import (
    RENDER_FILE,
    read,
    renders_of,
)
from isekai.foundation.discard import delete_render, takes_videos
from isekai.foundation.flow import Flow
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import Run, group_of, render_record
from isekai.interface.ui import library
from isekai.interface.ui.routes.common import (
    _approved,
    _decimal,
    _renders_out,
    _saved,
)
from isekai.interface.ui.routes.table import Route, register
from isekai.interface.ui.surface import Surface, _version
from isekai.interface.ui.videos import listed, numbered, playable
from isekai.pipeline.review import token_budget


def _side(
    flow: Flow, version: int, approval: Path, video: int | None
) -> dict[str, Any]:
    """Return one side of a comparison as the page shows it, `video` its number."""
    body, fields = _approved(approval)
    remedy = f"restore it in {approval} by hand, then reload the page"
    for name in flow.schema.names:
        fields.setdefault(name, [])
    return {
        "version": version,
        "approved_at": _saved(approval),
        "renders": _renders_out(renders_of(approval, body, remedy)),
        "tokens": token_budget(fields, flow.schema, flow, body.get("model")).total,
        "video": video,
    }


def _model_of(group: Path, seed: int) -> str | None:
    """Return the `model` a render's record names, None where it names none.

    A record that cannot be read costs only this line, as a damaged bake costs
    only its row.
    """
    try:
        held = read(render_record(group, seed), RENDER_FILE).get("model")
    except Refusal:
        return None
    return held if isinstance(held, str) else None


def _played(image: Path, seed: int, n: str | None, at: str) -> int | None:
    """Return the number of the video `n` names beside `image`, None for none named.

    A video with no clip to play is refused, as the clip's route refuses it.
    """
    if n is None:
        return None
    k = numbered(image.parent, seed, n, at)
    playable(image.parent, seed, k)
    return k


def _filled(fields: Mapping[str, list[str]]) -> dict[str, list[str]]:
    """Return the fields that hold a tag.

    e.g. `{"a": ["x"], "b": []}` -> `{"a": ["x"]}`
    """
    return {name: tags for name, tags in fields.items() if tags}


def _images_out(images: Sequence[tuple[int, int]]) -> list[dict[str, Any]]:
    """Describe rendered images by version and decimal seed, as the page names them.

    e.g. [(1, 7)] -> [{"version": 1, "seed": "7"}]
    """
    return [{"version": version, "seed": str(seed)} for version, seed in images]


def _source_images(
    run: Run, flow: str, images: Sequence[tuple[int, int]]
) -> list[dict[str, Any]]:
    """Describe a source's images, each with the numbers of its videos that play.

    e.g. [(1, 7)], video 1 made and video 2 queued -> [{…, "videos": [1]}]
    """
    return [
        {
            **out,
            "videos": [
                one.k
                for one in listed(group_of(run, flow, version), seed)
                if one.state == "made"
            ],
        }
        for out, (version, seed) in zip(_images_out(images), images, strict=True)
    ]


class ImageRoutes:
    """The routes that answer for one render: its views, its files and its delete."""

    def __init__(self, surface: Surface) -> None:
        """Hold the surface whose renders and bakes the routes read."""
        self.surface = surface

    def read_render(
        self, collection: str, digest: str, flow: str, version: str, seed: int
    ) -> dict[str, Any]:
        """Return one render's large view: the approval's filled fields beside it.

        It is headed by what the version was: the one it came from, a revision or
        a re-roll, and its count and seeds; or, where its `renders` no render
        takes, damaged, naming the file, with no count.
        """
        run, image, approval = self.surface.rendered(
            collection, digest, flow, version, seed
        )
        _, fields = _approved(approval)
        number = _version(version)
        offered = self.surface.offered(flow)
        suffix = offered.output_suffix
        model = _model_of(image.parent, seed)
        numbered = library.versions(run, flow)
        held = next((one for one in numbered if one.version == number), None)
        if held is None:
            raise Refusal(
                f"{approval.name}: it was gone when its version was listed; reload "
                "the page"
            )
        return {
            "flow": flow,
            "version": number,
            "seed": str(seed),
            "fields": _filled(fields),
            "approved_at": _saved(approval),
            "came_from": held.came_from,
            "kind": held.kind,
            "count": held.count,
            "seeds": _decimal(held.seeds),
            "damaged": held.damaged,
            # What the render's own record says ran, and the flow's present word
            # for it; null where the record names none or the flow lacks the id.
            "model": model,
            "model_label": next(
                (c.label for c in offered.model_choices if c.id == model), None
            ),
            # The seed's edits by number, the chain the large view draws.
            "bakes": [asdict(one) for one in library.bakes(image.parent, seed)],
            # The seed's videos by number, which the chain nests under their images.
            "videos": [asdict(one) for one in listed(image.parent, seed)],
            # The newest older version that rendered this seed, or null.
            "compare": library.paired(run, flow, number, seed, suffix),
            # Every offered flow, this one first, assigned or not: a draft assigns.
            "targets": sorted(self.surface.flows, key=lambda name: name != flow),
            # The source's images, a row per offered flow holding any, each oldest
            # version first, then by seed: the large view's walk and the pick.
            "source": [
                {"flow": name, "images": _source_images(run, name, images)}
                for name in self.surface.flows
                if (
                    images := library.rendered_images(
                        run, name, self.surface.offered(name).output_suffix
                    )
                )
            ],
        }

    def read_compare(
        self,
        *,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        other_flow: str,
        other_version: str,
        other_seed: int,
        n: str | None = None,
        other_n: str | None = None,
    ) -> dict[str, Any]:
        """Return the side picked beside the one compare started from, of one source.

        The picked is the left, this the right: the pair alone. A side is an image,
        or its video `n` here and `other_n` on the picked.
        e.g. `…/summon/v4/7/compare/flat/v1/5` -> flat's v1 · 5 left, summon's
        v4 · 7 right
        """
        number, other_number = _version(version), _version(other_version)
        if (other_flow, other_number, other_seed, other_n) == (flow, number, seed, n):
            kind = "an image" if n is None else "a video"
            raise Refusal(
                f"{flow} {version} · {seed}: {kind} compared with itself shows no "
                "change; go back to its large view and pick another"
            )
        _, image, origin = self.surface.rendered(
            collection, digest, flow, version, seed
        )
        _, other_image, picked = self.surface.rendered(
            collection, digest, other_flow, other_version, other_seed
        )
        video = _played(image, seed, n, f"{flow} {version} · {seed}")
        other_video = _played(
            other_image,
            other_seed,
            other_n,
            f"{other_flow} {other_version} · {other_seed}",
        )
        right = _side(self.surface.offered(flow), number, origin, video)
        left = _side(
            self.surface.offered(other_flow), other_number, picked, other_video
        )
        return {
            "left": {"flow": other_flow, **left, "seed": str(other_seed)},
            "right": {"flow": flow, **right, "seed": str(seed)},
        }

    def read_compare_photo(
        self,
        collection: str,
        digest: str,
        flow: str,
        version: str,
        seed: int,
        n: str | None = None,
    ) -> dict[str, Any]:
        """Return the image, or its video `n`, beside its source's photograph.

        The pair alone, no fields. The photograph is the left; the page reads its
        bytes at the run's `/photo`.
        """
        _, image, origin = self.surface.rendered(
            collection, digest, flow, version, seed
        )
        video = _played(image, seed, n, f"{flow} {version} · {seed}")
        right = _side(self.surface.offered(flow), _version(version), origin, video)
        return {"left": None, "right": {"flow": flow, **right, "seed": str(seed)}}

    def read_render_image(
        self, collection: str, digest: str, flow: str, version: str, seed: int
    ) -> Response:
        """Serve the render's bytes, whole."""
        return self.surface.file_response(
            self.surface.rendered(collection, digest, flow, version, seed)[1]
        )

    def read_render_thumb(
        self, collection: str, digest: str, flow: str, version: str, seed: int
    ) -> Response:
        """Serve the render's thumbnail, made in the library's cache the first time."""
        run, image, _ = self.surface.rendered(collection, digest, flow, version, seed)
        return self.surface.file_response(
            library.thumbnail(self.surface.root, run, image), media_type="image/jpeg"
        )

    def read_bake(
        self, collection: str, digest: str, flow: str, version: str, seed: int, k: str
    ) -> dict[str, Any]:
        """Return one bake's record: its state, what it was placed on and its time."""
        return asdict(self.surface.baked(collection, digest, flow, version, seed, k)[1])

    def read_bake_image(
        self, collection: str, digest: str, flow: str, version: str, seed: int, k: str
    ) -> Response:
        """Serve a bake's image bytes, whole."""
        return self.surface.file_response(
            self.surface.bake_image(collection, digest, flow, version, seed, k)[1]
        )

    def read_bake_thumb(
        self, collection: str, digest: str, flow: str, version: str, seed: int, k: str
    ) -> Response:
        """Serve a bake's thumbnail, made in the library's cache the first time."""
        run, image = self.surface.bake_image(collection, digest, flow, version, seed, k)
        return self.surface.file_response(
            library.thumbnail(self.surface.root, run, image), media_type="image/jpeg"
        )

    def delete_render(
        self, collection: str, digest: str, flow: str, version: str, seed: int
    ) -> dict[str, Any]:
        """Delete the render, as `discard` does, while no render runs.

        The foundation's `delete_render` deletes the render, its edits, its videos,
        the images' thumbnails and the approvals its last render leaves. A render
        with videos is refused while a video session holds the collection too.
        """
        _, image, _ = self.surface.rendered(collection, digest, flow, version, seed)
        with self.surface.draft_lock:
            rendering = self.surface.rendering(collection)
            if rendering is None and takes_videos(image):
                rendering = self.surface.filming(collection)
            if rendering is not None:
                raise Refusal(
                    f"{rendering} Wait for it to end, then delete the render again."
                )
            delete_render(image)
        return {"deleted": True}


ROUTES = (
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}",
        "read_render",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/compare/{other_flow}/{other_version}/{other_seed}",
        "read_compare",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/compare/photo",
        "read_compare_photo",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/image",
        "read_render_image",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/thumb",
        "read_render_thumb",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/edit/{k}",
        "read_bake",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/edit/{k}/image",
        "read_bake_image",
    ),
    Route(
        "GET",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}/edit/{k}/thumb",
        "read_bake_thumb",
    ),
    Route(
        "DELETE",
        "/api/c/{collection}/renders/{digest}/{flow}/{version}/{seed}",
        "delete_render",
    ),
)


def mount(app: FastAPI, surface: Surface) -> None:
    """Register the images' routes on `app`, over `surface`."""
    register(app, ImageRoutes(surface), ROUTES)
