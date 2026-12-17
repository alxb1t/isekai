"""The drafts' verbs: `draft` and `discard`."""

import argparse
from functools import cache
from pathlib import Path

from isekai.foundation.discard import (
    delete_edit,
    delete_render,
    delete_video,
    takes_videos,
)
from isekai.foundation.flow import load_flow
from isekai.foundation.library import video_running
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import (
    EDIT_STEM,
    RUNS_ROOT,
    VIDEO_STEM,
    edit_at,
    rendered_at,
    video_at,
)
from isekai.interface.drafting import draft_from_image, refuse_image_drafts
from isekai.interface.verbs.common import Verb, require_tracked
from isekai.interface.wiring import Wiring
from isekai.pipeline.review import Revision


def run_draft(args: argparse.Namespace, wired: Wiring) -> int:
    """Write `args.target`'s draft from every image, or, when any is refused, none."""
    target = args.target
    images = args.images
    require_tracked([target], wired)
    flow = load_flow(target, wired.flows_dir)
    vocabulary = cache(wired.vocabulary)
    field_map = cache(lambda: wired.field_map(vocabulary()))
    refused: list[str] = []
    located: list[tuple[Path, Revision]] = []
    for image in images:
        try:
            located.append((image, rendered_at(image)))
        except Refusal as unrendered:
            refused.append(f"{image}: {unrendered}")
    answers = refuse_image_drafts(flow, located, vocabulary, field_map)
    refused += [
        f"{image}: {answer}"
        for (image, _), answer in zip(located, answers, strict=True)
        if answer is not None
    ]
    if not refused:
        for _, one in located:
            draft = draft_from_image(flow, one, vocabulary, field_map)
            print(f"draft wrote {draft.relative_to(draft.parents[3])}", file=wired.out)
    for message in refused:
        print(f"refused: {message}", file=wired.err)
    return 1 if refused else 0


def run_discard(args: argparse.Namespace, wired: Wiring) -> int:
    """Delete one render, edit or video, printing each path deleted.

    A path that is an edit's image deletes that edit, every edit made from it and
    their videos, and one that is a video's deletes that video alone. Any other path
    is a render's: it goes with its edits and videos. The owner deletes each image's
    thumbnail, the files and, for a render that was its approval's last, that
    approval; the run's files print before the thumbnails. Refused, deleting nothing,
    while a render session holds the run's runs root, as the app's delete is, and
    while a video session holds it and the delete takes a video. The app's library
    is imported here for `run_ui`'s reason: it is off `python -m isekai`'s import
    graph.
    """
    image = args.image
    if EDIT_STEM.match(image.stem):
        locate, delete = edit_at, delete_edit
    elif VIDEO_STEM.match(image.stem):
        locate, delete = video_at, delete_video
    else:
        locate, delete = rendered_at, delete_render
    try:
        run = locate(image).run
    except Refusal as unnamed:
        print(
            f"refused: {image}: {unnamed}; a render's path is "
            "<run>/<flow>/outputs/<NNN>/<seed>.png, an edit's is "
            "<run>/<flow>/outputs/<NNN>/<seed>.edit-<k>.png and a video's is "
            "<run>/<flow>/outputs/<NNN>/<seed>.video-<k>.mp4",
            file=wired.err,
        )
        return 1
    from isekai.interface.ui import render_running

    if render_running(run):
        print(
            f"refused: {image}: A render session is running. Wait for it to end, "
            "then discard the render again.",
            file=wired.err,
        )
        return 1
    if video_running(run) and takes_videos(image):
        print(
            f"refused: {image}: A video session is running. Wait for it to end, "
            "then discard it again.",
            file=wired.err,
        )
        return 1
    deleted = delete(image)
    for path in deleted.files:
        print(f"discard deleted {path.relative_to(run.path.parent)}", file=wired.out)
    for path in deleted.thumbnails:
        print(
            f"discard deleted {path.relative_to(run.path.parents[2])}", file=wired.out
        )
    return 0


def draft_arguments(parser: argparse.ArgumentParser) -> None:
    """Add `draft`'s arguments to `parser`."""
    # One target: an image's path names everything a draft needs but that.
    parser.add_argument(
        "--flow",
        dest="target",
        required=True,
        metavar="FLOW",
        help="the flow to draft; an image's own flow is a revision",
    )
    parser.add_argument(
        "images",
        nargs="+",
        type=Path,
        help="rendered images, each <run>/<flow>/outputs/<NNN>/<seed>.png",
    )
    parser.set_defaults(photos=[], runs=RUNS_ROOT)


def discard_arguments(parser: argparse.ArgumentParser) -> None:
    """Add `discard`'s arguments to `parser`."""
    parser.add_argument(
        "image",
        type=Path,
        help="a render, <run>/<flow>/outputs/<NNN>/<seed>.png, an edit's image "
        "there, <seed>.edit-<k>.png, or a video, <seed>.video-<k>.mp4",
    )
    parser.set_defaults(photos=[], runs=RUNS_ROOT)


DRAFT_ROW = Verb(
    "draft",
    "copy the approval a rendered image came from into a flow's draft",
    draft_arguments,
    run_draft,
)
DISCARD_ROW = Verb(
    "discard",
    "delete a render, an edit or a video, and what was made from it",
    discard_arguments,
    run_discard,
)
