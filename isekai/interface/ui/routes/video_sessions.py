"""The video session routes: the hub's offer, the video dialog's quote, the session.

The quote is `render --videos`'s own, through `video_session.quoted_videos`, and
free; only the session's `POST` rents, as the verb's child in the video slot (D4).
A video taken out is named by its clip, which the verb's `--without` takes.

```
{collection, run, flow, version, seed, video}
  -> <runs>/<run>/<flow>/outputs/<NNN>/<seed>.video-<video>.mp4
```
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from isekai.boundary.gpu import keyed
from isekai.foundation.artifacts import VideoRecord
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    VIDEO_CLIP,
    VIDEO_RECORD,
    Run,
    command,
    group_of,
    is_seed,
    video_file,
)
from isekai.interface import video_session
from isekai.interface.requests import run_ids
from isekai.interface.ui import library
from isekai.interface.ui.routes.common import _strings, _whole
from isekai.interface.ui.routes.table import Route, register
from isekai.interface.ui.shapes_video import SessionVideo, VideoRow
from isekai.interface.ui.surface import Surface
from isekai.interface.ui.videos import source_edit
from isekai.pipeline.video import Video, seconds_of, segments_of

REOPEN = "close the video dialog and open it again"
NOTHING_QUEUED = "No video is queued; queue one from a render's large view."


@dataclass(frozen=True)
class _Quote:
    """A quote as the routes hold it: its folders, videos, clips out, and answer."""

    found: dict[str, Path]
    videos: list[SessionVideo]
    taken: list[Path]
    limit_s: int
    answer: dict[str, Any]


class VideoSessionRoutes:
    """The routes that offer, quote and start a video session."""

    def __init__(self, surface: Surface) -> None:
        """Hold the surface whose jobs, wiring and folders the routes read."""
        self.surface = surface

    def _held(self) -> str | None:
        """Return what holds every video session back: one running, billing, no key.

        Billing is the video project's alone: a render's alert holds no video.
        """
        if self.surface.jobs.running("video"):
            return "A video session is running."
        billing = self.surface.billing.state()["video"]
        if billing["pod"]:
            return "A video pod may still be billing."
        if (billing["volume"] or {}).get("state") == "band":
            return "The video volume may still be billing."
        if not keyed(self.surface.wired.session):
            return (
                "No RunPod key: add RUNPOD_API_KEY to .env, then start "
                f"`uv run --env-file .env {command('ui')}` again."
            )
        return None

    def _collections(self) -> list[Path]:
        """Return every collection's folder, in the Library's order."""
        shelf = library.rows(
            self.surface.root, self.surface.flows, self.surface.wired.flows_dir
        )
        return [self.surface.folder(row.name) for row in shelf if row.collection]

    def read_video_offer(self, collection: str) -> dict[str, Any]:
        """Return how many videos this collection and every other queue, and why not.

        It counts by the quote's own reading of the records; a refusal of the whole
        quote, as the verb's, is the reason beside the counts.
        """
        here = self.surface.folder(collection)
        found = video_session.found_videos(
            [one / library.RUNS for one in self._collections()], ()
        )
        counts = {
            runs.parent.name: len(one.finish) + len(one.make)
            for runs, one in found.items()
        }
        queued = counts.get(here.name, 0)
        others = sum(counts.values()) - queued
        try:
            video_session.quoted(found, self.surface.wired.session)
            idle = None if queued + others else NOTHING_QUEUED
        except Refusal as refused:
            idle = str(refused)
        return {"disabled": self._held() or idle, "queued": queued, "others": others}

    def quoted(self, names: list[str] | None, without: object) -> _Quote:
        """Return the quote of one video session over `names`, less `without`.

        With no names, every collection, in the Library's order. A row is kept while
        it holds a video or a refusal. With every video's clip on disk nothing is
        rented, so every price is 0.
        """
        if names is None:
            folders = {one.name: one for one in self._collections()}
        else:
            folders = {name: self.surface.folder(name) for name in dict.fromkeys(names)}
        taken = _taken_out(without, folders)
        made = video_session.quoted_videos(
            [one / library.RUNS for one in folders.values()],
            taken,
            self.surface.wired.session,
        )
        flows_dir = self.surface.wired.flows_dir
        rows = [
            _row(name, one, made.found[one / library.RUNS], flows_dir)
            for name, one in folders.items()
        ]
        rows = [row for row in rows if row["videos"] or row["refused"]]
        videos = [video for row in rows for video in row["videos"]]
        price = made.price
        estimate = price.estimate
        refused = next((row["refused"] for row in rows if row["refused"]), None)
        if not folders:
            idle = "Tick a collection to make its videos."
        elif not videos:
            idle = NOTHING_QUEUED
        elif estimate.capped:
            idle = (
                f"The estimate passes {video_session.VIDEO_SPEC}'s ceiling of "
                f"{price.ceiling_s}s; untick a collection."
            )
        else:
            idle = None
        free = bool(videos) and not any(one.make for one in made.found.values())
        # What the verb's hold would refuse, after the app had opened the volume.
        filmed = next(filter(None, map(self.surface.filming, folders)), None)
        answer = {
            "collections": rows,
            "estimate": {
                "seconds": estimate.seconds,
                "limit_s": estimate.limit_s,
                "boot_s": price.timing.boot_s,
                "models_s": price.timing.models_s,
                "teardown_s": price.timing.teardown_s,
                "ceiling_s": price.ceiling_s,
            },
            "price": {
                "about": 0 if free else price.at(estimate.seconds),
                "at_most": 0 if free else price.at(estimate.limit_s),
                "keep_open": 0 if free else price.keep_open,
            },
            "disabled": self._held() or filmed or refused or idle,
        }
        names_kept = {row["collection"] for row in rows}
        kept = {name: one for name, one in folders.items() if name in names_kept}
        # The verb refuses a `--without` naming no video of the roots it is given.
        roots = [(one / library.RUNS).resolve() for one in kept.values()]
        passed = [
            clip
            for clip in taken
            if any(clip.resolve().is_relative_to(root) for root in roots)
        ]
        return _Quote(kept, videos, passed, estimate.limit_s, answer)

    def post_video_quote(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Quote one video session of the named collections, its limit and its price.

        `collections` names them; absent, every collection with a video is quoted.
        `without` lists each video taken out. It rents nothing.
        """
        names = (payload or {}).get("collections")
        if names is not None and not _strings(names):
            raise Refusal(f"the quote names no list of collections; {REOPEN}")
        return self.quoted(names, (payload or {}).get("without")).answer

    def post_video_session(
        self, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Start the video session the quote of `collections` describes, or refuse.

        The quote is taken again here, so what is made is what is on disk now; a
        limit longer than the one shown, `limit_s`, or another number of videos than
        its `videos`, is refused, so nothing is spent past what the operator agreed to.
        """
        body = payload or {}
        names = body.get("collections")
        if not _strings(names) or not names:
            raise Refusal(f"the confirmation names no collections; {REOPEN}")
        quote = self.quoted(names, body.get("without"))
        if quote.answer["disabled"] is not None:
            raise Refusal(quote.answer["disabled"])
        shown, listed = body.get("limit_s"), body.get("videos")
        if not _whole(shown):
            raise Refusal(f"the confirmation names no quoted limit; {REOPEN}")
        if quote.limit_s > shown:
            raise Refusal(
                f"the quote changed since it was shown: its limit is now "
                f"{quote.limit_s}s, not {shown}s; {REOPEN}"
            )
        if not _whole(listed):
            raise Refusal(f"the confirmation names no quoted videos; {REOPEN}")
        if len(quote.videos) != listed:
            raise Refusal(
                f"the quote changed since it was shown: it now makes "
                f"{len(quote.videos)} videos, not {listed}; {REOPEN}"
            )
        job = self.surface.jobs.video(
            quote.found,
            limit=quote.limit_s,
            videos=quote.videos,
            keep_open=bool(body.get("keep_open")),
            without=quote.taken,
        )
        return {"job": job}


def _row(
    name: str, folder: Path, found: video_session.Found, flows_dir: Path
) -> VideoRow:
    """Describe one collection's part of a video quote, each video by its source."""
    sources = {
        one.run.id: one.name
        for one in library.hub(folder, (), flows_dir).sources
        if one.run is not None
    }
    held = sorted([*found.finish, *found.make], key=lambda one: _place(one[0]))
    return {
        "collection": name,
        "videos": [_listed(name, *one, sources) for one in held],
        "refused": found.refused[0] if found.refused else None,
    }


def _place(video: Video) -> tuple[str, str, str, int, int]:
    """Return where `video` stands in its row: by run, flow, version, seed, number."""
    return (video.run.id, video.flow, video.group.name, video.seed, video.k)


def _listed(
    collection: str, video: Video, body: VideoRecord, sources: Mapping[str, str]
) -> SessionVideo:
    """Return `video` as the job will hold it, `waiting`, named by its source."""
    return SessionVideo(
        collection=collection,
        run=video.run.id,
        digest=video.run.digest,
        flow=video.flow,
        version=int(video.group.name),
        seed=str(video.seed),
        video=video.k,
        edit=source_edit(body["source"]),
        name=sources.get(video.run.id, video.run.id),
        motion=body["motion"],
        state="waiting",
        message=None,
        segments=segments_of(seconds_of(body)),
    )


def _taken_out(value: object, found: Mapping[str, Path]) -> list[Path]:
    """Return the clip each entry of a quote's `without` names.

    Refuse an entry of another shape, or naming a video its collection, one of
    `found`, holds no record of, so no path the page sends reaches the disk
    unchecked.
    e.g. [{"collection": "b", "run": "0d4b…_ada", "flow": "f", "version": 1,
           "seed": "7", "video": 2}] -> [b/runs/0d4b…_ada/f/outputs/001/7.video-2.mp4]
    """
    if value is None:
        return []
    entries = value if isinstance(value, list) else [None]
    return [_clip(one, found) for one in entries]


def _clip(entry: object, found: Mapping[str, Path]) -> Path:
    """Return the clip one taken-out entry names, or refuse it."""
    named = entry if isinstance(entry, dict) else {}
    collection, run_id, flow, seed = (
        named.get(key) for key in ("collection", "run", "flow", "seed")
    )
    version, k = named.get("version"), named.get("video")
    if not (
        isinstance(collection, str)
        and isinstance(run_id, str)
        and isinstance(flow, str)
        and isinstance(seed, str)
        and _whole(version)
        and _whole(k)
    ):
        raise Refusal(f"the quote names no list of videos taken out; {REOPEN}")
    refused = Refusal(
        f"the quote takes out video {k} of {run_id}/{flow} v{version} · {seed}, "
        f"which {collection} does not hold; {REOPEN}"
    )
    if collection not in found or not is_seed(seed) or min(version, k) < 1:
        raise refused
    runs = found[collection] / library.RUNS
    run = Run(run_id, runs / run_id)
    if run_id not in run_ids(runs) or flow not in run.flows:
        raise refused
    group = group_of(run, flow, version)
    if not video_file(group, int(seed), k, VIDEO_RECORD).is_file():
        raise refused
    return video_file(group, int(seed), k, VIDEO_CLIP)


ROUTES = (
    Route("GET", "/api/c/{collection}/video-offer", "read_video_offer"),
    Route("POST", "/api/videos/quote", "post_video_quote"),
    Route("POST", "/api/videos/session", "post_video_session"),
)


def mount(app: FastAPI, surface: Surface) -> None:
    """Register the video session routes on `app`, over `surface`."""
    register(app, VideoSessionRoutes(surface), ROUTES)
