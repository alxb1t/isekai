"""`isekai render --videos`: a session of its own that makes the queued videos.

    python -m isekai render --videos <runs>… [--without <video>]…
    e.g. python -m isekai render --videos .data/b1/runs
         python -m isekai render --videos .data/b1/runs --without <…>/42.video-1.mp4

Its pod is `video/gpunit.toml`'s, its ComfyUI on `VIDEO_PORT` here, so it runs beside
a render session. Before anything is rented it holds each runs root, checks every
video, and finishes each clip already on disk, free. Its records, watchdog and
teardown are the render's, through `render.in_pod`, each record at
`<runs>/../video-sessions/<id>.json`; the video's models land over SSH once the
endpoint answers.
"""

import argparse
import contextlib
import shlex
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from isekai.boundary import gpu
from isekai.boundary.comfy import ComfyTransport, TransportFailure, read_runtime
from isekai.boundary.ffmpeg import Codec, UnfinishableClip
from isekai.boundary.gpu import Pod, Seams, land_models
from isekai.foundation.artifacts import (
    VIDEO_SESSIONS,
    Runtime,
    SessionPlan,
    VideoRecord,
)
from isekai.foundation.library import video_hold
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY, command
from isekai.foundation.video import load_recipe
from isekai.interface.plan import (
    Estimate,
    Timing,
    estimate_videos,
    load_timing,
    recent_videos,
    weight_of,
)
from isekai.interface.progress import Steps
from isekai.interface.render import (
    PodBody,
    Record,
    Records,
    _limit,
    in_pod,
    in_runs,
    watched,
)
from isekai.interface.requests import again
from isekai.interface.wiring import Wiring
from isekai.pipeline.video import (
    Video,
    fail,
    finish,
    keep,
    last_frame,
    sample,
    seconds_of,
    source_of,
    videos_of,
)

VIDEO = gpu.VIDEO_PROJECT
# The spec's name, as a refusal names it.
VIDEO_SPEC = "video/gpunit.toml"
# The local side of `video/gpunit.toml`'s port; a test holds the two equal.
VIDEO_PORT = 8189
# How a remedy names gpunit's commands for `video/gpunit.toml`.
VIDEO_GPUNIT = "uv run --directory video --env-file ../.env gpunit"
# The manifest the image's fetcher lands for a video session.
VIDEO_MODELS = REPOSITORY / "config" / "video_models.json"


@dataclass(frozen=True)
class Asked:
    """What the verb names beside its runs roots: requests, `--without`, limit, id."""

    requests: list[str]
    without: list[Path]
    limit: int | None
    session: str | None


def run_video_session(
    args: argparse.Namespace, wired: Wiring, seams: Seams | None = None
) -> int:
    """Run one video session and return its exit status.

    0 every video made, or nothing to make · 1 a video failed or a refusal · the
    rest as `render.run_session`'s. Every refusal reaches the collection's log too.
    """
    seams = wired.session if seams is None else seams
    asked = Asked(
        list(args.requests),
        list(getattr(args, "without", None) or []),
        getattr(args, "limit", None),
        getattr(args, "session", None),
    )

    def body(roots: list[Path], logged: Wiring, steps: Steps) -> int:
        return _session(roots, asked, logged, seams, steps)

    return in_runs(
        args, wired, lambda once: again(once, asked.without, videos=True), body
    )


def _session(
    roots: list[Path], asked: Asked, wired: Wiring, seams: Seams, steps: Steps
) -> int:
    retry = again(roots, asked.without, videos=True)
    if asked.requests:
        raise Refusal(
            f"{asked.requests[0]} names images, and --videos makes the queued videos "
            f"alone; render the images apart, and the videos with `{retry}`"
        )
    _ready(seams)
    ceiling_s = gpu.bounds(VIDEO).ceiling_s
    _limit(asked.limit, ceiling_s, VIDEO_SPEC)
    with contextlib.ExitStack() as held:
        for runs in roots:
            held.enter_context(video_hold(_collection(runs)))
        found = _found(roots, asked.without)
        found.refused.extend(_unreadable(found.make, seams.codec))
        for message in found.refused:
            print(f"refused: {message}", file=wired.err)
        if found.refused:
            return 1
        total = len(found.finish) + len(found.make)
        for video, body in found.finish:
            try:
                finish(video, body, seams.codec, now=datetime.now(UTC))
            except (Refusal, OSError) as fault:
                keeping = again(roots, [*asked.without, video.clip], videos=True)
                raw = " ".join(shlex.quote(str(one)) for one in video.raws(body))
                why = (
                    f"{video.clip} was not finished ({fault}), so nothing was "
                    f"rented; `{keeping}` keeps it out of the session, or deleting "
                    f"{raw} lets a session render the video again"
                )
                # A clip no codec can finish has its line; a disk fault has none.
                if isinstance(fault, UnfinishableClip):
                    steps.unmade(_made(video), total, why)
                raise Refusal(why) from None
            print(f"made {video.clip}", file=wired.err)
            steps.image(_made(video), total, video.run.path.parent)
        if not found.make:
            left = "nothing left to render" if found.finish else "nothing queued"
            print(f"{left}; nothing was rented", file=wired.err)
            return 0
        rented = Rented(found.make, total, retry, ceiling_s)
        return _rented(rented, asked, wired, seams, steps)


def _ready(seams: Seams) -> None:
    """Refuse while the video port answers, or no codec can finish a clip."""
    if seams.busy(VIDEO_PORT):
        raise Refusal(
            f"127.0.0.1:{VIDEO_PORT} already answers, so a video session may be "
            f"running; lsof -iTCP:{VIDEO_PORT} -sTCP:LISTEN shows what holds it"
        )
    seams.codec.check()


@dataclass(frozen=True)
class Price:
    """A video pod's estimate, its figures, its ceiling, and its dollars an hour.

    The hour holds the pod at `video/gpunit.toml`'s `max_hourly` and the volume at
    `config/render.json`'s rate; `keep_open` is the volume's window kept after.
    """

    estimate: Estimate
    timing: Timing
    ceiling_s: int
    hourly: float
    keep_open: float

    def at(self, seconds: float) -> float:
        """Return what `seconds` of the session cost.

        e.g. 1800 at 1.2 an hour -> 0.6
        """
        return seconds / 3600 * self.hourly


def priced(videos: Sequence[tuple[Video, VideoRecord]], ceiling_s: int) -> Price:
    """Return the price of a video pod making `videos`, each with its record (D26).

    Each runs root's weight, its videos' seconds in 5 s segments and none under one,
    takes its recorded median a segment or `per_video_s`; the verb and the app's
    quote both price here.
    """
    timing = load_timing()
    held: defaultdict[Path, float] = defaultdict(float)
    for video, body in videos:
        held[video.run.path.parent] += weight_of(seconds_of(body))
    guess = estimate_videos(
        held, {runs: recent_videos(runs) for runs in held}, timing, ceiling_s
    )
    bound = gpu.bounds(VIDEO)
    if bound.max_hourly is None or bound.volume_ceiling_s is None:
        raise Refusal(
            f"{VIDEO_SPEC} sets no max_hourly or volume_ceiling, so no price is a "
            f"bound; restore them with `git checkout -- {VIDEO_SPEC}`"
        )
    return Price(
        guess,
        timing,
        ceiling_s,
        bound.max_hourly + timing.volume_rate,
        bound.volume_ceiling_s / 3600 * timing.volume_rate,
    )


@dataclass(frozen=True)
class Quoted:
    """What a video session over some runs roots would do, by root, and its price."""

    found: dict[Path, "Found"]
    price: Price


def quoted_videos(
    roots: Sequence[Path], without: Sequence[Path], seams: Seams
) -> Quoted:
    """Return the quote of one video session over `roots`, less `without`, free.

    It refuses what the verb refuses before it reads a video, and holds each root's
    refusals beside its videos; only the videos to make are priced.
    """
    return quoted(found_videos(roots, without), seams)


def found_videos(roots: Sequence[Path], without: Sequence[Path]) -> dict[Path, "Found"]:
    """Return each root's videos to finish or make, less `without`, and refusals."""
    return {
        runs: _found(
            [runs],
            [one for one in without if one.resolve().is_relative_to(runs.resolve())],
        )
        for runs in roots
    }


def quoted(found: dict[Path, "Found"], seams: Seams) -> Quoted:
    """Return the quote of `found`, refused while the port or the codec refuses."""
    _ready(seams)
    made = [pair for one in found.values() for pair in one.make]
    return Quoted(found, priced(made, gpu.bounds(VIDEO).ceiling_s))


def _collection(runs: Path) -> Path:
    """Return the folder `runs` sits in, the one the guards of a delete ask.

    e.g. `.` named from inside <lib>/b/runs -> <lib>/b
    """
    return runs.absolute().parent


@dataclass(frozen=True)
class Found:
    """The videos a session finishes free and makes, and every refusal of them."""

    finish: list[tuple[Video, VideoRecord]]
    make: list[tuple[Video, VideoRecord]]
    refused: list[str]


def _found(roots: Sequence[Path], without: Sequence[Path]) -> Found:
    """Return every video of `roots` to finish or make, less `without`, checked.

    One to finish has every raw file it calls for on disk, whatever its outcome; one
    to make is queued and short of one. Every record is read; a `--without` naming
    neither, a source gone or changed and a queued video's changed recipe are refused.
    """
    refused: list[str] = []
    finishing: list[tuple[Video, VideoRecord]] = []
    making: list[tuple[Video, VideoRecord]] = []
    for runs in roots:
        for video in videos_of(runs):
            try:
                body = video.read()
            except Refusal as unread:
                refused.append(str(unread))
                continue
            if all(raw.is_file() for raw in video.raws(body)):
                finishing.append((video, body))
            elif body["outcome"] == "queued":
                making.append((video, body))
    named = {path.resolve() for path in without}
    clips = {video.clip.resolve() for video, _ in [*finishing, *making]}
    refused += [
        f"--without {path} names no video this session finishes or makes; give a "
        "queued video's <runs>/<run-id>/<flow>/outputs/<NNN>/<seed>.video-<k>.mp4"
        for path in without
        if path.resolve() not in clips
    ]
    finishing = [one for one in finishing if one[0].clip.resolve() not in named]
    making = [one for one in making if one[0].clip.resolve() not in named]
    for video, body in [*finishing, *making]:
        try:
            source_of(video, body)
        except Refusal as gone:
            refused.append(str(gone))
    refused += [stale for one in making if (stale := _stale(*one))]
    return Found(finishing, making, refused)


def _unreadable(making: Sequence[tuple[Video, VideoRecord]], codec: Codec) -> list[str]:
    """Return why each chain to resume has a kept segment no codec can read, free.

    A later segment starts from the last frame of the one before, so a clip that
    cannot be read is found here, before a pod is rented, and not in its body.
    e.g. 42.video-1.raw-1.mp4 kept but undecodable -> "...; delete it ..."
    """
    refused: list[str] = []
    for video, body in making:
        raws = video.raws(body)
        first = next((n for n, raw in enumerate(raws) if not raw.is_file()), 0)
        if first == 0:
            continue
        kept = raws[first - 1]
        try:
            last_frame(kept, codec, body["size"])
        except Refusal as unread:
            refused.append(
                f"{video.clip.name}: {unread}; delete {shlex.quote(str(kept))} and "
                "the segments after it, and a session makes them again"
            )
    return refused


def _stale(video: Video, body: VideoRecord) -> str | None:
    """Return why `video`'s recipe refuses it, or None while it is the one requested."""
    try:
        digest = load_recipe(body["recipe"]).digest
    except Refusal as unknown:
        return f"{video.clip.name}: {unknown}"
    if digest == body["recipe_digest"]:
        return None
    discarding = command("discard", shlex.quote(str(video.clip.absolute())))
    return (
        f"{video.clip.name}: the recipe {body['recipe']} has changed since the video "
        f"was requested; run `{discarding}`, then request it anew"
    )


def _made(video: Video) -> dict[str, object]:
    """Return what a video's line names: a render's image fields, and its number."""
    return {
        "run": video.run.id,
        "digest": video.run.digest,
        "flow": video.flow,
        "version": int(video.group.name),
        "seed": str(video.seed),
        "video": video.k,
    }


@dataclass(frozen=True)
class Rented:
    """The rented half's work: videos to make with records, the retry, the ceiling."""

    videos: list[tuple[Video, VideoRecord]]
    total: int
    retry: str
    ceiling_s: int


def _rented(
    work: Rented, asked: Asked, wired: Wiring, seams: Seams, steps: Steps
) -> int:
    """Return the exit of a video pod making `work`'s videos, quoted first.

    The limit is `--limit`, or the estimate's; the price is at `video/gpunit.toml`'s
    `max_hourly` with the volume's rate, about at the estimate and at most at the limit.
    """
    made = [video for video, _ in work.videos]
    held: dict[Path, list[Video]] = {}
    for video in made:
        held.setdefault(video.run.path.parent, []).append(video)
    price = priced(work.videos, work.ceiling_s)
    guess = price.estimate
    limit = asked.limit or guess.limit_s
    print(f"session limit {limit}s", file=wired.err)
    print(
        f"{len(made)} video(s), about {round(guess.seconds / 60)} min and "
        f"${price.at(guess.seconds):.2f}, at most ${price.at(limit):.2f}",
        file=wired.err,
    )
    if guess.seconds > limit:
        print(
            f"the estimate is above the {limit}s limit, so the session ends before "
            "every video is made; the rest stay queued",
            file=wired.err,
        )
    names = [_collection(runs).name for runs in held]
    record = Records(
        {
            runs: Record(
                _collection(runs) / VIDEO_SESSIONS,
                asked.session,
                limit,
                Counter(video.flow for video in videos),
                planned=_planned(videos),
                others=[name for name in names if name != _collection(runs).name],
                order=names,
            )
            for runs, videos in held.items()
        }
    )
    steps.record = record
    ended = (
        f"the session reached its {limit}s limit; videos so far are kept, and in a "
        f"new session `{work.retry}` makes only the rest"
    )
    body = make_videos(
        made,
        total=work.total,
        retry=work.retry,
        codec=seams.codec,
        steps=steps,
        wired=wired,
    )
    with watched(limit, ended, seams=seams, record=record, wired=wired):
        return video_pod(
            limit=limit,
            retry=work.retry,
            body=body,
            wired=wired,
            seams=seams,
            steps=steps,
            record=record,
        )


def _planned(videos: Sequence[Video]) -> list[SessionPlan]:
    """Return what `videos` plan for each run and flow, by the run's digest.

    e.g. two videos of run 0d4b…'s flow f
         -> [{"digest": "0d4b…", "flow": "f", "images": 2}]
    """
    found = Counter((video.run.digest, video.flow) for video in videos)
    return [
        {"digest": digest, "flow": flow, "images": n}
        for (digest, flow), n in found.items()
    ]


def video_pod(
    *,
    limit: int,
    retry: str,
    body: PodBody,
    wired: Wiring,
    seams: Seams,
    steps: Steps,
    record: Records,
) -> int:
    """Return the exit of `body` on a video pod, run once the video's models landed.

    The pod steps `ready` when the endpoint answers, then `models` `starting`, then
    `done`. When no try lands them `models` steps `failed` and the session ends,
    refused, naming `retry`.
    """

    def say(line: str) -> None:
        print(line, file=wired.err)

    def landed(session: Pod, client: ComfyTransport, server: str) -> bool:
        steps.step("pod", "ready")
        steps.step("models", "starting")
        try:
            land_models(
                session.ssh,
                VIDEO_MODELS.read_bytes(),
                say,
                run=seams.ssh_run,
                pause_s=seams.retry_s,
            )
        except Refusal as refused:
            steps.step("models", "failed")
            raise Refusal(f"{refused}; `{retry}` lands them in a new session") from None
        steps.step("models", "done")
        return body(session, client, server)

    return in_pod(
        VIDEO,
        limit=limit,
        gpunit_cli=VIDEO_GPUNIT,
        failed="a video failed; the collection's log names it",
        body=landed,
        wired=wired,
        seams=seams,
        steps=steps,
        record=record,
    )


def make_videos(
    videos: Sequence[Video],
    *,
    total: int,
    retry: str,
    codec: Codec,
    steps: Steps,
    wired: Wiring,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> PodBody:
    """Return the body that makes `videos` in turn, each finished as it lands.

    A chain's segments run in turn, each kept before it is read. A video the endpoint
    fails, in any segment, is recorded `failed`, one a transient failure stops
    stays queued, and either has the endpoint asked again; one whose finish fails
    keeps its raw file and stays queued. Each has a line saying why, goes on to the
    next video, and the body says something failed. An endpoint that no longer
    answers, or a disk that takes no clip or record, ends the session, naming
    `retry`, and the videos after it stay queued.
    """

    def say(line: str) -> None:
        print(line, file=wired.err)

    def answered(client: ComfyTransport) -> Runtime:
        try:
            return read_runtime(client)
        except Refusal as silent:
            raise Refusal(
                f"the endpoint no longer answers ({silent}); every video not yet "
                f"made stays queued, and `{retry}` makes them in a new session"
            ) from None

    def unwritten(said: str, fault: OSError) -> Refusal:
        return Refusal(
            f"{said} ({fault}), so the session ends; free the disk, and `{retry}` "
            "makes every video not yet made"
        )

    def unmade(video: Video, why: str) -> None:
        say(f"refused: {why}")
        steps.unmade(_made(video), total, why)

    def not_sampled(video: Video, record: VideoRecord, refused: Refusal) -> None:
        if isinstance(refused, TransportFailure) and refused.kind == "transient":
            unmade(
                video,
                f"{video.clip}: {refused}; it stays queued, and `{retry}` "
                "makes it in a new session",
            )
            return
        try:
            fail(video, record, str(refused), now=now())
        except OSError as fault:
            raise unwritten(
                f"{video.clip}: {refused}; it could not be recorded failed", fault
            ) from None
        unmade(video, f"{video.clip}: {refused}; it is recorded failed")

    def body(session: Pod, client: ComfyTransport, server: str) -> bool:
        ran_on = answered(client)
        failed = False
        for video in videos:
            kept, refused = _segments(
                client,
                video,
                video.read(),
                ran_on,
                codec=codec,
                unwritten=unwritten,
                say=say,
                steps=steps,
            )
            if refused is not None:
                not_sampled(video, kept, refused)
                failed = True
                ran_on = answered(client)
                continue
            try:
                finish(video, kept, codec, now=now())
            except UnfinishableClip as fault:
                unmade(video, f"{video.clip} was not finished ({fault})")
                failed = True
                continue
            except (Refusal, OSError) as fault:
                names = ", ".join(raw.name for raw in video.raws(kept))
                unmade(
                    video,
                    f"{video.clip} was not finished ({fault}); its clip is "
                    f"kept as {names}, and `{retry}` finishes it free",
                )
                failed = True
                continue
            say(f"made {video.clip}")
            steps.image(_made(video), total, video.run.path.parent)
        return failed

    return body


def _segments(
    client: ComfyTransport,
    video: Video,
    record: VideoRecord,
    ran_on: Runtime,
    *,
    codec: Codec,
    unwritten: Callable[[str, OSError], Refusal],
    say: Callable[[str], None],
    steps: Steps,
) -> tuple[VideoRecord, Refusal | None]:
    """Return the record as its segments left it, and the refusal that stopped one.

    Each segment from the first not kept is sampled from the last frame of the one
    before, read once it is kept, or from the still for the first, and kept (D4). A
    disk that takes no clip or record ends the session, by `unwritten`. A chain
    says each segment before it is asked for: on stderr by `say`, by a line of `steps`.
    e.g. a 10 s video holding raw-1 -> (its record once raw-2 is kept, None)
    """
    raws = video.raws(record)
    first = next(
        (n for n, raw in enumerate(raws, start=1) if not raw.is_file()),
        len(raws) + 1,
    )
    for n in range(first, len(raws) + 1):
        raw = raws[n - 1]
        if len(raws) > 1:
            say(f"segment {n}/{len(raws)}")
            steps.segment(_made(video), n, len(raws))
        try:
            start = last_frame(raws[n - 2], codec, record["size"]) if n > 1 else None
            sampled = sample(client, video, record, segment=n, start=start)
        except Refusal as refused:
            return record, refused
        try:
            record = keep(video, record, sampled, ran_on, segment=n)
        except OSError as fault:
            lost = (
                f"its clip is kept as {raw.name}"
                if raw.is_file()
                else "its paid clip is lost"
            )
            raise unwritten(
                f"{video.clip} could not be kept, and {lost}", fault
            ) from None
    return record, None
