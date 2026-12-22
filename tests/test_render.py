"""`isekai render` on a fake session: what it rents, when, and how it lets go.

The session is gpunit's, faked by a context manager that records how its block
ended; `generate` is a stub recording each verb line, except where a render's
record is the point, which runs the real `generate` on a fake transport.
"""

import argparse
import dataclasses
import http.client
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import tomllib
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import gpunit
import pytest

from isekai.boundary import gpu
from isekai.boundary.comfy import ComfyClient, ComfyTransport, TransportFailure
from isekai.foundation.artifacts import (
    DRAFT_FILE,
    EDIT_FILE,
    RENDER_FILE,
    SESSION_ID,
    SESSIONS,
    read,
    session_id,
)
from isekai.foundation.civitai import CivitaiFile, load_civitai_models
from isekai.foundation.flow import Flow, Schema, load_flow
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY, Run, approval_of, open_run
from isekai.interface import render
from isekai.interface.cli import _dispatch_argv, build_parser
from isekai.interface.plan import Line, civitai_of
from isekai.interface.wiring import Wiring
from isekai.pipeline.caption import FakeReader
from isekai.pipeline.generate import prepare
from isekai.pipeline.review import approve, review, save_draft
from isekai.pipeline.tagging import FakeTagger
from isekai.shared.vocabulary import Vocabulary
from tests.fakes import FAKE_SYSTEM, SESSION_IMAGE, FakeComfyClient
from tests.images import jpeg_bytes
from tests.stages import (
    FIELD_MAP,
    Always,
    bare_wiring,
    caption,
    fake_wd14,
    reapprove,
    sheet,
)
from tests.stages import render as stage_render

FLOW = "summon-anime-wai"
LOCAL_PORT = 50123
STATS = {"system": dict(FAKE_SYSTEM), "devices": []}


@dataclass
class FakeSession:
    """What gpunit yields: the booted image, the SSH argv and the forwarded port."""

    image: str = SESSION_IMAGE
    host: str = "203.0.113.7"
    local: int = LOCAL_PORT
    ssh: tuple[str, ...] = ("ssh", "-p", "40022", "root@203.0.113.7")

    def port(self, remote: int) -> int:
        assert remote == render.PORT
        return self.local


@dataclass
class FakeOpen:
    """An `open_session` that records each session it opens and how it closed."""

    session: FakeSession = field(default_factory=FakeSession)
    opened: int = 0
    closed: int = 0
    ended: BaseException | None = None
    limits: list[int] = field(default_factory=list)
    environs: list[dict[str, str]] = field(default_factory=list)

    def __call__(
        self,
        cwd: Path,
        environ: Mapping[str, str],
        say: Callable[[str], None],
        limit_s: int,
    ) -> AbstractContextManager[FakeSession]:
        self.limits.append(limit_s)
        self.environs.append(dict(environ))
        return self._block()

    @contextmanager
    def _block(self) -> Iterator[FakeSession]:
        self.opened += 1
        try:
            yield self.session
        except BaseException as fault:
            self.ended = fault
            raise
        finally:
            self.closed += 1


@dataclass
class Calls:
    """A `generate` stub: each verb line, and the wiring it ran on."""

    answer: Callable[[list[str], Wiring], int] = lambda argv, wired: 0
    lines: list[list[str]] = field(default_factory=list)
    wirings: list[Wiring] = field(default_factory=list)

    def __call__(self, argv: list[str], wired: Wiring) -> int:
        self.lines.append(argv)
        self.wirings.append(wired)
        return self.answer(argv, wired)

    def rendered(self) -> list[list[str]]:
        return [line for line in self.lines if "--server" in line]


@dataclass
class Landings:
    """An `ssh_run` stand-in: each argv and input, answered in turn, else landed.

    `seen` is asked at each call, and its answers kept in `saw`.
    """

    answers: list[tuple[int, bytes]] = field(default_factory=list)
    seen: Callable[[], object] | None = None
    calls: list[tuple[list[str], bytes]] = field(default_factory=list)
    saw: list[object] = field(default_factory=list)

    def __call__(
        self,
        argv: list[str],
        **options: Any,  # noqa: ANN401 -- `subprocess.run`'s
    ) -> subprocess.CompletedProcess[bytes]:
        self.calls.append((argv, options["input"]))
        if self.seen is not None:
            self.saw.append(self.seen())
        code, out = self.answers.pop(0) if self.answers else (0, b"")
        return subprocess.CompletedProcess(argv, code, out)


def collection(root: Path, *ids: str, name: str = "b") -> Path:
    runs = root / name / "runs"
    for run_id in ids or ("r1",):
        (runs / run_id).mkdir(parents=True)
        (runs / run_id / "run.json").write_text("{}")
    return runs


def wired(runs: Path | list[Path]) -> Wiring:
    def unread() -> Vocabulary:
        raise AssertionError("a session reads no vocabulary")

    return Wiring(
        reader=None,
        tagger=None,
        hosted_tagger=None,
        client=None,
        vocabulary=unread,
        field_map=lambda _: FIELD_MAP,
        runs_root=runs[0] if isinstance(runs, list) else runs,
        out=io.StringIO(),
        err=io.StringIO(),
    )


def session(
    runs: Path | list[Path],
    *requests: str,
    generate: Callable[[list[str], Wiring], int] | None = None,
    opener: gpu.OpenSession | None = None,
    client: ComfyTransport | None = None,
    wiring: Wiring | None = None,
    given: str | None = None,
    without: Sequence[Path] = (),
    limit: int | None = None,
    **seams: Any,  # noqa: ANN401 -- `render.Seams`'s fields, by name
) -> int:
    defaults = render.Seams(
        open_session=opener or FakeOpen(),
        environ={},
        connect=lambda server: client or FakeComfyClient(),
        busy=lambda port: False,
        kill=lambda: None,
        ssh_run=Landings(),
        retry_s=0,
    )
    return render.run_session(
        argparse.Namespace(
            runs=runs if isinstance(runs, list) else [runs],
            requests=list(requests),
            session=given,
            without=list(without),
            limit=limit,
        ),
        wiring or wired(runs),
        generate if generate is not None else Calls(),
        dataclasses.replace(defaults, **seams),
    )


def log(runs: Path) -> str:
    return (runs.parent / "log.txt").read_text()


@pytest.mark.spec("pod-image:session:every-exit-tears-down")
def test_a_flow_that_raises_closes_the_session(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    def explode(argv: list[str], wired: Wiring) -> int:
        if "--server" in argv:
            raise RuntimeError("a flow raised")
        return 0

    with pytest.raises(RuntimeError, match="a flow raised"):
        session(runs, f"{FLOW}=1", generate=Calls(explode), opener=opener)

    assert (opener.opened, opener.closed) == (1, 1)
    assert isinstance(opener.ended, RuntimeError)
    (record,) = records(runs)
    assert (record["outcome"], record["message"]) == ("failed", "a flow raised")
    assert record["steps"]["teardown"] == "done"


@pytest.mark.spec("pod-image:session:every-exit-tears-down")
def test_a_sigterm_inside_the_session_closes_it_and_exits_143(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    def signalled(argv: list[str], wired: Wiring) -> int:
        if "--server" in argv:
            raise gpunit.Interrupted(15)
        return 0

    assert session(runs, f"{FLOW}=1", generate=Calls(signalled), opener=opener) == 143
    assert (opener.opened, opener.closed) == (1, 1)
    (record,) = records(runs)
    assert (record["outcome"], record["message"]) == ("stopped", None)
    assert record["steps"]["teardown"] == "done"


@pytest.mark.spec("pod-image:session:every-exit-tears-down")
def test_nothing_is_rented_before_every_prompt_is_assembled(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    calls = Calls(lambda argv, wired: 1)

    assert session(runs, f"{FLOW}=1", generate=calls, opener=opener) == 1
    assert opener.opened == 0
    assert calls.lines == [
        ["generate", "--flow", FLOW, "--runs", str(runs), "r1"],
    ]


@pytest.mark.spec("cli:refusals:refusal-names-the-remedy")
def test_a_request_over_a_runs_root_with_no_run_is_refused_naming_assign(
    tmp_path: Path,
) -> None:
    runs = tmp_path / "b" / "runs"
    runs.mkdir(parents=True)
    opener = FakeOpen()

    assert session(runs, f"{FLOW}=1", opener=opener) == 1
    assert opener.opened == 0
    assert not (runs.parent / "sessions").exists()
    message = log(runs)
    assert "holds no run" in message
    assert f"isekai assign --flow {FLOW} --runs {runs}" in message
    assert "isekai tag" not in message


@pytest.mark.spec("pod-image:session:every-exit-tears-down")
def test_with_no_request_a_failing_free_check_rents_nothing(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    opener = FakeOpen()

    status = session(
        root,
        generate=Calls(lambda argv, wired: 1 if "--server" not in argv else 0),
        opener=opener,
        wiring=real(root, vocabulary),
    )

    assert status == 1
    assert opener.opened == 0
    assert not (root.parent / SESSIONS).exists()


@pytest.mark.spec("cli:render-limit:below-the-floor-is-refused")
def test_a_limit_below_the_floor_is_refused_before_renting(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    status = session(runs, f"{FLOW}=1", limit=render.FLOOR_S - 1, opener=opener)

    assert status == 1
    assert opener.opened == 0
    assert f"give at least --limit {render.FLOOR_S}" in log(runs)


@pytest.mark.spec("cli:render-limit:a-given-limit-is-the-sessions")
def test_a_given_limit_is_the_sessions_limit(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    status = session(runs, f"{FLOW}=1", limit=render.FLOOR_S + 60, opener=opener)

    assert status == 0
    assert opener.limits == [render.FLOOR_S + 60]
    assert f"session limit {render.FLOOR_S + 60}s" in log(runs)


@pytest.mark.spec("cli:render-session:the-record-plans-each-photograph")
def test_a_lone_source_request_is_checked_free_and_planned(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    run = counted(tmp_path, schema, vocabulary, "ada", 2)
    root = tmp_path / "b" / "runs"
    calls = Calls()

    assert session(root, "control-anime-wai=summon-anime-wai", generate=calls) == 0

    (free,) = [
        line
        for line in calls.lines
        if "--seeds-from" in line and "--server" not in line
    ]
    assert "summon-anime-wai" in free
    (record,) = records(root)
    assert record["planned"] == [
        {"digest": run.digest, "flow": "control-anime-wai", "images": images(run)}
    ]


@pytest.mark.spec("image-generation:seeds-from:no-source-render-is-refused-first")
def test_a_lone_source_request_whose_free_check_fails_rents_nothing(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    counted(tmp_path, schema, vocabulary, "ada", 2)
    root = tmp_path / "b" / "runs"
    opener = FakeOpen()
    calls = Calls(lambda argv, wired: 1 if "--seeds-from" in argv else 0)

    status = session(
        root, "control-anime-wai=summon-anime-wai", generate=calls, opener=opener
    )

    assert status == 1
    assert opener.opened == 0


@pytest.mark.spec("pod-image:session:the-endpoint-is-awaited")
def test_the_report_is_asked_through_the_forwarded_port_before_any_render(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    client = FakeComfyClient()
    servers: list[str] = []
    asked_before: list[int] = []

    def connect(server: str) -> ComfyTransport:
        servers.append(server)
        return client

    def answer(argv: list[str], wired: Wiring) -> int:
        if "--server" in argv:
            asked_before.append(client.stats_calls)
        return 0

    calls = Calls(answer)

    assert session(runs, f"{FLOW}=1", generate=calls, connect=connect) == 0
    assert servers == [f"http://127.0.0.1:{LOCAL_PORT}"]
    assert asked_before == [1]
    assert calls.rendered() == [
        [
            "generate",
            "--progress",
            "json",
            "--flow",
            FLOW,
            "--count",
            "1",
            "--server",
            f"http://127.0.0.1:{LOCAL_PORT}",
            "--runs",
            str(runs),
            "r1",
        ]
    ]


@pytest.mark.spec("pod-image:session:the-endpoint-is-awaited")
def test_an_endpoint_silent_past_the_bound_refuses_and_closes_the_session(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    silent = FakeComfyClient(
        report_failure=TransportFailure("transient", "connection refused")
    )
    calls = Calls()

    status = session(
        runs, f"{FLOW}=1", generate=calls, opener=opener, client=silent, wait_s=0
    )

    assert status == 1
    assert (opener.opened, opener.closed) == (1, 1)
    assert calls.rendered() == []
    assert (
        f"refused: http://127.0.0.1:{LOCAL_PORT}/system_stats did not answer within 0s"
    ) in log(runs)


@pytest.mark.spec("pod-image:session:the-endpoint-is-awaited")
def test_an_endpoint_that_answers_late_is_asked_again(tmp_path: Path) -> None:
    runs = collection(tmp_path)

    class Late(FakeComfyClient):
        def system_stats(self) -> dict[str, Any]:
            if self.stats_calls < 2:
                self.stats_calls += 1
                raise TransportFailure("transient", "connection refused")
            return super().system_stats()

    calls = Calls()
    late = Late()

    assert session(runs, f"{FLOW}=1", generate=calls, client=late, poll_s=0) == 0
    assert late.stats_calls == 3
    assert len(calls.rendered()) == 1


class _StatsConnection(http.client.HTTPConnection):
    """Answers each request with `STATS`, recording where it was sent; binds nothing."""

    asked: list[tuple[str, int, str]] = []

    def request(
        self,
        method: str,
        url: str,
        body: object = None,
        headers: Mapping[str, object] | None = None,
        *,
        encode_chunked: bool = False,
    ) -> None:
        type(self).asked.append((self.host, self.port or 80, url))

    def getresponse(self) -> http.client.HTTPResponse:
        body = json.dumps(STATS).encode()
        head = f"HTTP/1.1 200 OK\r\nContent-Length: {len(body)}\r\n\r\n".encode()
        answer = http.client.HTTPResponse(cast("socket.socket", _Wire(head + body)))
        answer.begin()
        return answer


@dataclass(frozen=True)
class _Wire:
    """A socket that holds one response's bytes, which is all `HTTPResponse` reads."""

    raw: bytes

    def makefile(self, mode: str) -> io.BytesIO:
        return io.BytesIO(self.raw)


@pytest.mark.spec("pod-image:session:the-tunnel-is-reached-directly")
def test_the_report_reaches_the_loopback_with_a_proxy_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    for name in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://proxy.invalid:8080")
    monkeypatch.delenv("no_proxy", raising=False)
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.setattr(http.client, "HTTPConnection", _StatsConnection)
    monkeypatch.setattr(_StatsConnection, "asked", [])

    status = session(runs, f"{FLOW}=1", connect=ComfyClient, wait_s=0)

    assert status == 0
    assert _StatsConnection.asked == [("127.0.0.1", LOCAL_PORT, "/system_stats")]


@dataclass
class _Watchdogs:
    """Each watchdog a session arms, by its interval, and how many were cancelled."""

    armed: list[float] = field(default_factory=list)
    cancelled: int = 0


def _watchdogs(monkeypatch: pytest.MonkeyPatch) -> _Watchdogs:
    """Patch the session's `Timer` to record its watchdog and never start a thread."""
    seen = _Watchdogs()

    class Timer(threading.Timer):
        def start(self) -> None:
            seen.armed.append(self.interval)

        def cancel(self) -> None:
            seen.cancelled += 1
            super().cancel()

    monkeypatch.setattr(render.threading, "Timer", Timer)
    return seen


@pytest.mark.spec("pod-image:session:the-watchdog-ends-with-its-session")
def test_the_watchdog_signals_nothing_once_its_session_has_ended(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    watchdogs = _watchdogs(monkeypatch)
    kills: list[None] = []

    assert session(runs, f"{FLOW}=1", kill=lambda: kills.append(None)) == 0
    assert (len(watchdogs.armed), watchdogs.cancelled) == (1, 1)
    assert kills == []
    assert "reached its" not in log(runs)


@pytest.mark.spec("pod-image:session:the-watchdog-ends-with-its-session")
def test_the_watchdog_signals_nothing_after_a_refused_session(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    watchdogs = _watchdogs(monkeypatch)
    kills: list[None] = []
    silent = FakeComfyClient(
        report_failure=TransportFailure("transient", "connection refused")
    )

    status = session(
        runs, f"{FLOW}=1", client=silent, wait_s=0, kill=lambda: kills.append(None)
    )

    assert status == 1
    assert (len(watchdogs.armed), watchdogs.cancelled) == (1, 1)
    assert kills == []


@pytest.mark.spec("pod-image:session:the-watchdog-ends-the-session")
def test_the_ceiling_writes_its_refusal_and_ends_the_session_with_143(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    fired = threading.Event()

    def held(argv: list[str], wired: Wiring) -> int:
        if "--server" in argv:
            # What gpunit's handler does with the SIGTERM the watchdog sends.
            assert fired.wait(5)
            raise gpunit.Interrupted(15)
        return 0

    status = session(
        runs,
        f"{FLOW}=1",
        generate=Calls(held),
        opener=opener,
        kill=fired.set,
        watchdog_s=0.05,
        limit=render.FLOOR_S,
    )

    assert status == 143
    assert (opener.opened, opener.closed) == (1, 1)
    assert f"refused: the session reached its {render.FLOOR_S}s limit" in log(runs)
    assert f"isekai render {runs} {FLOW}=1` renders only the rest" in log(runs)
    (record,) = records(runs)
    assert record["outcome"] == "stopped"
    assert record["message"].startswith("the session reached its")
    assert record["message"].endswith("renders only the rest")


@pytest.mark.spec("pod-image:session:the-watchdog-ends-the-session")
def test_the_watchdog_is_armed_at_the_pods_own_limit_before_the_session_opens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    armed: list[tuple[float, int]] = []

    class Timer(threading.Timer):
        def start(self) -> None:
            # The interval, and how many sessions were open when it started.
            armed.append((self.interval, opener.opened))
            super().start()

    monkeypatch.setattr(render.threading, "Timer", Timer)

    assert session(runs, f"{FLOW}=1", opener=opener) == 0
    assert armed == [(opener.limits[0], 0)]


@pytest.mark.spec("pod-image:boot:no-override")
def test_the_session_is_opened_on_the_repositorys_gpunit_toml_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    opened: list[tuple[object, dict[str, object]]] = []

    @contextmanager
    def recorded(spec: object, **kwargs: object) -> Iterator[FakeSession]:
        opened.append((spec, kwargs))
        yield FakeSession()

    monkeypatch.setattr(gpunit, "session", recorded)
    calls = Calls()
    environ = {"ISEKAI_IMAGE": "ghcr.io/a/b:latest", "GPUNIT_IMAGE": "x"}

    assert (
        session(
            runs,
            f"{FLOW}=1",
            generate=calls,
            opener=gpu.open_session,
            given="20261024T091200Z",
            limit=render.FLOOR_S,
        )
        == 0
    )
    status = session(
        runs,
        f"{FLOW}=1",
        generate=calls,
        opener=gpu.open_session,
        environ=environ,
        given="20261024T091201Z",
        limit=render.FLOOR_S,
    )

    assert status == 0
    toml = gpunit.load_spec(REPOSITORY / "gpunit.toml")
    limited = dataclasses.replace(toml, ceiling_s=render.FLOOR_S)
    assert [spec for spec, _ in opened] == [limited] * 2
    assert {key for _, kwargs in opened for key in kwargs} == {"environ", "cwd", "say"}
    assert {wired.image for wired in calls.wirings if wired.client} == {SESSION_IMAGE}
    with pytest.raises(SystemExit):
        build_parser().parse_args(["render", str(runs), f"{FLOW}=1", "--image", "x"])


def approved(
    root: Path,
    schema: Schema,
    vocabulary: Vocabulary,
    name: str,
    held: str = "b",
    *,
    offering: Flow | None = None,
    model: str | None = None,
) -> Run:
    """Return a run approved in `FLOW`, as `offering` defines it, naming `model`."""
    photo = root / f"{name}.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900 + 8 * len(name)))
    made = open_run(photo, root / held / "runs")
    caption(made, FakeReader(prose="Brown hair, brown eyes."))
    sheet(made, schema, vocabulary)
    draft = review(made, FLOW)
    if model is not None and offering is not None and draft is not None:
        fields = read(draft, DRAFT_FILE)["fields"]
        save_draft(made, FLOW, fields, model=model, offered=offering.choice_ids)
    approve(made, FLOW, schema, vocabulary, definition=offering)
    return made


@pytest.mark.spec("pod-image:boot:the-booted-image-is-recorded")
def test_each_render_records_the_image_the_session_names(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs = [approved(tmp_path, schema, vocabulary, name) for name in ("ada", "bea")]
    root = tmp_path / "b" / "runs"
    wiring = Wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        client=None,
        vocabulary=lambda: vocabulary,
        field_map=lambda _: FIELD_MAP,
        runs_root=root,
        out=io.StringIO(),
        err=io.StringIO(),
    )

    status = session(root, f"{FLOW}=1", generate=_dispatch_argv, wiring=wiring)

    assert status == 0, log(root)
    for run in runs:
        (sidecar,) = (run.path / FLOW / "outputs" / "001").glob("*.render.json")
        record = read(sidecar, RENDER_FILE)
        assert record.get("image") == SESSION_IMAGE
        assert record.get("pinned") is True


def real(root: Path, vocabulary: Vocabulary) -> Wiring:
    """Return a wiring the real `generate` runs on, over `root`."""
    return bare_wiring(
        reader=Always(FakeReader(prose="unused")),
        tagger=fake_wd14(),
        hosted_tagger=Always(FakeTagger()),
        vocabulary=lambda: vocabulary,
        runs_root=root,
    )


def counted(
    root: Path,
    schema: Schema,
    vocabulary: Vocabulary,
    name: str,
    made: int,
    held: str = "b",
) -> Run:
    """Return a run approved for two images of `FLOW`, `made` of them rendered."""
    run = approved(root, schema, vocabulary, name, held)
    reapprove(run, schema, vocabulary, {"count": 2, "seeds": []})
    flow = load_flow(FLOW)
    prepare(run, {FLOW: flow})
    if made:
        seeds = list(range(1, made + 1))
        stage_render(run, flow, FakeComfyClient(), seeds=seeds, poll=0)
    return run


def images(run: Run) -> int:
    """Return how many images `run`'s newest approval of `FLOW` holds."""
    return len(list((run.path / FLOW / "outputs" / "002").glob("*.png")))


@pytest.mark.spec("cli:render-short:what-is-short-is-rendered")
def test_with_no_request_only_what_is_short_is_rendered(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    lacking = counted(tmp_path, schema, vocabulary, "ada", 1)
    full = counted(tmp_path, schema, vocabulary, "beatrix", 2)
    root = tmp_path / "b" / "runs"

    status = session(root, generate=_dispatch_argv, wiring=real(root, vocabulary))

    assert status == 0, log(root)
    assert images(lacking) == 2
    assert images(full) == 2
    assert f"{lacking.id}: rendered" in log(root)
    assert f"{full.id}: rendered" not in log(root)


@pytest.mark.spec("cli:render-short:a-run-without-the-flow-is-skipped")
def test_with_no_request_a_run_without_the_flow_is_skipped(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    held = approved(tmp_path, schema, vocabulary, "ada")
    photo = tmp_path / "bea.jpg"
    photo.write_bytes(jpeg_bytes(1200, 932))
    bare = open_run(photo, tmp_path / "b" / "runs")
    root = tmp_path / "b" / "runs"
    calls = Calls()

    assert session(root, generate=calls) == 0, log(root)
    assert calls.rendered() == [
        ["generate", "--progress", "json", "--flow", FLOW]
        + ["--server", f"http://127.0.0.1:{LOCAL_PORT}"]
        + ["--runs", str(root), held.id]
    ]
    assert bare.id not in log(root)


@pytest.mark.spec("cli:render-short:an-unapproved-flow-is-left-out")
def test_with_no_request_an_unapproved_flow_is_left_out_and_named(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    lacking = counted(tmp_path, schema, vocabulary, "ada", 1)
    photo = tmp_path / "bea.jpg"
    photo.write_bytes(jpeg_bytes(1200, 932))
    started = open_run(photo, tmp_path / "b" / "runs")
    caption(started, FakeReader(prose="Brown hair, brown eyes."))
    sheet(started, schema, vocabulary)
    review(started, FLOW)
    root = tmp_path / "b" / "runs"

    status = session(root, generate=_dispatch_argv, wiring=real(root, vocabulary))

    assert status == 0, log(root)
    assert images(lacking) == 2
    assert not (started.path / FLOW / "outputs").exists()
    assert f"left out: {started.id}: {FLOW} is a draft" in log(root)


@pytest.mark.spec("cli:render-short:many-collections-render-in-one-session")
def test_many_collections_render_in_one_session_in_the_order_named(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    first = counted(tmp_path, schema, vocabulary, "ada", 1, held="one")
    second = counted(tmp_path, schema, vocabulary, "beatrix", 1, held="two")
    roots = [tmp_path / "one" / "runs", tmp_path / "two" / "runs"]
    opener, calls = FakeOpen(), Calls(_dispatch_argv)

    status = session(
        roots, generate=calls, opener=opener, wiring=real(roots[0], vocabulary)
    )

    assert status == 0, log(roots[0])
    assert opener.opened == 1
    assert [line[line.index("--runs") + 1] for line in calls.rendered()] == [
        str(root) for root in roots
    ]
    assert (images(first), images(second)) == (2, 2)
    told = log(roots[0])
    assert told.index(f"{first.id}: rendered") < told.index(f"{second.id}: rendered")

    opener, calls = FakeOpen(), Calls()
    assert session(roots, f"{FLOW}=1", generate=calls, opener=opener) == 1
    assert (opener.opened, calls.lines) == (0, [])
    assert f"refused: {FLOW}=1 renders one collection's runs" in log(roots[0])
    parsed = build_parser().parse_args(["render", *map(str, roots), f"{FLOW}=1"])
    assert (parsed.runs, parsed.requests) == (roots, [f"{FLOW}=1"])
    twice = wired(roots[0])
    assert session([roots[0], roots[0]], opener=opener, wiring=twice) == 1
    assert isinstance(twice.err, io.StringIO)
    assert "refused: a collection's runs/ is named twice" in twice.err.getvalue()
    out, twice = roots[0] / first.id / FLOW, wired(roots[0])
    status = session([roots[0], roots[0]], without=[out], opener=opener, wiring=twice)
    assert status == 1
    assert isinstance(twice.err, io.StringIO)
    kept = roots[0].resolve() / first.id / FLOW
    assert f"--without {kept}`" in twice.err.getvalue()


@pytest.mark.spec("cli:render-short:a-flow-named-without-is-not-rendered")
def test_a_flow_named_without_is_not_rendered(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    ada = counted(tmp_path, schema, vocabulary, "ada", 1)
    bea = counted(tmp_path, schema, vocabulary, "beatrix", 0)
    root = tmp_path / "b" / "runs"
    out = root / bea.id / FLOW
    quoted = render.quote([root], real(root, vocabulary), [out])

    status = session(
        root, without=[out], generate=_dispatch_argv, wiring=real(root, vocabulary)
    )

    assert status == 0, log(root)
    assert (images(ada), images(bea)) == (2, 0)
    assert quoted.images == 1
    parsed = build_parser().parse_args(["render", str(root), "--without", str(out)])
    assert parsed.without == [out]


@pytest.mark.spec("cli:render-short:a-without-naming-nothing-is-refused")
@pytest.mark.parametrize("named", ["no-root", "no-flow"])
def test_a_without_naming_nothing_is_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, named: str
) -> None:
    ada = counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    if named == "no-root":
        path = tmp_path / "c" / "runs" / ada.id / FLOW
        path.mkdir(parents=True)
    else:
        path = root / ada.id / "no-such-flow"
    opener = FakeOpen()

    assert session(root, without=[path], opener=opener) == 1
    assert opener.opened == 0
    assert f"--without {path}" in log(root)


@pytest.mark.spec("cli:render-short:a-without-beside-a-request-is-refused")
def test_a_without_beside_a_request_is_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    ada = counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    opener = FakeOpen()

    status = session(root, f"{FLOW}=1", without=[root / ada.id / FLOW], opener=opener)

    assert status == 1
    assert opener.opened == 0
    assert "give one or the other" in log(root)


@pytest.mark.spec("cli:render-short:a-damaged-approval-taken-out-is-refused")
def test_a_damaged_approval_taken_out_is_still_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    ada = counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    approval = approval_of(ada, FLOW, 2)
    body = json.loads(approval.read_text())
    approval.write_text(json.dumps({**body, "renders": {"count": 0}}))
    opener = FakeOpen()

    status = session(
        root,
        without=[root / ada.id / FLOW],
        opener=opener,
        wiring=real(root, vocabulary),
    )

    assert status == 1
    assert opener.opened == 0
    assert f"{approval.name}: its renders count 0 renders nothing" in log(root)


@pytest.mark.spec("cli:render-short:the-retry-keeps-without")
def test_the_limits_retry_keeps_each_without(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    counted(tmp_path, schema, vocabulary, "ada", 1)
    bea = counted(tmp_path, schema, vocabulary, "beatrix", 0)
    root = tmp_path / "b" / "runs"
    out = root / bea.id / FLOW
    fired = threading.Event()

    def held(argv: list[str], wired: Wiring) -> int:
        if "--server" in argv:
            assert fired.wait(5)
            raise gpunit.Interrupted(15)
        return 0

    status = session(
        root,
        generate=Calls(held),
        wiring=real(root, vocabulary),
        without=[out],
        kill=fired.set,
        watchdog_s=0.05,
    )

    assert status == 143
    assert f"isekai render {root} --without {out}` renders only the rest" in log(root)
    (record,) = records(root)
    assert record["outcome"] == "stopped"
    assert record["message"].startswith("the session reached its")
    assert record["message"].endswith("renders only the rest")


@pytest.mark.spec_exempt("structural: the ids a collection's runs/ lists")
def test_run_ids_of_a_root_that_is_no_directory_is_empty(tmp_path: Path) -> None:
    assert render.run_ids(tmp_path / "absent") == []
    assert render.run_ids(collection(tmp_path, "b", "a")) == ["a", "b"]


@pytest.mark.spec_exempt("structural: a session's line names its source after it")
def test_a_dependent_before_its_source_is_refused_naming_both(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    status = session(
        runs,
        "control-anime-wai=summon-anime-wai",
        "summon-anime-wai=1",
        opener=opener,
    )

    assert status == 1
    assert opener.opened == 0
    assert (
        "refused: 'control-anime-wai=summon-anime-wai' comes before its source "
        "'summon-anime-wai=1'; put the source first"
    ) in log(runs)


@pytest.mark.spec("cli:render-limit:a-chained-source-is-refused-before-the-pod")
def test_a_chained_source_is_refused_before_the_pod(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    status = session(
        runs,
        "control-anime-wai=summon-anime-wai",
        "summon-flat-anime-wai=control-anime-wai",
        opener=opener,
    )

    assert status == 1
    assert opener.opened == 0
    assert (
        "refused: 'summon-flat-anime-wai=control-anime-wai' takes its seeds from "
        "'control-anime-wai=summon-anime-wai', itself a source request; "
        "write 'summon-flat-anime-wai=summon-anime-wai' for the same seeds"
    ) in log(runs)


@pytest.mark.spec_exempt("structural: the verb's argument shape")
def test_a_request_of_another_shape_is_refused_into_the_log(tmp_path: Path) -> None:
    runs = collection(tmp_path)

    assert session(runs, "summon-anime-wai=0") == 1
    assert (
        "refused: 'summon-anime-wai=0' is not <flow>=<count> or <flow>=<source>"
    ) in log(runs)


@pytest.mark.spec("pod-image:session:a-busy-port-is-refused-before-the-session")
def test_a_port_that_already_answers_is_refused_before_the_session(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()

    assert session(runs, f"{FLOW}=1", opener=opener, busy=lambda port: True) == 1
    assert opener.opened == 0
    assert f"refused: 127.0.0.1:{render.PORT} already answers" in log(runs)


@pytest.mark.spec_exempt("structural: gpunit's outcomes become the verb's exit")
def test_a_lost_create_exits_3_and_a_failed_teardown_names_gpunit_down(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)

    def raising(fault: BaseException) -> FakeOpen:
        class Raising(FakeOpen):
            @contextmanager
            def _block(self) -> Iterator[FakeSession]:
                raise fault
                yield FakeSession()

        return Raising()

    # gpunit reads no .env, and the key lives only there: each remedy loads it.
    assert (
        session(
            runs, f"{FLOW}=1", opener=raising(gpunit.Lost()), given="20261024T091200Z"
        )
        == 3
    )
    assert "`uv run --env-file .env gpunit status` shows" in log(runs)
    assert "`uv run --env-file .env gpunit down` deletes it" in log(runs)
    failed = gpunit.TeardownFailed("the teardown failed")
    assert (
        session(runs, f"{FLOW}=1", opener=raising(failed), given="20261024T091201Z")
        == 1
    )
    assert "run `uv run --env-file .env gpunit down`" in log(runs)
    lost, torn = records(runs)
    assert (lost["steps"]["pod"], lost["outcome"]) == ("lost", "failed")
    assert lost["message"].startswith("the provider's answer was lost")
    assert (torn["steps"]["teardown"], torn["outcome"]) == ("failed", "failed")
    assert torn["message"].startswith("the session's teardown failed")
    assert lost["ended"] is not None
    assert torn["ended"] is not None


@pytest.mark.spec_exempt("structural: gpunit's outcomes become the verb's exit")
def test_a_failed_body_is_named_beside_a_failed_teardown(tmp_path: Path) -> None:
    runs = collection(tmp_path)
    failed = gpunit.TeardownFailed("the teardown failed")
    failed.__cause__ = Refusal("the endpoint never answered")

    class Raising(FakeOpen):
        @contextmanager
        def _block(self) -> Iterator[FakeSession]:
            raise failed
            yield FakeSession()

    assert session(runs, f"{FLOW}=1", opener=Raising()) == 1
    written = log(runs)
    body = written.index("refused: the endpoint never answered")
    assert body < written.index("refused: the session's teardown failed")
    (torn,) = records(runs)
    assert (torn["steps"]["teardown"], torn["outcome"]) == ("failed", "failed")
    assert torn["message"].startswith("the session's teardown failed")
    assert torn["ended"] is not None


@pytest.mark.spec("cli:refusals:refusal-names-the-remedy")
def test_a_refusal_naming_a_bare_gpunit_command_ends_on_one_that_loads_the_key(
    tmp_path: Path,
) -> None:
    def refusing(text: str) -> gpu.OpenSession:
        @contextmanager
        def block(
            cwd: Path,
            environ: Mapping[str, str],
            say: Callable[[str], None],
            limit_s: int,
        ) -> Iterator[FakeSession]:
            # What gpunit's `log.refuse` does through the sink it was handed.
            say(f"2026-10-10T12:00:00Z refused: {text}")
            raise gpunit.Refused(text)
            yield FakeSession()

        return block

    listed = "a gpunit-isekai pod already exists: abc (RUNNING); run gpunit down"
    runs = collection(tmp_path / "listed")
    assert session(runs, f"{FLOW}=1", opener=refusing(listed)) == 1
    lines = log(runs).splitlines()
    assert lines[-1].endswith("run `uv run --env-file .env gpunit down`")
    # A note, not a second refusal: one failure prints one `refused:` line.
    assert sum("refused:" in line for line in lines) == 1

    # The window's refusals name a bare `gpunit volume up` or `volume down`.
    window = {
        "no window volume is up; run gpunit volume up": "volume up",
        "the volume ends at 2026-10-10T13:00:00Z; shorten the ceiling or run gpunit "
        "volume up": "volume up",
        "volume abc passed its ceiling at 2026-10-10T13:00:00Z and is kept; "
        "run gpunit volume down": "volume down",
    }
    for index, (text, verb) in enumerate(window.items()):
        runs = collection(tmp_path / f"window{index}")
        assert session(runs, f"{FLOW}=1", opener=refusing(text)) == 1
        lines = log(runs).splitlines()
        assert lines[-1].endswith(f"run `uv run --env-file .env gpunit {verb}`")
        assert sum("refused:" in line for line in lines) == 1

    other = "no card in 'gpus' meets vram_gb and max_hourly"
    runs = collection(tmp_path / "other")
    assert session(runs, f"{FLOW}=1", opener=refusing(other)) == 1
    assert "gpunit" not in log(runs).splitlines()[-1]
    assert "--env-file" not in log(runs)


@pytest.mark.spec("cli:render-session:a-refused-session-exits-with-gpunits-code")
def test_a_refused_session_exits_with_gpunits_code(tmp_path: Path) -> None:
    reason = "no card in 'gpus' was placed"

    @contextmanager
    def block(
        cwd: Path,
        environ: Mapping[str, str],
        say: Callable[[str], None],
        limit_s: int,
    ) -> Iterator[FakeSession]:
        say(f"2026-10-10T12:00:00Z refused: {reason}")
        raise gpunit.Refused(reason, code=4)
        yield FakeSession()

    runs = collection(tmp_path)
    assert session(runs, f"{FLOW}=1", opener=block) == 4
    lines = log(runs).splitlines()
    assert lines[-1].startswith("no card in stock, per gpunit's line above")
    assert sum("refused:" in line for line in lines) == 1
    (record,) = records(runs)
    assert (record["outcome"], record["message"]) == ("failed", reason)


@pytest.mark.spec("cli:render-progress:each-image-of-the-total")
def test_a_session_reports_each_image_of_the_total_as_json(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    made = counted(tmp_path, schema, vocabulary, "ada", 0)
    root = tmp_path / "b" / "runs"
    wiring = real(root, vocabulary)
    asked = argparse.Namespace(runs=[root], requests=[], progress="json")
    seams = render.Seams(
        open_session=FakeOpen(),
        environ={},
        connect=lambda server: FakeComfyClient(),
        busy=lambda port: False,
        kill=lambda: None,
    )

    status = render.run_session(asked, wiring, _dispatch_argv, seams)

    assert status == 0, log(root)
    assert isinstance(wiring.out, io.StringIO)
    lines = [json.loads(line) for line in wiring.out.getvalue().splitlines()]
    images = [line for line in lines if line["step"] == "image"]
    assert [(line["n"], line["of"]) for line in images] == [(1, 2), (2, 2)]
    assert {(line["run"], line["flow"]) for line in images} == {(made.id, FLOW)}
    seeds = {path.stem for path in (made.path / FLOW / "outputs" / "002").glob("*.png")}
    assert {(line["version"], line["seed"]) for line in images} == {
        (2, seed) for seed in seeds
    }
    assert lines[-1] == {"step": "teardown", "state": "done"}
    # The prose is the caller's to log, so the session writes no line of it twice.
    assert isinstance(wiring.err, io.StringIO)
    assert f"{made.id}: rendered" in wiring.err.getvalue()
    assert not (root.parent / "log.txt").exists()


@pytest.mark.spec("cli:render-progress:a-refused-session-reports-its-teardown")
def test_a_session_whose_endpoint_never_answers_reports_its_teardown(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    wiring = wired(runs)
    silent = FakeComfyClient(
        report_failure=TransportFailure("transient", "connection refused")
    )
    seams = render.Seams(
        open_session=FakeOpen(),
        environ={},
        connect=lambda server: silent,
        busy=lambda port: False,
        kill=lambda: None,
        wait_s=0,
    )
    asked = argparse.Namespace(runs=[runs], requests=[f"{FLOW}=1"], progress="json")

    status = render.run_session(asked, wiring, Calls(), seams)

    assert status == 1
    assert isinstance(wiring.out, io.StringIO)
    lines = [json.loads(line) for line in wiring.out.getvalue().splitlines()]
    assert lines[-1] == {"step": "teardown", "state": "done"}


def records(runs: Path) -> list[dict[str, Any]]:
    """Return the collection's session records, by name."""
    folder = runs.parent / SESSIONS
    return [json.loads(path.read_text()) for path in sorted(folder.glob("*.json"))]


def landing(*seeds: str, seen: list[dict[str, Any]]) -> Calls:
    """Return a `generate` stub landing each seed, noting the record after each."""

    def land(argv: list[str], wired: Wiring) -> int:
        if "--server" not in argv:
            return 0
        runs = Path(argv[argv.index("--runs") + 1])
        for seed in seeds:
            line: dict[str, object] = {"run": "r1", "flow": FLOW, "digest": "d1"}
            line |= {"stage": "render", "state": "done", "version": 1, "seed": seed}
            print(json.dumps(line), file=wired.out)
            seen.extend(records(runs))
        return 0

    return Calls(land)


@pytest.mark.spec("cli:render-session:a-session-writes-its-record")
def test_a_session_writes_its_record_of_each_image_and_no_price(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)

    assert session(runs, f"{FLOW}=2", generate=landing("7", "8", seen=[])) == 0

    (record,) = records(runs)
    assert record["schema"] == {"name": "session", "version": 1}
    assert record["images"] == [
        {"digest": "d1", "flow": FLOW, "version": 1, "seed": seed}
        for seed in ("7", "8")
    ]
    assert (record["outcome"], record["message"]) == ("done", None)
    assert record["asked"] == {FLOW: 2}
    assert record["steps"] == {"pod": "ready", "teardown": "done"}
    assert record["ended"] is not None
    assert record["collection_order"] == [runs.parent.name]
    assert set(record) == {
        "schema", "id", "started", "ended", "limit", "asked", "planned", "steps",
        "images", "outcome", "message", "collection_order",
    }  # fmt: skip


@pytest.mark.spec("cli:render-session:the-record-plans-each-photograph")
def test_the_record_plans_each_run_and_flow_with_its_images(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    lacking = counted(tmp_path, schema, vocabulary, "ada", 0)
    half = counted(tmp_path, schema, vocabulary, "beatrix", 1)
    root = tmp_path / "b" / "runs"
    counts = collection(tmp_path / "counts", "r1", "r2")

    assert session(root) == 0, log(root)
    assert session(counts, f"{FLOW}=3") == 0, log(counts)

    ((short,), (asked,)) = records(root), records(counts)
    assert sorted(short["planned"], key=lambda one: one["images"]) == [
        {"digest": half.digest, "flow": FLOW, "images": 1},
        {"digest": lacking.digest, "flow": FLOW, "images": 2},
    ]
    assert asked["planned"] == [
        {"digest": run_id, "flow": FLOW, "images": 3} for run_id in ("r1", "r2")
    ]


@pytest.mark.spec("cli:render-session:each-collection-holds-its-record")
def test_each_collection_holds_its_record_of_the_shared_session(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    first = counted(tmp_path, schema, vocabulary, "ada", 0, held="one")
    second = counted(tmp_path, schema, vocabulary, "beatrix", 1, held="two")
    roots = [tmp_path / "one" / "runs", tmp_path / "two" / "runs"]
    given = "20261024T091200Z"
    # An id one collection already holds refuses, and withdraws the other's record.
    taken = roots[1].parent / SESSIONS / "20261024T091159Z.json"
    taken.parent.mkdir()
    taken.write_text("{}")
    opener = FakeOpen()
    wiring = real(roots[0], vocabulary)
    assert session(roots, wiring=wiring, given=taken.stem, opener=opener) == 1
    assert opener.opened == 0
    assert not (roots[0].parent / SESSIONS / taken.name).exists()
    taken.unlink()

    status = session(
        roots,
        generate=_dispatch_argv,
        wiring=real(roots[0], vocabulary),
        given=given,
    )

    assert status == 0, log(roots[0])
    ((one,), (two,)) = records(roots[0]), records(roots[1])
    assert (one["id"], two["id"]) == (given, given)
    assert (one["collections"], two["collections"]) == (["two"], ["one"])
    assert {image["digest"] for image in one["images"]} == {first.digest}
    assert {image["digest"] for image in two["images"]} == {second.digest}
    assert (len(one["images"]), len(two["images"])) == (2, 1)
    assert one["planned"] == [{"digest": first.digest, "flow": FLOW, "images": 2}]
    assert two["planned"] == [{"digest": second.digest, "flow": FLOW, "images": 1}]
    assert (one["asked"], two["asked"]) == ({FLOW: 2}, {FLOW: 1})
    for record in (one, two):
        assert record["collection_order"] == ["one", "two"]
        assert record["steps"] == {"pod": "ready", "teardown": "done"}
        assert record["outcome"] == "done"
    for root in roots:
        assert f"{first.id}: rendered" in log(root)
        assert f"{second.id}: rendered" in log(root)


@pytest.mark.spec("cli:render-session:the-record-follows-each-image")
def test_the_record_reads_running_with_the_first_image_before_the_second(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    seen: list[dict[str, Any]] = []

    assert session(runs, f"{FLOW}=2", generate=landing("7", "8", seen=seen)) == 0

    first = seen[0]
    assert first["outcome"] == "running"
    assert [image["seed"] for image in first["images"]] == ["7"]
    assert first["ended"] is None


@pytest.mark.spec("cli:render-session:the-given-id-names-the-record")
def test_the_given_id_names_the_record_and_another_shape_is_refused(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    given = "20261024T091200Z"

    assert session(runs, f"{FLOW}=1", given=given) == 0

    named = runs.parent / SESSIONS / f"{given}.json"
    assert json.loads(named.read_text())["id"] == given
    # The id the start writes is one the flag reads.
    assert SESSION_ID.fullmatch(session_id(datetime.now(UTC)))
    assert (
        build_parser().parse_args(["render", str(runs), "--session", given]).session
        == given
    )
    # The id names a file, so no other shape reaches a path.
    with pytest.raises(SystemExit):
        build_parser().parse_args(["render", str(runs), "--session", "../x"])


@pytest.mark.spec("cli:render-session:a-session-writes-its-record")
def test_render_through_the_parser_writes_the_sessions_record(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    seams = render.Seams(
        open_session=FakeOpen(),
        environ={},
        connect=lambda server: FakeComfyClient(),
        busy=lambda port: False,
        kill=lambda: None,
    )

    status = _dispatch_argv(
        ["render", str(root)],
        dataclasses.replace(real(root, vocabulary), session=seams),
    )

    assert status == 0
    (record,) = records(root)
    assert record["outcome"] == "done"


@pytest.mark.spec("cli:render-session:a-refusal-before-renting-writes-none")
def test_a_request_with_no_collection_is_refused_at_parse_time(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stopped:
        build_parser().parse_args(["render", f"{FLOW}=1"])

    assert stopped.value.code == 2
    assert "name at least one collection's runs/" in capsys.readouterr().err


@pytest.mark.spec("cli:render-session:a-refusal-before-renting-writes-none")
def test_a_session_refused_before_renting_writes_no_record(tmp_path: Path) -> None:
    runs = collection(tmp_path)

    assert session(runs, f"{FLOW}=1", busy=lambda port: True) == 1

    assert not (runs.parent / SESSIONS).exists()


@pytest.mark.spec("cli:render-session:a-refusal-before-renting-writes-none")
def test_a_folder_without_links_or_locks_refuses_before_renting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import errno
    import fcntl

    from isekai.foundation import atomic_write

    runs = collection(tmp_path)
    folder = runs.parent / SESSIONS

    def unsupported(*args: object) -> None:
        raise OSError(errno.ENOTSUP, "Operation not supported")

    def lockless(*args: object) -> None:
        raise OSError(errno.ENOLCK, "No locks available")

    for target, name, fault in (
        (atomic_write.os, "link", unsupported),
        (fcntl, "flock", lockless),
    ):
        with monkeypatch.context() as patched:
            patched.setattr(target, name, fault)
            wiring, opener = wired(runs), FakeOpen()
            assert session(runs, f"{FLOW}=1", opener=opener, wiring=wiring) == 1
            assert opener.opened == 0
            assert isinstance(wiring.err, io.StringIO)
            assert f"refused: {folder}" in wiring.err.getvalue()
            assert list(folder.glob("*.json")) == []
            assert list(folder.glob("*.partial")) == []
            # The reader on such a folder reads no render running, and never crashes.
            (folder / "20261024T091200Z.lock").touch()
            assert not render.record_running(folder / "20261024T091200Z.json")


TIMING = render.Timing(
    boot_s=600,
    per_image_s=60,
    per_edit_s=30,
    models_s=360,
    style_models_s=120,
    per_video_s=360,
    teardown_s=120,
    limit_factor=1.5,
    volume_rate=0.005,
)


@pytest.mark.spec("cli:render-limit:the-estimate-comes-from-durations")
def test_the_estimate_takes_the_median_of_recorded_durations(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    made = approved(tmp_path, schema, vocabulary, "ada")
    flow = load_flow(FLOW)
    prepare(made, {FLOW: flow})
    ticks = iter([0.0, 80.0, 0.0, 90.0, 0.0, 400.0])
    stage_render(made, flow, FakeComfyClient(), seeds=[1, 2, 3], clock=ticks.__next__)
    recorded = {FLOW: render.recent(made.path.parent, [made.id], FLOW)}

    got = render.estimate({FLOW: 4}, recorded, TIMING, 3 * 60 * 60)

    assert sorted(recorded[FLOW]) == [80.0, 90.0, 400.0]
    assert got.seconds == 600 + 4 * 90 + 120
    assert got.limit_s == (600 + 4 * 90 + 120) * 1.5


@pytest.mark.spec("cli:render-limit:one-boot-for-many-collections")
def test_one_boot_and_teardown_hold_every_collections_images(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    flow = load_flow(FLOW)
    fast = approved(tmp_path, schema, vocabulary, "ada", held="one")
    slow = approved(tmp_path, schema, vocabulary, "beatrix", held="two")
    for made, ticks in (
        (fast, [0.0, 80.0, 0.0, 90.0, 0.0, 100.0]),
        (slow, [0.0, 400.0]),
    ):
        prepare(made, {FLOW: flow})
        seeds = list(range(1, len(ticks) // 2 + 1))
        stage_render(
            made, flow, FakeComfyClient(), seeds=seeds, clock=iter(ticks).__next__
        )
    work = [
        (fast.path.parent, [fast.id], {FLOW: 2}),
        (slow.path.parent, [slow.id], {FLOW: 1}),
    ]

    got = render.estimated(work, TIMING, 3 * 60 * 60)

    # Each collection's images at its own median, not the pooled one.
    assert got.seconds == 600 + 2 * 90 + 1 * 400 + 120


@pytest.mark.spec("cli:render-limit:the-configured-figure-without-records")
def test_with_no_recorded_duration_the_configured_time_per_image_is_used() -> None:
    got = render.estimate({FLOW: 10}, {FLOW: []}, TIMING, 3 * 60 * 60)

    assert got.seconds == 600 + 10 * 60 + 120
    assert got.limit_s == (600 + 10 * 60 + 120) * 1.5


def _edit_records(group: Path, seeds: Sequence[int], **recorded: float) -> None:
    """Write an edit record for each of `seeds` in `group`, holding `recorded` more."""
    group.mkdir(parents=True, exist_ok=True)
    for seed in seeds:
        record = {"schema": EDIT_FILE.schema, **recorded}
        (group / f"{seed}.edit-1.json").write_text(json.dumps(record))


@pytest.mark.spec("edit:edit-limit:the-configured-figure-without-records")
def test_edit_limit_with_no_recorded_edit_the_configured_time_per_edit_is_used() -> (
    None
):
    held = Path("b/runs")

    got = render.estimate({}, {}, TIMING, 3 * 60 * 60, {held: 4}, {held: []})

    assert got.seconds == 600 + 4 * 30 + 120
    assert got.limit_s == (600 + 4 * 30 + 120) * 1.5


@pytest.mark.spec("edit:edit-limit:the-configured-figure-without-records")
def test_edit_limit_a_median_below_the_figure_takes_the_figure() -> None:
    held = Path("b/runs")

    got = render.estimate({}, {}, TIMING, 3 * 60 * 60, {held: 2}, {held: [5.0, 9.0]})

    assert got.seconds == 600 + 2 * 30 + 120


@pytest.mark.spec("edit:edit-limit:a-median-above-the-figure-is-used")
def test_edit_limit_a_median_above_the_figure_is_used_for_each_pending_edit() -> None:
    held = Path("b/runs")
    recorded = {held: [40.0, 50.0, 200.0]}

    got = render.estimate({}, {}, TIMING, 3 * 60 * 60, {held: 2}, recorded)

    assert got.seconds == 600 + 2 * 50 + 120


@pytest.mark.spec("edit:edit-limit:a-median-above-the-figure-is-used")
def test_edit_limit_the_recorded_durations_are_the_newest_records_in_the_collection(
    tmp_path: Path,
) -> None:
    root = collection(tmp_path, "r1", "r2")
    _edit_records(root / "r1" / FLOW / "outputs" / "001", [1, 2], duration=90.0)
    _edit_records(root / "r2" / FLOW / "outputs" / "001", [3], duration=300.0)
    _edit_records(root / "r2" / FLOW / "outputs" / "001", [4])

    assert sorted(render.recent_edits(root, ["r1", "r2"])) == [90.0, 90.0, 300.0]

    got = render.estimated([(root, ["r1", "r2"], {})], TIMING, 3 * 60 * 60, {root: 3})

    # The median of 90, 90 and 300 is 90, and each of three pending edits takes it.
    assert got.seconds == 600 + 3 * 90 + 120


@pytest.mark.spec("edit:edit-limit:a-median-above-the-figure-is-used")
def test_edit_limit_takes_the_newest_records_when_there_are_more_than_the_window(
    tmp_path: Path,
) -> None:
    root = collection(tmp_path, "r1")
    group = root / "r1" / FLOW / "outputs" / "001"
    _edit_records(group, [1], duration=9999.0)
    _edit_records(group, range(2, render.RECENT + 2), duration=1.0)
    for seed in range(1, render.RECENT + 2):
        path = group / f"{seed}.edit-1.json"
        os.utime(path, (seed, seed))

    assert render.recent_edits(root, ["r1"]) == [1.0] * render.RECENT


@pytest.mark.spec("edit:edit-limit:the-quote-and-the-session-agree")
def test_edit_limit_the_quote_and_the_session_take_the_edits_from_one_function(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    short = counted(tmp_path, schema, vocabulary, "ada", 1)
    root = tmp_path / "b" / "runs"
    group = short.path / FLOW / "outputs" / "002"
    _edit_records(group, range(100, 140))
    quoted = render.quote([root], real(root, vocabulary))
    opener = FakeOpen()

    status = session(root, opener=opener, generate=Calls())

    timing = render.load_timing()
    assert status == 0, log(root)
    assert quoted.estimate.seconds == (
        timing.boot_s + timing.per_image_s + 40 * timing.per_edit_s + timing.teardown_s
    )
    assert quoted.estimate.limit_s > render.FLOOR_S
    assert opener.limits == [quoted.estimate.limit_s]


@pytest.mark.spec("edit:edit-limit:the-quote-and-the-session-agree")
def test_edit_limit_a_collection_with_only_pending_edits_is_quoted_as_it_runs(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    short = counted(tmp_path, schema, vocabulary, "ada", 1, held="short")
    done = counted(tmp_path, schema, vocabulary, "bea", 2, held="done")
    only = tmp_path / "done" / "runs"
    _edit_records(done.path / FLOW / "outputs" / "002", range(100, 140))
    both = [tmp_path / "short" / "runs", only]

    alone = render.quote([only], real(only, vocabulary))
    mixed = render.quote(both, real(both[0], vocabulary))

    timing = render.load_timing()
    edits = 40 * timing.per_edit_s
    assert short.path.parent.parent == both[0].parent
    assert list(alone.shorts) == [only]
    assert alone.images == 0
    assert alone.blocked is None
    assert alone.estimate.seconds == timing.boot_s + edits + timing.teardown_s
    assert list(mixed.shorts) == both
    assert mixed.estimate.seconds == (
        timing.boot_s + timing.per_image_s + edits + timing.teardown_s
    )


@pytest.mark.spec("ui:render:a-bake-alone-is-a-session")
def test_bake_quote_a_collection_holding_a_bake_alone_is_kept_and_priced(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    done = counted(tmp_path, schema, vocabulary, "bea", 2, held="done")
    only = tmp_path / "done" / "runs"
    group = done.path / FLOW / "outputs" / "002"
    _edit_records(group, [100, 101])

    quoted = render.quote([only], real(only, vocabulary))

    timing = render.load_timing()
    assert list(quoted.shorts) == [only]
    assert quoted.images == 0
    assert quoted.bakes == 2
    assert quoted.edits[only].records == (
        group / "100.edit-1.json",
        group / "101.edit-1.json",
    )
    assert quoted.blocked is None
    assert quoted.estimate.seconds == (
        timing.boot_s + 2 * timing.per_edit_s + timing.teardown_s
    )


@pytest.mark.spec_exempt("structural: the quote holds the edits of each root asked")
def test_bake_quote_every_root_asked_has_its_edits_and_the_bakes_add_up(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    counted(tmp_path, schema, vocabulary, "ada", 1, held="short")
    done = counted(tmp_path, schema, vocabulary, "bea", 2, held="done")
    _edit_records(done.path / FLOW / "outputs" / "002", [100, 101, 102])
    both = [tmp_path / "short" / "runs", tmp_path / "done" / "runs"]

    quoted = render.quote(both, real(both[0], vocabulary))

    assert list(quoted.edits) == both
    assert [held.count for held in quoted.edits.values()] == [0, 3]
    assert quoted.edits[both[0]].records == ()
    assert quoted.bakes == 3


@pytest.mark.spec("ui:render:nothing-short-disables-render")
def test_bake_quote_blocked_names_nothing_short_only_without_images_and_bakes(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    done = counted(tmp_path, schema, vocabulary, "bea", 2, held="done")
    only = tmp_path / "done" / "runs"

    bare = render.quote([only], real(only, vocabulary))
    _edit_records(done.path / FLOW / "outputs" / "002", [100])
    baked = render.quote([only], real(only, vocabulary))

    assert (bare.images, bare.bakes) == (0, 0)
    assert bare.blocked == render.NOTHING_SHORT
    assert (baked.images, baked.bakes) == (0, 1)
    assert baked.blocked is None


@pytest.mark.spec("cli:render-limit:a-fast-median-takes-the-figure")
def test_a_median_below_the_configured_figure_takes_the_figure() -> None:
    got = render.estimate({FLOW: 4}, {FLOW: [30.0, 36.0, 40.0]}, TIMING, 3 * 60 * 60)

    assert got.seconds == 600 + 4 * 60 + 120


@pytest.mark.spec("cli:render-limit:a-short-session-takes-the-floor")
def test_a_short_sessions_limit_is_the_hold_plus_five_minutes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    short = dataclasses.replace(render.load_timing(), boot_s=60)
    monkeypatch.setattr(render, "load_timing", lambda: short)

    got = render.estimate({FLOW: 1}, {}, render.load_timing(), 3 * 60 * 60)

    assert got.seconds * 1.5 < render.HOLD_SECONDS + 300
    assert got.limit_s == render.HOLD_SECONDS + 300
    assert session(runs, f"{FLOW}=1", opener=opener) == 0
    assert opener.limits == [render.HOLD_SECONDS + 300]
    assert f"session limit {render.HOLD_SECONDS + 300}s" in log(runs)


@pytest.mark.spec("cli:render-limit:above-the-ceiling-is-refused")
def test_a_limit_above_gpunit_tomls_ceiling_is_refused_before_renting(
    tmp_path: Path,
) -> None:
    runs = collection(tmp_path)
    opener = FakeOpen()
    calls = Calls()
    ceiling = gpunit.load_spec(REPOSITORY / "gpunit.toml").ceiling_s
    over = argparse.Namespace(runs=[runs], requests=[f"{FLOW}=1"], limit=ceiling + 1)

    status = render.run_session(
        over,
        wired(runs),
        calls,
        dataclasses.replace(render.Seams(), open_session=opener),
    )

    assert status == 1
    assert (opener.opened, calls.lines) == (0, [])
    assert f"above gpunit.toml's ceiling of {ceiling}s" in log(runs)


@pytest.mark.spec_exempt("structural: one port, declared in gpunit.toml and here")
def test_the_port_the_verb_reads_is_the_one_gpunit_toml_forwards() -> None:
    spec = tomllib.loads((REPOSITORY / "gpunit.toml").read_text())
    assert spec["ports"] == [render.PORT]


@pytest.mark.spec_exempt("structural: one ceiling, declared in gpunit.toml and here")
def test_the_limit_never_passes_gpunit_tomls_ceiling() -> None:
    spec = gpunit.load_spec(REPOSITORY / "gpunit.toml")
    timing = render.load_timing()

    whole_day = render.estimate({FLOW: 24 * 60}, {}, timing, spec.ceiling_s)

    assert gpu.bounds(REPOSITORY).ceiling_s == spec.ceiling_s
    assert whole_day.limit_s == spec.ceiling_s


@pytest.mark.spec_exempt("structural: the .env reader gpunit's environ is built from")
def test_the_env_file_is_read_as_key_value_lines(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "# a comment\n\nRUNPOD_API_KEY=\"k1\"\nOTHER='two words'\nBARE=v\nnoise\n"
        'export EXPORTED=e\nCOMMENTED=c # a note\nHASHED=a#b\nQUOTED="q # kept"\n'
        "EMPTY=\nBLANK=''\n"
    )

    assert gpu.read_env(env) == {
        "RUNPOD_API_KEY": "k1",
        "OTHER": "two words",
        "BARE": "v",
        "EXPORTED": "e",
        "COMMENTED": "c",
        "HASHED": "a#b",
        "QUOTED": "q # kept",
    }
    assert gpu.read_env(tmp_path / "absent") == {}


@pytest.mark.spec("cli:render-session:an-owned-id-is-refused")
def test_an_owned_session_id_refuses_before_renting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = collection(tmp_path)
    given = "20261024T091200Z"
    assert session(runs, f"{FLOW}=1", given=given) == 0
    path = runs.parent / SESSIONS / f"{given}.json"
    previous = path.read_bytes()
    for chosen in (given, None):
        monkeypatch.setattr(render, "session_id", lambda moment: given)
        opener = FakeOpen()
        assert session(runs, f"{FLOW}=1", given=chosen, opener=opener) == 1
        assert opener.opened == 0
        assert path.read_bytes() == previous


@pytest.mark.spec("cli:render-session:concurrent-starts-reserve-one-record")
def test_concurrent_starts_reserve_one_whole_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from isekai.foundation.refusal import Refusal

    barrier = threading.Barrier(2)

    def start() -> bool:
        record = render.Record(tmp_path, "20261024T091200Z", 1200, {FLOW: 1})
        barrier.wait(timeout=5)
        try:
            record.open()
        except Refusal:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as workers:
        outcomes = list(workers.map(lambda _: start(), range(2)))
    assert sorted(outcomes) == [False, True]
    record = json.loads((tmp_path / "20261024T091200Z.json").read_text())
    assert record["outcome"] == "running"
    assert record["asked"] == {FLOW: 1}

    # Even a writer outside the lifetime-lock protocol cannot be replaced in the
    # gap before publication. The complete record that won stays byte-for-byte.
    from isekai.foundation import atomic_write

    original = atomic_write.os.link
    occupied = tmp_path / "20261024T091201Z.json"
    previous = (tmp_path / "20261024T091200Z.json").read_bytes()

    def raced(source: str, destination: Path) -> None:
        destination.write_bytes(previous)
        original(source, destination)

    monkeypatch.setattr(atomic_write.os, "link", raced)
    with pytest.raises(Refusal, match="already exists"):
        render.Record(tmp_path, "20261024T091201Z", 1200, {FLOW: 2}).open()
    assert occupied.read_bytes() == previous
    assert list(tmp_path.glob("*.partial")) == []


# --- the Civitai files a queue names --------------------------------------------

CARTOON = "Sakimi_Cartoon_Ill.safetensors"
CIVITAI_KEY = "sekret"


def civitai_flows(root: Path) -> Path:
    """Return a flows folder whose `FLOW` offers its own model, then a Civitai LoRA.

    The second choice, `cartoon`, names `CARTOON`; the first names a LoRA no
    Civitai entry declares.
    """
    flows = root / "flows"
    shutil.copytree(load_flow(FLOW).path, flows / FLOW)
    graph_path = flows / FLOW / "graph.json"
    graph = json.loads(graph_path.read_text())
    graph["36"] = {
        "class_type": "LoraLoader",
        "inputs": {
            "lora_name": "own.safetensors",
            "strength_model": 1.0,
            "strength_clip": 1.0,
            "model": ["1", 0],
            "clip": ["1", 1],
        },
    }
    graph_path.write_text(json.dumps(graph))
    manifest = flows / FLOW / "flow.json"
    document = json.loads(manifest.read_text())
    document["nodes"]["lora"] = "36"
    (own,) = document["model_choices"]
    document["model_choices"] = [
        {**own, "lora": {"name": "own.safetensors", "strength": 1.0}},
        {
            "id": "cartoon",
            "label": "Cartoon",
            "lora": {"name": CARTOON, "strength": 0.6},
        },
    ]
    manifest.write_text(json.dumps(document))
    return flows


def cartoon_file() -> CivitaiFile:
    """Return the Civitai manifest's entry for `CARTOON`."""
    (found,) = [file for file in load_civitai_models() if file.dest.endswith(CARTOON)]
    return found


@dataclass
class Asks:
    """An `ask_link` stand-in: each file and key it is asked, and its answer."""

    answer: Callable[[CivitaiFile], str] = lambda file: (
        f"https://b2.civitai.com/{file.dest}?grant=g"
    )
    asked: list[tuple[str, str]] = field(default_factory=list)

    def __call__(self, file: CivitaiFile, key: str) -> str:
        self.asked.append((file.dest, key))
        return self.answer(file)


def queued_cartoon(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, model: str | None
) -> tuple[Path, Wiring]:
    """Return a runs root of one run approving `model`, on the scratch flows."""
    flows = civitai_flows(tmp_path)
    approved(
        tmp_path,
        schema,
        vocabulary,
        "ada",
        offering=load_flow(FLOW, flows),
        model=model,
    )
    runs = tmp_path / "b" / "runs"
    return runs, dataclasses.replace(wired(runs), flows_dir=flows)


@pytest.mark.spec_exempt("structural: the files a queue's choices name")
def test_civitai_a_queue_names_the_files_its_choices_need(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    flows = civitai_flows(tmp_path)
    offering = load_flow(FLOW, flows)
    own = approved(tmp_path, schema, vocabulary, "ada", offering=offering)
    bea, cy = (
        approved(tmp_path, schema, vocabulary, name, offering=offering, model="cartoon")
        for name in ("bea", "cy")
    )
    runs = tmp_path / "b" / "runs"
    wiring = dataclasses.replace(wired(runs), flows_dir=flows)

    def line(*planned: tuple[str, int]) -> Line:
        return Line(runs, FLOW, ("--flow", FLOW), ("--runs", str(runs)), planned)

    both = [line((own.id, 1), (bea.id, 1)), line((cy.id, 2))]
    assert civitai_of(both, wiring) == (cartoon_file(),)
    assert civitai_of([line((own.id, 1))], wiring) == ()
    assert civitai_of([line((bea.id, 0))], wiring) == ()
    assert civitai_of([], wiring) == ()
    # The tracked flow offers no Civitai file, so no approval of it is read.
    assert civitai_of([line((bea.id, 1))], wired(runs)) == ()


@pytest.mark.spec("cli:render-civitai:the-key-reaches-no-session-and-no-log")
def test_civitai_the_key_reaches_no_session_and_no_log(
    tmp_path: Path,
    schema: Schema,
    vocabulary: Vocabulary,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    opener, asks = FakeOpen(), Asks()
    environ = {"CIVITAI_API_KEY": CIVITAI_KEY, "RUNPOD_API_KEY": "runpod"}

    status = session(
        runs, f"{FLOW}=1", opener=opener, wiring=wiring, environ=environ, ask_link=asks
    )

    assert status == 0, log(runs)
    assert asks.asked == [(cartoon_file().dest, CIVITAI_KEY)]
    assert opener.environs == [{"RUNPOD_API_KEY": "runpod"}]
    # The log tees every line the session says, on either stream.
    assert "session limit" in log(runs)
    assert CIVITAI_KEY not in log(runs)
    assert CIVITAI_KEY not in json.dumps(records(runs))
    # gpunit's own verbs are handed the environment less the key too.
    started = subprocess.Popen
    handed: list[Mapping[str, str]] = []

    def recorded(argv: list[str], **kwargs: Any) -> subprocess.Popen[str]:  # noqa: ANN401 -- Popen's
        handed.append(kwargs["env"])
        return started([sys.executable, "-c", ""], **kwargs)

    monkeypatch.setenv("CIVITAI_API_KEY", CIVITAI_KEY)
    monkeypatch.setattr(gpu.subprocess, "Popen", recorded)
    assert gpu.run_gpunit(["status"], lambda line: None).code == 0
    # By name alone, so a failure prints no value of this machine's environment.
    (names,) = [sorted(env) for env in handed]
    assert "CIVITAI_API_KEY" not in names
    assert "PATH" in names


@pytest.mark.spec("cli:render-civitai:a-queue-naming-a-civitai-file-needs-the-key")
@pytest.mark.parametrize(
    "environ", [{}, {"CIVITAI_API_KEY": ""}], ids=["absent", "empty"]
)
def test_civitai_a_queue_naming_a_file_needs_the_key(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary, environ: dict[str, str]
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    opener, asks = FakeOpen(), Asks()

    status = session(
        runs, f"{FLOW}=1", opener=opener, wiring=wiring, environ=environ, ask_link=asks
    )

    assert status == 1
    assert (opener.opened, asks.asked, records(runs)) == (0, [], [])
    refused = log(runs)
    assert f"refused: {cartoon_file().dest}" in refused
    assert "CIVITAI_API_KEY" in refused


@pytest.mark.spec("cli:render-civitai:a-refused-link-ends-the-session-before-renting")
def test_civitai_a_refused_link_ends_the_session_before_renting(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    opener = FakeOpen()

    def refuse(file: CivitaiFile) -> str:
        raise Refusal(f"Civitai no longer offers {file.dest} (status 404)")

    asks = Asks(answer=refuse)
    environ = {"CIVITAI_API_KEY": CIVITAI_KEY}

    status = session(
        runs, f"{FLOW}=1", opener=opener, wiring=wiring, environ=environ, ask_link=asks
    )

    assert status == 1
    assert (opener.opened, records(runs)) == (0, [])
    assert asks.asked == [(cartoon_file().dest, CIVITAI_KEY)]
    assert f"refused: Civitai no longer offers {cartoon_file().dest}" in log(runs)


@pytest.mark.spec("cli:render-civitai:a-queue-naming-no-civitai-file-asks-nothing")
def test_civitai_a_queue_naming_no_file_asks_nothing(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, None)
    opener = FakeOpen()

    def unasked(file: CivitaiFile) -> str:
        raise AssertionError(f"Civitai was asked for {file.dest}")

    landings = Landings()
    status = session(
        runs,
        f"{FLOW}=1",
        opener=opener,
        wiring=wiring,
        environ={},
        ask_link=Asks(unasked),
        ssh_run=landings,
    )

    assert status == 0, log(runs)
    assert opener.opened == 1
    assert landings.calls == []
    (record,) = records(runs)
    assert record["outcome"] == "done"


KEYED = {"CIVITAI_API_KEY": CIVITAI_KEY}


@pytest.mark.spec("cli:render-civitai:the-files-land-before-the-first-render")
def test_civitai_the_files_land_before_the_first_render(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    opener, calls = FakeOpen(), Calls()

    def seen() -> object:
        steps = records(runs)[0]["steps"]
        return opener.opened, len(calls.rendered()), steps

    landings = Landings(seen=seen)

    status = session(
        runs,
        f"{FLOW}=1",
        generate=calls,
        opener=opener,
        wiring=wiring,
        environ=KEYED,
        ask_link=Asks(),
        ssh_run=landings,
    )

    assert status == 0, log(runs)
    # Once the endpoint answered, which steps the pod ready, and before any render.
    assert landings.saw == [(1, 0, {"pod": "ready"})]
    assert len(calls.rendered()) == 1
    ((argv, _),) = landings.calls
    ssh = FakeSession().ssh
    assert argv[0] == ssh[0]
    assert argv[-1] == gpu.CIVITAI_COMMAND


@pytest.mark.spec("cli:render-civitai:the-files-land-before-the-first-render")
def test_civitai_a_landing_that_fails_ends_the_session_with_nothing_rendered(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    opener, calls = FakeOpen(), Calls()
    refused = f"{cartoon_file().dest}: refused: URLError\n".encode()
    landings = Landings([(1, refused)] * gpu.LAND_TRIES)

    status = session(
        runs,
        f"{FLOW}=1",
        generate=calls,
        opener=opener,
        wiring=wiring,
        environ=KEYED,
        ask_link=Asks(),
        ssh_run=landings,
    )

    assert status == 1
    assert len(landings.calls) == gpu.LAND_TRIES
    assert calls.rendered() == []
    assert (opener.opened, opener.closed) == (1, 1)
    assert isinstance(opener.ended, Refusal)
    (record,) = records(runs)
    assert (record["outcome"], record["steps"]["teardown"]) == ("failed", "done")
    said = log(runs)
    assert (
        f"refused: the Civitai files did not land on the pod in {gpu.LAND_TRIES}"
        in said
    )
    assert "nothing rendered; render again, which asks for new links" in said
    assert "b2.civitai.com" not in said


@pytest.mark.spec("model-provisioning:landing:the-pod-is-sent-links-and-never-the-key")
def test_civitai_the_landing_argv_and_input_hold_no_key(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    runs, wiring = queued_cartoon(tmp_path, schema, vocabulary, "cartoon")
    asks, landings = Asks(), Landings()

    status = session(
        runs,
        f"{FLOW}=1",
        wiring=wiring,
        environ=KEYED | {"RUNPOD_API_KEY": "runpod"},
        ask_link=asks,
        ssh_run=landings,
    )

    assert status == 0, log(runs)
    ((argv, sent),) = landings.calls
    link = asks.answer(cartoon_file())
    text = sent.decode()
    assert CIVITAI_KEY not in " ".join(argv)
    assert CIVITAI_KEY not in text
    assert link not in " ".join(argv)
    assert link in text
    assert text.startswith('ROOT = "/opt/ComfyUI/models"\n')
    assert CIVITAI_KEY not in log(runs)


@pytest.mark.spec(
    "cli:render-limit:the-landing-is-in-the-estimate-when-a-choice-names-a-civitai-file"
)
def test_civitai_the_landing_is_in_the_estimate_when_a_choice_names_a_file(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    keyed = gpu.Seams(environ=KEYED)
    queued: dict[str | None, tuple[Path, Wiring]] = {}
    for model in ("cartoon", None):
        root = tmp_path / str(model)
        root.mkdir()
        queued[model] = queued_cartoon(root, schema, vocabulary, model)
    cartoon, plain = (
        render.quote([runs], dataclasses.replace(wiring, session=keyed))
        for runs, wiring in queued.values()
    )
    timing = render.load_timing()

    assert cartoon.estimate.seconds == plain.estimate.seconds + timing.style_models_s
    assert (cartoon.landing_s, plain.landing_s) == (timing.style_models_s, 0.0)
    assert plain.estimate.limit_s > render.FLOOR_S
    # The session takes the quote's estimate, the landing with it.
    runs, wiring = queued["cartoon"]
    opener = FakeOpen()
    status = session(runs, opener=opener, wiring=wiring, environ=KEYED, ask_link=Asks())
    assert status == 0, log(runs)
    assert opener.limits == [cartoon.estimate.limit_s]
