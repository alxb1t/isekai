"""The videos' verb: `video`, which requests a video or queues a failed one again."""

import argparse
from datetime import UTC, datetime
from pathlib import Path

from isekai.foundation.refusal import Refusal
from isekai.foundation.run import RUNS_ROOT, command
from isekai.interface.verbs.common import Verb, _seed
from isekai.interface.wiring import Wiring
from isekai.pipeline.video import LEAST, LOOP_MOST, MOST, SECONDS, again, request


def run_video(args: argparse.Namespace, wired: Wiring) -> int:
    """Write or re-queue a video's record, printing it from the runs root.

    Free and local: no endpoint is used and no session opens. `--again` takes its
    video alone, and a refusal of a path's work names the path.
    e.g. `video outputs/001/42.png --prompt p` -> "video wrote …/42.video-1.json"
    """
    given = [
        name
        for name, value in (
            ("an image", args.image),
            ("--prompt", args.prompt),
            ("--motion", args.motion),
            ("--recipe", args.recipe),
            ("--edited", args.edited or None),
            ("--seed", args.seed),
            ("--seconds", args.seconds),
        )
        if value is not None
    ]
    if args.again is not None and given:
        raise Refusal(
            f"--again takes the video alone; drop {', '.join(given)} from the "
            "command, or drop --again to request a video"
        )
    target = args.image if args.again is None else args.again
    if target is None:
        asking = command("video", "<image>", "--prompt", "<text>")
        queueing = command("video", "--again", "<video>")
        raise Refusal(
            f"name an image to make a video of, `{asking}`, or a failed video, "
            f"`{queueing}`"
        )
    try:
        if args.again is None:
            done = "wrote"
            record = request(
                args.image,
                args.prompt or "",
                motion=args.motion,
                edited=args.edited,
                seed=args.seed,
                rng=wired.rng,
                now=datetime.now(UTC),
                recipe=args.recipe,
                seconds=SECONDS if args.seconds is None else args.seconds,
            ).record
        else:
            done, record = "queued again", again(target, now=datetime.now(UTC))
    except Refusal as refused:
        raise Refusal(f"{target}: {refused}") from refused
    print(f"video {done} {record.relative_to(record.parents[4])}", file=wired.out)
    return 0


def video_arguments(parser: argparse.ArgumentParser) -> None:
    """Add `video`'s arguments to `parser`."""
    # An image's path names its run, as a video's does, so no `--runs` is taken.
    parser.add_argument(
        "image",
        nargs="?",
        type=Path,
        help="the render, <run>/<flow>/outputs/<NNN>/<seed>.png, or an edit's "
        "image <seed>.edit-<k>.png",
    )
    parser.add_argument("--prompt", help="the whole prompt of the video")
    parser.add_argument(
        "--motion",
        help="the motion's name, kept as a label; it picks the recipe that holds it "
        "(default: loop-wan)",
    )
    parser.add_argument(
        "--recipe",
        help="the recipe under videos/ to request the video under, for a prompt of "
        "your own; refused beside a --motion another recipe holds",
    )
    parser.add_argument(
        "--edited",
        action="store_true",
        help="record that a person edited the prompt",
    )
    parser.add_argument(
        "--seed",
        type=_seed,
        default=None,
        help="repeat this sampling seed (default: drawn)",
    )
    parser.add_argument(
        "--seconds",
        type=int,
        default=None,
        help=f"the video's length in whole seconds, {LEAST} to {MOST}, and at most "
        f"{LOOP_MOST} for a loop (default: {SECONDS})",
    )
    parser.add_argument(
        "--again",
        type=Path,
        metavar="VIDEO",
        help="queue a failed video again, taking no other argument: "
        "<run>/<flow>/outputs/<NNN>/<seed>.video-<k>.mp4",
    )
    parser.set_defaults(photos=[], runs=RUNS_ROOT)


VIDEO_ROW = Verb(
    "video",
    "request a video of an image, or queue a failed one again, free and local",
    video_arguments,
    run_video,
)
