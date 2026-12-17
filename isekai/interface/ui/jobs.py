"""Prepare, Render and the video session as jobs: the pipeline's own verbs, as children.

One job of each kind runs at a time, the three side by side. The CLI is the one
path, so a job is exactly what the verbs do. Each child runs in its own session and
reports through `--progress json`; its prose is appended to the collection's `log.txt`,
each line naming its job, and a rented session's to every collection it holds. A job
outlives the page that started it. A render and a video session are rented: each
runs through one loop, on its own project's volume.

```
Prepare ─▶ probe ─ no answer ─▶ refused, nothing runs
            └ answers ─▶ prepare <cells>: each photograph tag ─▶ caption
                         ─▶ its sheets ─▶ done
Render ─▶ volume up ─ lost ─▶ the volume alert, nothing renders
           └ up ─▶ render --limit … --session … --progress json <runs>… --without …
                 ─▶ volume down, unless kept
video  ─▶ as Render, on video/'s volume, the child `render --videos`; every paid
          clip on disk ─▶ no volume, the child alone
Stop ─▶ SIGINT to its kind's child ─▶ no later stage of that job starts
the server stopping ─▶ SIGINT to every child at once
the server stopping mid-session ─▶ says so, then waits for each teardown and
                                   window's close ─ runs out ─▶ names its `volume down`
a child failing with no line reported ─▶ failed, naming log.txt ─▶ no later stage starts
```
"""

import contextlib
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TextIO, get_args

from isekai.boundary.gpu import GpunitExit, Say, Volume, refused_line
from isekai.boundary.gpu import video_volume as video_volume_of
from isekai.foundation.artifacts import session_id
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import PHOTOGRAPH_VERBS, PREPARE, REPOSITORY, tagged_runs
from isekai.interface.progress import ARGUMENT, DONE, SHEET, TAG, progress_line
from isekai.interface.render import LOST_EXIT, load_timing, without_flags
from isekai.interface.ui.billing import utc_now
from isekai.interface.ui.events import Broadcast
from isekai.interface.ui.library import LOG, RUNS
from isekai.interface.ui.session_job import (
    RENTED,
    SKIPPED,
    RenderCommand,
    refusal,
    render_command,
    rents,
    take,
    video_command,
)
from isekai.interface.ui.shapes_video import SessionVideo

# The cell stages a done line must read for its stage to count it; a stage absent
# writes no file the hub's stage reads.
REACHED = {
    TAG: {"tagged", "sheet", "draft", "approved", "rendered"},
    SHEET: {"sheet", "draft", "approved", "rendered"},
}

# The kinds of job, each with its own slot.
Kind = Literal["prepare", "render", "video"]
KINDS: tuple[Kind, ...] = get_args(Kind)

# The states of a job: `running` until it ends, then `failed`, `stopped` or `done`.
State = Literal["running", "failed", "stopped", "done"]

# What a refusal calls each kind of job.
LABELS: dict[Kind, str] = {
    "prepare": "Prepare",
    "render": "Render",
    "video": "video session",
}

# How long a child's log lines are read for once it exits: a grandchild that holds
# the pipe open must not hold the job running.
DRAIN_S = 5.0

# How long a stopping server gives a rented session's window to close once its pod
# is torn down: one gpunit volume verb.
VOLUME_S = 120.0


def settle_s() -> float:
    """Return how long a stopping server waits for a render: its teardown and a verb."""
    return load_timing().teardown_s + VOLUME_S


# How Prepare is started: the runs root and the cells, each `<run-id>/<flow>`.
Command = Callable[[Path, Sequence[str]], list[str]]


def prepare_command(runs: Path, cells: Sequence[str]) -> list[str]:
    """Return the verb line Prepare runs as.

    e.g. `python -m isekai prepare --runs … --progress json r1/f r2/f`
    """
    return [
        sys.executable,
        "-m",
        "isekai",
        "prepare",
        "--runs",
        str(runs),
        *ARGUMENT,
        *cells,
    ]


@dataclass(frozen=True)
class Step:
    """One stage of the plan: a verb over a flow's runs, or the photographs for None."""

    flow: str | None
    verb: str
    runs: tuple[str, ...]


def plan(todo: Mapping[str, Sequence[str]], tagged: Mapping[str, bool]) -> list[Step]:
    """Return the steps that prepare `todo`'s runs, in `PREPARE`'s order.

    The photographs' steps name no flow and the sheets go by flow. `tag` takes the
    runs `tagged_runs` names, and is left out when that leaves none.
    e.g. {"summon": ["r1"]} -> tag, caption over r1, then sheet over r1 in summon
    """
    photographs = tuple(dict.fromkeys(run for ids in todo.values() for run in ids))
    described = {"tag": tagged_runs(todo, tagged), "caption": photographs}
    steps: list[Step] = []
    for verb in PREPARE:
        if verb not in PHOTOGRAPH_VERBS:
            steps += [Step(flow, verb, tuple(ids)) for flow, ids in todo.items() if ids]
        elif described[verb]:
            steps.append(Step(None, verb, described[verb]))
    return steps


def cells_of(steps: Sequence[Step]) -> list[str]:
    """Return the sheet steps' cells, each run's together, in the order first named.

    e.g. sheet f over r1, r2 and sheet g over r2 -> ["r1/f", "r2/f", "r2/g"]
    """
    flows: dict[str, list[str]] = {}
    for step in steps:
        if step.verb == "sheet" and step.flow is not None:
            for run in step.runs:
                flows.setdefault(run, []).append(step.flow)
    return [f"{run}/{flow}" for run, named in flows.items() for flow in named]


@dataclass
class _Job:
    collection: str
    steps: tuple[Step, ...]
    kind: Kind = "prepare"
    state: State = "running"
    flow: str | None = None
    stage: str | None = None
    message: str | None = None
    # A rented session as the page draws it: its steps, its images or videos, its
    # limit.
    session: dict[str, Any] | None = None
    # Every collection a rented session holds, `collection` first.
    collections: tuple[str, ...] = ()

    started: str | None = None
    # Each stage's cells, by flow and run, that reported it done; a photograph's
    # stage is keyed `(None, run)`.
    completed: dict[str, set[tuple[str | None, str]]] = field(default_factory=dict)

    def asked(self, verb: str) -> set[tuple[str | None, str]]:
        """Return the cells, by flow and run, the job's steps run `verb` over."""
        return {
            (step.flow, run)
            for step in self.steps
            if step.verb == verb
            for run in step.runs
        }

    def complete(
        self, line: Mapping[str, Any], found: Sequence[Mapping[str, Any]]
    ) -> bool:
        """Count `line`'s cell done for its stage once; return whether it counted.

        `found` is the cell events the line made, each stage read from disk; the
        line counts when any of them reached the stage `REACHED` names.
        """
        verb = str(line.get("stage"))
        flow = line.get("flow")
        identity = (None if flow is None else str(flow), str(line.get("run")))
        reached = {event.get("cell", {}).get("stage") for event in found}
        done = self.completed.setdefault(verb, set())
        counts = (
            line.get("state") == DONE
            and (verb not in REACHED or bool(reached & REACHED[verb]))
            and identity in self.asked(verb)
            and identity not in done
        )
        if counts:
            done.add(identity)
        return counts

    def describe(self) -> dict[str, Any]:
        described = {
            "kind": self.kind,
            "collection": self.collection,
            "state": self.state,
            "flow": self.flow,
            "stage": self.stage,
            "message": self.message,
        }
        if self.started is not None:
            described["progress"] = {
                "started": self.started,
                "stages": [
                    {
                        "stage": verb,
                        "done": len(self.completed.get(verb, ())),
                        "of": len(asked),
                    }
                    for verb in PREPARE
                    if (asked := self.asked(verb))
                ],
            }
        if self.collections:
            described["collections"] = list(self.collections)
        if self.session is not None:
            described["session"] = {
                **self.session,
                "steps": dict(self.session["steps"]),
                "images": list(self.session["images"]),
            }
            if "videos" in self.session:
                videos = self.session["videos"]
                described["session"]["videos"] = [dict(video) for video in videos]
        return described


@dataclass
class _Slot:
    """One kind's job, its child and that child's log writer, and its watcher."""

    job: _Job | None = None
    child: subprocess.Popen[str] | None = None
    tee: threading.Thread | None = None
    stopping: bool = False
    thread: threading.Thread | None = None
    # The last gpunit `refused:` line its child wrote.
    refused: str | None = None

    @property
    def running(self) -> bool:
        """Return whether the slot holds a running job."""
        return self.job is not None and self.job.state == "running"


class Jobs:
    """A slot per kind of job, and the child running in each."""

    def __init__(
        self,
        broadcast: Broadcast,
        probe: Callable[[], None],
        *,
        command: Command = prepare_command,
        volume: Volume | None = None,
        render: RenderCommand = render_command,
        raise_volume: Callable[[], None] = lambda: None,
        video_volume: Volume | None = None,
        video: RenderCommand = video_command,
        raise_video_volume: Callable[[], None] = lambda: None,
        now: Callable[[], str] = utc_now,
        settle: Callable[[], float] = settle_s,
        err: TextIO | None = None,
    ) -> None:
        """Hold an empty slot per kind, each publishing on `broadcast`.

        `volume` opens and closes a render's window; `raise_volume` raises the
        volume alert when either goes unanswered. `video_volume` and
        `raise_video_volume` are the video session's. `settle` is how long a stopping
        server waits for a rented session, and `err` the terminal it says so on.
        """
        self._broadcast = broadcast
        self._probe = probe
        self._command = command
        self._windows: dict[Kind, tuple[Volume, Callable[[], None]]] = {
            "render": (volume or Volume(), raise_volume),
            "video": (video_volume or video_volume_of(), raise_video_volume),
        }
        self._sessions: dict[Kind, RenderCommand] = {"render": render, "video": video}
        self._now = now
        self._settle = settle
        self._err = err if err is not None else sys.stderr
        # One lock guards every slot.
        self._lock = threading.Lock()
        self._slots: dict[Kind, _Slot] = {kind: _Slot() for kind in KINDS}
        # How long a running rented session is waited for when the server stops.
        self._settle_s = 0.0

    def slot(self, kind: Kind) -> dict[str, Any] | None:
        """Return the job in `kind`'s slot, running or ended, or None."""
        with self._lock:
            job = self._slots[kind].job
            return job.describe() if job else None

    def prepare(
        self,
        collection: str,
        folder: Path,
        steps: Sequence[Step],
        cell: Callable[[dict[str, Any]], list[dict[str, Any]]],
    ) -> dict[str, Any]:
        """Start Prepare over `steps`, or refuse: a Prepare running, or no answer.

        `cell` turns a progress line into the events the page applies, or none.
        """
        self._refuse_running("prepare")
        # Outside the lock: a host that is slow to answer holds up no snapshot.
        self._probe()
        with self._lock:
            self._refuse_running("prepare")
            if not steps:
                raise Refusal(
                    f"{collection} has no assigned cell without a sheet; tick a flow "
                    "for a source, then try again"
                )
            job = _Job(collection, tuple(steps), started=self._now())
            self._occupy(job, self._run, (job, folder, cell))
        self._publish(job)
        return job.describe()

    def running(self, kind: Kind) -> bool:
        """Return whether a job of `kind` is running."""
        with self._lock:
            return self._slots[kind].running

    def render(
        self,
        collections: Mapping[str, Path],
        *,
        limit: int,
        total: int,
        keep_open: bool,
        without: Sequence[Path] = (),
    ) -> dict[str, Any]:
        """Start one render of each collection's runs within `limit` seconds, or refuse.

        `collections` maps each name to its folder, in the order rendered; each of
        `without` is a `<runs>/<run-id>/<flow>` the verb takes out.
        """
        return self._rent(
            "render",
            collections,
            limit=limit,
            total=total,
            keep_open=keep_open,
            without=without,
        )

    def video(
        self,
        collections: Mapping[str, Path],
        *,
        limit: int,
        videos: Sequence[SessionVideo],
        keep_open: bool,
        without: Sequence[Path] = (),
    ) -> dict[str, Any]:
        """Start one video session within `limit` seconds, or refuse.

        `collections` maps each name to its folder; `videos` are those the quote
        listed, each `waiting`, and each of `without` a clip the verb takes out. No
        volume opens when every paid clip is on disk.
        """
        listed = [SessionVideo(**video) for video in videos]
        return self._rent(
            "video",
            collections,
            limit=limit,
            total=len(listed),
            keep_open=keep_open,
            without=without,
            videos=listed,
        )

    def _rent(
        self,
        kind: Kind,
        collections: Mapping[str, Path],
        *,
        limit: int,
        total: int,
        keep_open: bool,
        without: Sequence[Path],
        videos: list[SessionVideo] | None = None,
    ) -> dict[str, Any]:
        """Start a rented session of `kind` in its slot, or refuse: one is running."""
        # Read before the job starts, so a stopping server reads no file.
        settle = self._settle()
        rented = videos is None or rents(videos, collections)
        with self._lock:
            self._refuse_running(kind)
            self._settle_s = settle
            steps = dict.fromkeys(RENTED[kind].steps, "")
            if not rented:
                steps["volume up"] = steps["volume down"] = SKIPPED
            elif keep_open:
                steps["volume down"] = "kept"
            session: dict[str, Any] = {
                # The verb's record is named by it, so the page can read that record.
                "id": session_id(datetime.now(UTC)),
                "started": self._now(),
                "limit": limit,
                "of": total,
                "ended": None,
                "steps": steps,
                "images": [],
            }
            if videos is not None:
                session["videos"] = videos
            names = tuple(collections)
            job = _Job(names[0], (), kind=kind, session=session, collections=names)
            folders = tuple(collections.values())
            roots = [folder / RUNS for folder in folders]
            command, taken = self._sessions[kind], tuple(without)

            def line() -> list[str]:
                return [*command(limit, roots, session["id"]), *without_flags(taken)]

            self._occupy(job, self._run_rented, (job, folders, line))
        self._publish(job)
        return job.describe()

    def _occupy(self, job: _Job, target: Callable[..., None], args: tuple) -> None:
        """Put `job` in its slot, and start `target` watching it; hold the lock."""
        slot = self._slots[job.kind]
        slot.job, slot.stopping = job, False
        slot.thread = threading.Thread(target=target, args=args, daemon=True)
        slot.thread.start()

    def _refuse_running(self, kind: Kind) -> None:
        """Refuse while a job of `kind` runs, naming it."""
        job = self._slots[kind].job
        if job is not None and self._slots[kind].running:
            raise Refusal(
                f"a job is running: {LABELS[job.kind]} on {job.collection}; wait for "
                "it to end, or "
                "Stop it, then try again"
            )

    def stop(self, kind: Kind) -> dict[str, Any]:
        """Interrupt `kind`'s running stage and start no other, or refuse: none runs."""
        with self._lock:
            slot = self._slots[kind]
            if slot.job is None or not slot.running:
                raise Refusal(
                    f"no {LABELS[kind]} is running, so there is nothing to stop"
                )
            self._interrupt(slot)
            return slot.job.describe()

    def wait(self, kind: Kind, timeout: float | None = None) -> None:
        """Return once the job in `kind`'s slot has ended, or `timeout` has passed."""
        thread = self._slots[kind].thread
        if thread is not None:
            thread.join(timeout)

    def shutdown(self, timeout: float = 10.0) -> None:
        """Interrupt every running job at once, and wait: the server is stopping.

        Prepare is waited for `timeout`, and never past a rented session's wait. A
        rented session is waited for through its pod's teardown and the window's
        close, at most its teardown estimate and one volume verb, saying so on the
        terminal: a stop that looks hung invites the kill that would leave the window
        open. A wait that runs out with a window not closed names what closes it.
        """
        with self._lock:
            rented = {
                kind: job
                for kind in KINDS
                if kind in RENTED
                and (job := self._slots[kind].job)
                and self._slots[kind].running
            }
            for slot in self._slots.values():
                if slot.running:
                    self._interrupt(slot)
        if rented:
            timeout = max(timeout, self._settle_s)
            names = " and ".join(RENTED[kind].session for kind in rented)
            self._say(
                f"stopping mid-{names}: waiting up to {timeout:.0f}s for the pod's "
                "teardown and the window's close"
            )
        deadline = time.monotonic() + timeout
        for kind in KINDS:
            self.wait(kind, max(0.0, deadline - time.monotonic()))
        for kind, job in rented.items():
            assert job.session is not None
            with self._lock:
                closed = job.session["steps"]["volume down"]
            if closed not in {"done", "kept", SKIPPED}:
                reason = (
                    "the window close failed"
                    if closed == "failed"
                    else "the wait ran out"
                )
                self._say(
                    f"{reason}, and the window may still be open: close it with "
                    f"`{RENTED[kind].close}`"
                )

    def _say(self, line: str) -> None:
        """Print one line on the server's terminal."""
        print(f"isekai: {line}", file=self._err, flush=True)

    def _interrupt(self, slot: _Slot) -> None:
        """Send `slot`'s child SIGINT, as a Ctrl-C would; hold the lock."""
        slot.stopping = True
        child = slot.child
        if child is not None and child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGINT)
            except ProcessLookupError:
                pass

    def _run(
        self,
        job: _Job,
        folder: Path,
        cell: Callable[[dict[str, Any]], list[dict[str, Any]]],
    ) -> None:
        """Run the job's one `prepare` child, publishing each line it reports."""
        slot = self._slots[job.kind]
        try:
            child = self._start(job, folder)
            if child is None:
                return
            self._publish(job)
            assert child.stdout is not None
            reported = False
            for raw in child.stdout:
                event = progress_line(raw)
                if event is None:
                    continue
                reported = True
                with self._lock:
                    job.flow, job.stage = event.get("flow"), event.get("stage")
                found = cell(event)
                for one in found:
                    self._broadcast.publish("cell", one)
                if found:
                    with self._lock:
                        completed = job.complete(event, found)
                    if completed:
                        self._publish(job)
            code = self._reap(slot, child)
            with self._lock:
                slot.child = None
                # A child that fails before its first line said nothing the
                # page can show; its reason is in the log.
                if code != 0 and not reported and not slot.stopping:
                    job.state = "failed"
                    job.message = (
                        f"prepare ended before reporting (exit {code}); read "
                        f"{job.collection}/{LOG}, then try again"
                    )
        finally:
            with self._lock:
                if job.state == "running":
                    job.state = "stopped" if slot.stopping else "done"
            self._publish(job)

    def _run_rented(
        self, job: _Job, folders: Sequence[Path], line: Callable[[], list[str]]
    ) -> None:
        """Open the window, run the session's verb, and close the window unless kept.

        A session whose volume steps are skipped runs its verb alone.
        """
        assert job.session is not None
        slot = self._slots[job.kind]
        steps = job.session["steps"]
        volume, raise_volume = self._windows[job.kind]
        skipped = steps["volume up"] == SKIPPED
        opened = False
        try:
            if not skipped:
                self._mark(job, "volume up", "running")
                ended = _named(job.kind, folders, volume.up)
                if ended.code != 0:
                    lost = ended.code == LOST_EXIT
                    self._mark(job, "volume up", "lost" if lost else "failed")
                    if lost:
                        raise_volume()
                    job.state = "failed"
                    job.message = refusal(
                        ended.code, ended.refused, job.collection
                    ) or (
                        "gpunit volume up did not open the window (exit "
                        f"{ended.code}); read {job.collection}/{LOG}, and nothing "
                        f"was {RENTED[job.kind].made}"
                    )
                    return
                opened = True
                self._mark(job, "volume up", "done")
            self._session_child(job, folders, line)
        except OSError as error:
            # A verb that could not be started, or a log that could not be opened:
            # nothing ran, and the page says so rather than showing an end.
            if not (opened or skipped):
                self._mark(job, "volume up", "failed")
            with self._lock:
                slot.child = None
                job.state = "failed"
                job.message = (
                    f"the {job.kind} job could not run ({error}); read "
                    f"{job.collection}/{LOG}, then try again"
                )
        finally:
            if opened and steps["volume down"] != "kept":
                self._mark(job, "volume down", "running")
                code = _named(job.kind, folders, volume.down).code
                self._mark(job, "volume down", "done" if code == 0 else "failed")
                if code != 0:
                    raise_volume()
            with self._lock:
                if job.state == "running":
                    job.state = "stopped" if slot.stopping else "done"
                job.session["ended"] = self._now()
            self._publish(job)

    def _session_child(
        self, job: _Job, folders: Sequence[Path], line: Callable[[], list[str]]
    ) -> None:
        """Run the session's verb, reading its lines; start none once Stop was asked."""
        assert job.session is not None
        slot = self._slots[job.kind]
        with self._lock:
            if slot.stopping:
                return
            child = self._spawn(job.kind, line(), folders)
        assert child.stdout is not None
        reported = False
        for raw in child.stdout:
            read = progress_line(raw)
            if read is None:
                continue
            reported = True
            with self._lock:
                take(job.session, read, self._now())
            self._publish(job)
        code = self._reap(slot, child)
        with self._lock:
            slot.child = None
            if code != 0 and not slot.stopping:
                job.state = "failed"
                job.message = refusal(code, slot.refused, job.collection) or (
                    f"{RENTED[job.kind].verb} ended with exit {code}"
                    + ("" if reported else " before reporting")
                    + f"; read {job.collection}/{LOG}"
                )

    def _mark(self, job: _Job, step: str, state: str) -> None:
        """Set one step of a rented session, and tell the page."""
        assert job.session is not None
        with self._lock:
            job.session["steps"][step] = state
        self._publish(job)

    def _start(self, job: _Job, folder: Path) -> subprocess.Popen[str] | None:
        """Start the job's `prepare` child, or return None once Stop was asked for."""
        with self._lock:
            if self._slots[job.kind].stopping:
                return None
            argv = self._command(folder / RUNS, cells_of(job.steps))
            return self._spawn(job.kind, argv, (folder,))

    def _spawn(
        self, kind: Kind, argv: list[str], folders: Sequence[Path]
    ) -> subprocess.Popen[str]:
        """Start `argv` as `kind`'s child, and the thread writing its prose to each log.

        Hold the lock.
        """
        logs: list[TextIO] = []
        try:
            for folder in folders:
                # Line-buffered, so each line lands whole beside the other job's.
                logs.append((folder / LOG).open("a", buffering=1))
            # Its own session, so a Ctrl-C at the terminal reaches the server
            # alone, and the server decides what the child is sent.
            child = subprocess.Popen(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=REPOSITORY,
                text=True,
                start_new_session=True,
            )
        except OSError:
            for log in logs:
                log.close()
            raise
        assert child.stderr is not None
        slot = self._slots[kind]
        slot.child = child
        slot.refused = None
        slot.tee = threading.Thread(
            target=_tee, args=(child.stderr, logs, kind, slot), daemon=True
        )
        slot.tee.start()
        return child

    def _reap(self, slot: _Slot, child: subprocess.Popen[str]) -> int:
        """Return `child`'s exit once it and its log writer have ended."""
        code = child.wait()
        if slot.tee is not None:
            slot.tee.join(DRAIN_S)
        return code

    def _publish(self, job: _Job) -> None:
        with self._lock:
            described = job.describe()
        self._broadcast.publish("job", described)


def _named(
    kind: Kind, folders: Sequence[Path], verb: Callable[[Say], GpunitExit]
) -> GpunitExit:
    """Run a gpunit `verb`, each line it says written to each log naming its job."""
    with contextlib.ExitStack() as held:
        # Line-buffered, so each line lands whole beside the other job's.
        logs = [
            held.enter_context((folder / LOG).open("a", buffering=1))
            for folder in folders
        ]

        return verb(lambda line: _say(logs, kind, line))


def _tee(stream: TextIO, logs: Sequence[TextIO], kind: Kind, slot: _Slot) -> None:
    """Write each line of `stream` to every log, naming its job. e.g. `[render] …`.

    Each gpunit `refused:` line among them becomes the slot's `refused`.
    """
    with contextlib.ExitStack() as held:
        held.enter_context(stream)
        for log in logs:
            held.enter_context(log)
        for raw in stream:
            line = raw.rstrip("\n")
            _say(logs, kind, line)
            slot.refused = refused_line(line) or slot.refused


def _say(logs: Sequence[TextIO], kind: Kind, line: str) -> None:
    """Write `line` to every log, naming its job."""
    for log in logs:
        print(f"[{kind}]", line, file=log)
