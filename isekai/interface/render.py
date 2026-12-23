"""`isekai render`: one whole render session on a rented GPU, torn down on every exit.

    python -m isekai render <runs>… [<flow>=<count|source> ...]
    e.g. python -m isekai render .data/b1/runs
         python -m isekai render .data/b1/runs .data/b2/runs
         python -m isekai render .data/b1/runs summon-anime-wai=1 conjure-anime-wai=1
         python -m isekai render .data/b1/runs control-anime-wai=summon-anime-wai
         python -m isekai render .data/b1/runs --without .data/b1/runs/<run-id>/<flow>

With no request, every approval short of its count renders what it lacks, in each
collection named, less each `--without`, on one pod. A count draws that many seeds;
a source flow renders its latest seeds again; a request takes one collection, and
no `--without`. A source rendered by count
in the same line goes first, in the same session. Output is shown and appended to
each collection's log, `<runs>/../log.txt` (D36); with `--progress json` the prose
goes to stderr alone, which the caller keeps, as the app's job does. Once the pod
is asked for, each collection keeps the session's record at
`<runs>/../sessions/<id>.json`.
"""

import argparse
import contextlib
import dataclasses
import fcntl
import functools
import io
import re
import signal
import threading
import time
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NamedTuple, TextIO

from isekai.boundary import gpu
from isekai.boundary.civitai import MODELS_ROOT, landing_input, unkeyed
from isekai.boundary.comfy import ComfyTransport, read_runtime
from isekai.boundary.gpu import Seams
from isekai.boundary.pod_start import HOLD_SECONDS as HOLD_SECONDS
from isekai.foundation.artifacts import (
    SESSION_FILE,
    SESSIONS,
    SessionPlan,
    SessionRecord,
    create,
    replace,
    session_id,
)
from isekai.foundation.civitai import CivitaiFile
from isekai.foundation.flow import tracked_flows
from isekai.foundation.library import UNSUPPORTED
from isekai.foundation.library import record_running as record_running
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY
from isekai.interface.plan import (
    FLOOR_S,
    Edits,
    Line,
    Quote,
    _images,
    _plan,
    civitai_of,
    edits_of,
    estimated,
    load_timing,
    short,
)

# These moved to `plan.py` and stay importable from here.
from isekai.interface.plan import NOTHING_SHORT as NOTHING_SHORT
from isekai.interface.plan import RECENT as RECENT
from isekai.interface.plan import RENDER_CONFIG as RENDER_CONFIG
from isekai.interface.plan import Estimate as Estimate
from isekai.interface.plan import Short as Short
from isekai.interface.plan import Timing as Timing
from isekai.interface.plan import Work as Work
from isekai.interface.plan import _unready as _unready
from isekai.interface.plan import edit_records as edit_records
from isekai.interface.plan import estimate as estimate
from isekai.interface.plan import pending_edits as pending_edits
from isekai.interface.plan import recent as recent
from isekai.interface.plan import recent_edits as recent_edits

# The tests import `_Images` and `progress_line` from here.
from isekai.interface.progress import ARGUMENT, FORMAT, Steps
from isekai.interface.progress import _Images as _Images
from isekai.interface.progress import progress_line as progress_line
from isekai.interface.requests import (
    Generate,
    _asked,
    _edit_argv,
    _taken,
    again,
    in_session_sources,
    parse_request,
    run_ids,
)

# `ui/jobs.py` and a test import `without_flags` from here.
from isekai.interface.requests import without_flags as without_flags
from isekai.interface.wiring import Wiring

# The port `gpunit.toml` forwards, on both sides; a test holds the two equal.
PORT = 8188
# How a remedy names gpunit's commands for the render's `gpunit.toml`.
GPUNIT = "uv run --env-file .env gpunit"
# gpunit's exit for a create whose answer was lost.
LOST_EXIT = 3
# gpunit's exits for a refusal with a kind, and how the terminal and the drawer name it.
REFUSALS = {4: "no card in stock", 5: "no card fits max_hourly / vram_gb"}

# The bare command a gpunit refusal names: a verb, or `volume` and its action.
REMEDY = re.compile(r"run gpunit ([a-z]+(?: up| down)?)")


class _Tee(io.TextIOBase):
    """Write to the terminal's stream and the collection's log alike."""

    def __init__(self, *streams: TextIO) -> None:
        """Write to each of `streams`."""
        self._streams = streams

    def write(self, text: str) -> int:
        """Write `text` to every stream."""
        for stream in self._streams:
            stream.write(text)
            stream.flush()
        return len(text)


def await_endpoint(
    client: ComfyTransport, server: str, wait_s: float, poll_s: float
) -> None:
    """Return once the endpoint reports itself; refuse after `wait_s` with no answer.

    The tunnel and ComfyUI come up after the pod does, so a failed ask is asked again.
    """
    deadline = time.monotonic() + wait_s
    while True:
        try:
            read_runtime(client)
            return
        except Refusal:
            if time.monotonic() >= deadline:
                raise Refusal(
                    f"{server}/system_stats did not answer within {wait_s:g}s"
                ) from None
            time.sleep(poll_s)


def _utc(moment: datetime) -> str:
    """Return `moment` as the record spells a time, e.g. 2026-10-24T09:12:00Z."""
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class Record:
    """A session's record in `folder`, written whole at each change once opened.

    Nothing is written before `open`, so a session refused before renting leaves
    no record (D2).
    """

    def __init__(
        self,
        folder: Path,
        given: str | None,
        limit: int,
        asked: Mapping[str, int],
        *,
        planned: Sequence[SessionPlan] = (),
        others: Sequence[str] = (),
        order: Sequence[str] = (),
    ) -> None:
        """Name the record by `given`, else by its start, once it opens.

        `others` names the session's other collections; a session of one has none.
        `order` names all collections in traversal order, including this one.
        """
        self._folder = folder
        self._given = given
        # Where the record is, once open: the one sign it is written.
        self._path: Path | None = None
        self._held: TextIO | None = None
        self._body: SessionRecord = {
            "schema": SESSION_FILE.schema,
            "id": "",
            "started": "",
            "ended": None,
            "limit": limit,
            "asked": dict(asked),
            "planned": list(planned),
            "steps": {},
            "images": [],
            "outcome": "running",
            "message": None,
        }
        if others:
            self._body["collections"] = list(others)
        if order:
            self._body["collection_order"] = list(order)

    def open(self, started: datetime | None = None) -> None:
        """Write the record as running, started now unless `started` is given."""
        started = started or datetime.now(UTC)
        name = self._given or session_id(started)
        self._body["id"], self._body["started"] = name, _utc(started)
        path = self._folder / f"{name}.json"
        self._folder.mkdir(parents=True, exist_ok=True)
        self._held = path.with_suffix(".lock").open("a")
        try:
            fcntl.flock(self._held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            create(path, SESSION_FILE, self._body)
        except (BlockingIOError, FileExistsError):
            self.close()
            raise Refusal(
                f"session {name} already exists; choose another --session id "
                "or wait until the next second and render again"
            ) from None
        except OSError as failure:
            self.close()
            if failure.errno not in UNSUPPORTED:
                raise
            raise Refusal(
                f"{self._folder} cannot hold a session record: its filesystem has "
                f"no hard links or file locks ({failure.strerror}); keep the "
                "collection on a disk with both, such as the default .data/, and "
                "render again"
            ) from None
        except BaseException:
            self.close()
            raise
        self._path = path

    def close(self) -> None:
        """Release the process's liveness lock without inventing an outcome."""
        if self._held is not None:
            self._held.close()
            self._held = None

    def withdraw(self) -> None:
        """Delete the record this process opened, and release its lock."""
        if self._path is not None:
            self._path.unlink(missing_ok=True)
            self._path = None
        self.close()

    def step(self, step: str, state: str) -> None:
        """Record `step` at `state`."""
        self._body["steps"][step] = state
        self._write()

    def image(self, item: Mapping[str, Any]) -> None:
        """Record the image a `generate` line landed."""
        self._body["images"].append(
            {
                "digest": item["digest"],
                "flow": item["flow"],
                "version": item["version"],
                "seed": item["seed"],
            }
        )
        self._write()

    def end(self, outcome: str, message: str | None = None) -> None:
        """Record the session ended at `outcome`."""
        self._body["ended"] = _utc(datetime.now(UTC))
        self._body["outcome"] = outcome
        self._body["message"] = message
        self._write()

    def _write(self) -> None:
        if self._path is not None:
            replace(self._path, SESSION_FILE, self._body)


class Records:
    """A session's records, one per collection it renders, all of one id.

    The pod's and the teardown's steps and the outcome reach every record; an
    image reaches its own collection's alone.
    """

    def __init__(self, held: Mapping[Path, Record]) -> None:
        """Keep a record per runs root."""
        self._held = dict(held)
        # Why the session is ending, when the watchdog ends it.
        self.note: str | None = None

    def open(self) -> None:
        """Write every record as running, or none: a refused one withdraws the rest."""
        started = datetime.now(UTC)
        opened: list[Record] = []
        try:
            for record in self._held.values():
                record.open(started)
                opened.append(record)
        except BaseException:
            for record in opened:
                record.withdraw()
            raise

    def close(self) -> None:
        """Release every record's lock."""
        for record in self._held.values():
            record.close()

    def step(self, step: str, state: str) -> None:
        """Record `step` at `state` in every record."""
        for record in self._held.values():
            record.step(step, state)

    def image(self, item: Mapping[str, Any], runs: Path) -> None:
        """Record the image a `generate` line over `runs` landed, in its record."""
        self._held[runs].image(item)

    def end(self, outcome: str, message: str | None = None) -> None:
        """Record the session ended at `outcome` in every record."""
        for record in self._held.values():
            record.end(outcome, message)


def run_session(
    args: argparse.Namespace,
    wired: Wiring,
    generate: Generate,
    seams: Seams | None = None,
) -> int:
    """Run one render session and return its exit status.

    0 every flow rendered · 1 a flow failed or a refusal · 3 the create's answer
    was lost · 4 no card in stock · 5 no card fits · 128+n a signal ended it.
    Every refusal reaches the collection's log too, through the caller under
    `--progress json`.
    """
    seams = wired.session if seams is None else seams
    without = list(getattr(args, "without", None) or [])

    def body(roots: list[Path], logged: Wiring, steps: Steps) -> int:
        return _session(
            roots,
            list(args.requests),
            without,
            getattr(args, "limit", None),
            getattr(args, "session", None),
            logged,
            generate,
            seams,
            steps,
        )

    return in_runs(args, wired, lambda once: again(once, _taken(once, without)), body)


# What a session does in its runs roots, on the teed wiring and its steps -> its exit.
RunsBody = Callable[[list[Path], Wiring, Steps], int]


def in_runs(
    args: argparse.Namespace,
    wired: Wiring,
    retry: Callable[[list[Path]], str],
    body: RunsBody,
) -> int:
    """Return `body`'s exit over `args.runs`, its output teed to each `log.txt`.

    A runs root that is no directory, or one named twice, is refused first; the
    second names `retry`'s command over each root once. A `Refusal` from `body`
    is printed, and exits 1.
    """
    roots = [Path(runs) for runs in args.runs]
    for runs in roots:
        if not runs.is_dir():
            print(
                f"refused: {runs} is not a directory; give the collection's runs/",
                file=wired.err,
            )
            return 1
    once = list(dict.fromkeys(runs.resolve() for runs in roots))
    if len(once) < len(roots):
        try:
            rerun = retry(once)
        except Refusal as refused:
            print(f"refused: {refused}", file=wired.err)
            return 1
        print(
            f"refused: a collection's runs/ is named twice; name each once: `{rerun}`",
            file=wired.err,
        )
        return 1
    json_lines = getattr(args, "progress", None) == FORMAT
    with contextlib.ExitStack() as held:
        logged = wired
        # Under `--progress json` stdout is the caller's channel and stderr its
        # log; teeing here too would write every line twice.
        if not json_lines:
            logs = [
                held.enter_context(
                    (runs.parent / "log.txt").open("a", encoding="utf-8")
                )
                for runs in roots
            ]
            logged = dataclasses.replace(
                wired, out=_Tee(wired.out, *logs), err=_Tee(wired.err, *logs)
            )
        # On the teed stream, so each `generate` line reaches the log as well.
        steps = Steps(logged.out, json_lines)
        try:
            return body(roots, logged, steps)
        except Refusal as refused:
            print(f"refused: {refused}", file=logged.err)
            return 1


def _limit(asked: int | None, ceiling_s: int, spec: str = "gpunit.toml") -> None:
    """Refuse a `--limit` above `spec`'s `ceiling_s` or below the floor, naming it."""
    if asked is None:
        return
    if asked > ceiling_s:
        raise Refusal(
            f"--limit {asked}s is above {spec}'s ceiling of {ceiling_s}s; give "
            f"at most --limit {ceiling_s}, or none to have it estimated"
        )
    if asked < FLOOR_S:
        raise Refusal(
            f"--limit {asked}s ends before a pod held for diagnosis stops, at "
            f"{FLOOR_S}s; give at least --limit {FLOOR_S}, or none to have it estimated"
        )


def quote(
    roots: Sequence[Path], wired: Wiring, without: Collection[Path] = ()
) -> Quote:
    """Return the quote for one session over what each of `roots` is short of.

    As the session would: one boot over every collection's images and pending
    edits less each `<runs>/<run-id>/<flow>` in `without`, and the landing of the
    Civitai files their choices name, priced at `gpunit.toml`'s `max_hourly`, which
    gpunit refuses a card above, with the volume at `config/render.json`'s rate (D26).
    """
    bound = gpu.bounds(REPOSITORY)
    if bound.max_hourly is None or bound.volume_ceiling_s is None:
        raise Refusal(
            "gpunit.toml sets no max_hourly or volume_ceiling, so no price is a "
            "bound; restore them with `git checkout -- gpunit.toml`"
        )
    timing = load_timing()
    ids = {runs: run_ids(runs) for runs in roots}
    found = {runs: short(runs, ids[runs], wired, without) for runs in roots}
    tracked = tracked_flows(wired.flows_dir)
    held = {runs: edits_of(runs, ids[runs], tracked, without) for runs in roots}
    shorts = {
        runs: one
        for runs, one in found.items()
        if one.lines or one.refused or held[runs].count
    }
    work = [(runs, ids[runs], one.images) for runs, one in shorts.items()]
    pending_count = {runs: held[runs].count for runs in shorts}
    files = civitai_of([line for one in shorts.values() for line in one.lines], wired)
    guess = estimated(work, timing, bound.ceiling_s, pending_count, landing=bool(files))
    hourly = bound.max_hourly + timing.volume_rate
    keyless = files and gpu.civitai_key(wired.session) is None
    return Quote(
        shorts,
        held,
        guess,
        timing,
        bound.ceiling_s,
        about=guess.seconds / 3600 * hourly,
        at_most=guess.limit_s / 3600 * hourly,
        keep_open=bound.volume_ceiling_s / 3600 * timing.volume_rate,
        landing_s=timing.style_models_s if files else 0.0,
        unkeyed=unkeyed([file.dest for file in files]) if keyless else None,
    )


class Landing(NamedTuple):
    """The Civitai files a session lands, and the link granted each, in order."""

    files: tuple[CivitaiFile, ...]
    links: tuple[str, ...]


def civitai_links(files: Sequence[CivitaiFile], seams: Seams) -> Landing:
    """Return the link Civitai grants each of `files`; with none, read no key."""
    if not files:
        return Landing((), ())
    key = gpu.civitai_key(seams)
    if key is None:
        raise Refusal(unkeyed([file.dest for file in files]))
    return Landing(tuple(files), tuple(seams.ask_link(file, key) for file in files))


def _session(
    roots: list[Path],
    texts: list[str],
    without: list[Path],
    asked: int | None,
    given: str | None,
    wired: Wiring,
    generate: Generate,
    seams: Seams,
    steps: Steps,
) -> int:
    requests = [parse_request(text) for text in texts]
    if requests and without:
        raise Refusal(
            "--without takes a run's flow out of what each approval lacks, and a "
            "request names what renders; give one or the other"
        )
    deferred = in_session_sources(requests)
    taken = _taken(roots, without)
    retry = again(roots, taken)
    if requests and len(roots) > 1:
        raise Refusal(
            f"{requests[0]} renders one collection's runs; render each collection "
            f"apart, or what every one lacks with `{retry}`"
        )
    ceiling_s = gpu.bounds(REPOSITORY).ceiling_s
    _limit(asked, ceiling_s)
    timing = load_timing()
    ids = {runs: run_ids(runs) for runs in roots}

    # Free work first: every prompt is assembled, and every source and pending edit
    # checked, before anything is rented. A request names renders and runs no edit.
    free = dataclasses.replace(wired, client=None, image=None, out=steps.child())
    verb = ["generate", *steps.flag]
    edits: dict[Path, Edits] = {}
    if requests:
        (runs,) = roots
        lines = _asked(
            runs, ids[runs], requests, deferred, free, verb, generate=generate
        )
        if lines is None:
            return 1
    else:
        lines: list[Line] = []
        refused = False
        tracked = tracked_flows(wired.flows_dir)
        for runs in roots:
            found = short(runs, ids[runs], wired, taken)
            for message in found.refused:
                print(f"refused: {message}", file=wired.err)
            for run_id, flow, reason in found.left_out:
                print(f"left out: {run_id}: {flow} is {reason}", file=wired.err)
            refused |= bool(found.refused)
            lines += found.lines
            edits[runs] = edits_of(runs, ids[runs], tracked, taken)
        if refused:
            return 1
        if not lines and not any(held.cells for held in edits.values()):
            print("nothing is short of its count; nothing was rented", file=wired.err)
            return 0
        for line in lines:
            if generate([*verb, *line.head, *line.where], free) != 0:
                return 1
        for runs, held in edits.items():
            if held.cells and generate(_edit_argv(runs, held, steps.flag), free) != 0:
                return 1

    # Before anything is rented, so a missing key or a refused link costs nothing.
    landing = civitai_links(civitai_of(lines, wired), seams)
    if seams.busy(PORT):
        raise Refusal(
            f"127.0.0.1:{PORT} already answers, and would be rendered against; "
            f"lsof -iTCP:{PORT} -sTCP:LISTEN shows what holds it"
        )

    held = {
        runs: its
        for runs in roots
        if (its := [li for li in lines if li.runs == runs])
        or (runs in edits and edits[runs].cells)
    }
    work = [(runs, ids[runs], _images(its)) for runs, its in held.items()]
    pending_count = {runs: edits[runs].count for runs in held if runs in edits}
    lands = bool(landing.files)
    limit = asked or estimated(work, timing, ceiling_s, pending_count, lands).limit_s
    rest = "".join(f" {text}" for text in texts)
    names = [runs.parent.name for runs in held]
    record = Records(
        {
            runs: Record(
                runs.parent / SESSIONS,
                given,
                limit,
                _images(its),
                planned=_plan(runs, its),
                others=[name for name in names if name != runs.parent.name],
                order=names,
            )
            for runs, its in held.items()
        }
    )
    steps.record = record
    ended = (
        f"the session reached its {limit}s limit; renders so far are "
        f"kept, and in a new session `{retry}{rest}` renders only the rest"
    )
    print(f"session limit {limit}s", file=wired.err)
    with watched(limit, ended, seams=seams, record=record, wired=wired):
        return _rendered(
            lines, edits, limit, wired, generate, seams, steps, record, landing
        )


@contextlib.contextmanager
def watched(
    limit: int, ended: str, *, seams: Seams, record: Records, wired: Wiring
) -> Iterator[None]:
    """Run the block under a watchdog that ends the session at `limit`, saying `ended`.

    It is armed before the session opens, so it counts from before the pod (D36);
    the records' locks are released after the block.
    """

    def reached() -> None:
        record.note = ended
        print(f"refused: {ended}", file=wired.err)
        seams.kill()

    watchdog = threading.Timer(
        limit if seams.watchdog_s is None else seams.watchdog_s, reached
    )
    watchdog.daemon = True
    watchdog.start()
    try:
        yield
    finally:
        watchdog.cancel()
        record.close()


def _rendered(
    lines: list[Line],
    edits: Mapping[Path, Edits],
    limit: int,
    wired: Wiring,
    generate: Generate,
    seams: Seams,
    steps: Steps,
    record: Records,
    landing: Landing,
) -> int:
    say = functools.partial(print, file=wired.err)
    land = functools.partial(gpu.land_civitai, run=seams.ssh_run, pause_s=seams.retry_s)

    def body(session: gpu.Pod, client: ComfyTransport, server: str) -> bool:
        steps.step("pod", "ready")
        if landing.files:
            rows = list(zip(landing.files, landing.links, strict=True))
            payload = landing_input(MODELS_ROOT, rows).encode()
            land(session.ssh, payload, landing.links, say)
        total = sum(line.images for line in lines)
        # One flow failing does not cost the next its render; the exit says so.
        failed = False
        for line in lines:
            live = dataclasses.replace(
                wired,
                client=client,
                image=session.image,
                out=steps.child(total, line.runs),
            )
            # JSON whatever the session prints, so each image reaches the record;
            # its prose goes to stderr, which the log tees.
            argv = [
                "generate",
                *ARGUMENT,
                *line.head,
                "--server",
                server,
                *line.where,
            ]
            failed |= generate(argv, live) != 0
        # After the renders, in the pod they were rendered in; an edit's own
        # record says what it did, and the session's stay a render's.
        for runs, held in edits.items():
            if not held.cells:
                continue
            live = dataclasses.replace(
                wired, client=client, image=session.image, out=steps.child(0, runs)
            )
            argv = _edit_argv(runs, held, ARGUMENT, server)
            failed |= generate(argv, live) != 0
        return failed

    return in_pod(
        REPOSITORY,
        limit=limit,
        gpunit_cli=GPUNIT,
        failed="a flow failed; the collection's log names it",
        body=body,
        wired=wired,
        seams=seams,
        steps=steps,
        record=record,
    )


# What a session does on its pod once the endpoint answers, given gpunit's session,
# the client and the server's address -> whether anything failed.
PodBody = Callable[[gpu.Pod, ComfyTransport, str], bool]


def in_pod(
    folder: Path,
    *,
    limit: int,
    gpunit_cli: str,
    failed: str,
    body: PodBody,
    wired: Wiring,
    seams: Seams,
    steps: Steps,
    record: Records,
) -> int:
    """Return the exit of `body` run on a pod of `folder`'s `gpunit.toml`, torn down.

    The records open first; the endpoint is awaited before `body`, which steps the
    pod `ready`, and `failed` is the records' message when it says something
    failed. A remedy names gpunit's commands as `gpunit_cli` runs them. Exits as
    `run_session` documents.
    """
    from gpunit import Lost, Refused, TeardownFailed

    def say(line: str) -> None:
        print(line, file=wired.err)

    def refuse(message: str) -> None:
        record.end("failed", message)
        print(f"refused: {message}", file=wired.err)

    opened = False
    try:
        environ = gpu.without_civitai_key(gpu.environ_of(seams))
        record.open()
        steps.step("pod", "starting")
        with seams.open_session(folder, environ, say, limit) as session:
            opened = True
            server = f"http://127.0.0.1:{session.port(PORT)}"
            client = seams.connect(server)
            await_endpoint(client, server, seams.wait_s, seams.poll_s)
            broke = body(session, client, server)
        steps.step("teardown", "done")
        if broke:
            record.end("failed", failed)
        else:
            record.end("done")
        return int(broke)
    except KeyboardInterrupt as stopped:
        # gpunit deletes the pod on every exit, an interrupt included.
        steps.step("teardown", "done")
        record.end("stopped", record.note)
        # gpunit's `Interrupted` carries the signal; a bare Ctrl-C is SIGINT.
        return 128 + int(getattr(stopped, "signal", signal.SIGINT))
    # gpunit's CLI reads no .env, where the key lives, so each remedy loads it.
    except Lost:
        steps.step("pod", "lost")
        refuse(
            "the provider's answer was lost; "
            f"`{gpunit_cli} status` shows what is left, "
            f"and `{gpunit_cli} down` deletes it"
        )
        return LOST_EXIT
    except TeardownFailed as torn:
        steps.step("teardown", "failed")
        if isinstance(torn.__cause__, Refusal):
            print(f"refused: {torn.__cause__}", file=wired.err)
        refuse(
            "the session's teardown failed, and its pod may still bill; "
            f"run `{gpunit_cli} down`"
        )
        return 1
    except Refused as refused:
        steps.step("pod", "refused")
        record.end("failed", str(refused))
        # gpunit has written its own `refused:` line through `say`, so its kind
        # follows it. Where it names a bare `gpunit <verb>`, the line after it is
        # that command loading the key; a note, not a second refusal.
        if lead := REFUSALS.get(refused.code):
            print(
                f"{lead}, per gpunit's line above; "
                "its skipped lines name each card it passed",
                file=wired.err,
            )
        if remedy := REMEDY.search(str(refused)):
            print(
                "gpunit reads no .env, where the key lives: "
                f"run `{gpunit_cli} {remedy[1]}`",
                file=wired.err,
            )
        return refused.code
    except Exception as failure:
        # A refusal inside the session, an endpoint that never answered among them,
        # leaves through gpunit's teardown, which a failure would have raised.
        if opened:
            steps.step("teardown", "done")
        record.end("failed", str(failure))
        raise
