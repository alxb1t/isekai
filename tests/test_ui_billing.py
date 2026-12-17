"""What may be billing, read from gpunit's records, and when an alert clears.

gpunit is a double here: a `Volume` whose verbs write or delete record files in a
temporary `.gpunit/`, as gpunit would, and reach nothing.
"""

import json
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from isekai.boundary.gpu import GpunitExit, Say, Seams, Volume  # noqa: E402
from isekai.interface.ui import HOST, events  # noqa: E402
from isekai.interface.ui.app import create_app  # noqa: E402
from isekai.interface.ui.billing import Billing, read  # noqa: E402
from isekai.interface.ui.jobs import Jobs  # noqa: E402
from tests.stages import NO_GPUNIT, bare_wiring  # noqa: E402

PORT = 8767
NOW = "2026-10-21T12:00:00Z"


def _volume(records: Path, asked: list[str]) -> Volume:
    """Return a gpunit double over `records`: it records each verb, changes nothing."""

    def run(argv: Sequence[str], say: Say) -> GpunitExit:
        asked.append(" ".join(argv))
        return GpunitExit(0)

    return Volume(run=run, records=records)


def _window(records: Path, ends: str) -> None:
    """Write gpunit's window record, ending at `ends`."""
    records.mkdir(parents=True, exist_ok=True)
    body = {"id": "v1", "datacenter": "EU-RO-1", "size_gb": 50, "ends": ends}
    (records / "volume").write_text(json.dumps(body))


def _until(done: Callable[[], bool]) -> None:
    """Return once `done()` holds; raise when it does not within the deadline."""
    deadline = time.monotonic() + 20
    while not done():
        if time.monotonic() > deadline:
            raise AssertionError("the condition never held")
        threading.Event().wait(0.005)


@pytest.mark.spec("ui:billing:a-pod-record-is-an-alert")
def test_a_pod_record_with_no_session_is_an_alert_and_disables_render(
    tmp_path: Path,
) -> None:
    records = tmp_path / ".gpunit"
    records.mkdir()
    (records / "pod").write_text("{}")
    (tmp_path / "lib" / "b" / "sources").mkdir(parents=True)
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html>")
    wired = bare_wiring(
        runs_root=tmp_path / "lib" / "b" / "runs",
        session=Seams(environ={"RUNPOD_API_KEY": "k"}),
        volume=_volume(records, []),
    )
    app = create_app(
        tmp_path / "lib",
        wired,
        flows=("summon-anime-wai",),
        bundle=dist,
        wire=lambda runs: wired,
        host=HOST,
        port=PORT,
    )

    quote = TestClient(app, base_url=f"http://{HOST}:{PORT}").post(
        "/api/render/quote", json={"collections": ["b"]}
    )

    assert read(records, running=False, raised=False, now=NOW)["pod"] is True
    assert read(records, running=True, raised=False, now=NOW)["pod"] is False
    assert quote.json()["disabled"] == "A pod may still be billing."


@pytest.mark.spec("ui:billing:an-alert-clears-on-evidence")
def test_check_again_keeps_the_alert_while_gpunit_still_holds_the_pod(
    tmp_path: Path,
) -> None:
    records = tmp_path / ".gpunit"
    records.mkdir()
    (records / "pending").touch()
    asked: list[str] = []
    billing = Billing(
        _volume(records, asked),
        tmp_path / "log",
        events.Broadcast(),
        lambda: False,
        video=_volume(tmp_path / "video", []),
        filming=lambda: False,
        now=lambda: NOW,
    )
    billing.raise_volume()
    _window(records, "2026-10-21T13:00:00Z")

    still = billing.check()

    assert asked == ["status --json"]
    assert still["pod"] is True
    assert still["volume"] == {"state": "band", "ends": "2026-10-21T13:00:00Z"}
    (records / "pending").unlink()
    (records / "volume").unlink()
    assert billing.check() == {
        "pod": False,
        "volume": None,
        "video": {"pod": False, "volume": None},
    }


@pytest.mark.spec("ui:billing:a-volume-past-its-window-takes-the-band")
def test_a_volume_past_its_recorded_end_takes_the_band(tmp_path: Path) -> None:
    records = tmp_path / ".gpunit"
    _window(records, "2026-10-21T13:00:00Z")
    before = read(records, running=False, raised=False, now=NOW)
    _window(records, "2026-10-21T11:00:00Z")

    after = read(records, running=False, raised=False, now=NOW)

    assert before["volume"] == {"state": "open", "ends": "2026-10-21T13:00:00Z"}
    assert after["volume"] == {"state": "band", "ends": "2026-10-21T11:00:00Z"}
    (records / "volume").unlink()
    (records / "volume.pending").touch()
    pending = read(records, running=False, raised=False, now=NOW)
    assert pending["volume"] == {"state": "band", "ends": None}


@pytest.mark.spec("ui:billing:gpunit-is-asked-while-a-session-or-an-alert-is-open")
def test_gpunit_is_asked_on_start_and_while_a_session_runs_or_an_alert_is_open(
    tmp_path: Path,
) -> None:
    records = tmp_path / ".gpunit"
    records.mkdir()
    asked: list[str] = []
    running = {"on": False}
    consulted: list[None] = []
    video = tmp_path / "video"
    video.mkdir()
    videos: list[str] = []
    filming = {"on": False}

    def session() -> bool:
        consulted.append(None)
        return running["on"]

    broadcast = events.Broadcast()
    billing = Billing(
        _volume(records, asked),
        tmp_path / "log",
        broadcast,
        session,
        video=_volume(video, videos),
        filming=lambda: filming["on"],
        now=lambda: NOW,
    )

    def woken() -> None:
        target = len(consulted) + 6
        _until(lambda: len(consulted) >= target)

    thread = billing.watch(interval=0.01)
    try:
        _until(lambda: len(asked) == 1 and len(videos) == 1)
        woken()
        assert (len(asked), len(videos)) == (1, 1)

        before = len(asked)
        running["on"] = True
        _until(lambda: len(asked) > before)

        running["on"] = False
        woken()
        settled = len(asked)
        (records / "pod").write_text("{}")
        _until(lambda: len(asked) > settled)

        (records / "pod").unlink()
        _until(lambda: not billing.alerting())
        woken()
        settled = len(asked)
        woken()
        assert len(asked) == settled

        # Each project is asked apart: the image's asks never asked the video's.
        assert len(videos) == 1
        filming["on"] = True
        _until(lambda: len(videos) > 1)
        filming["on"] = False
        woken()
        before = len(videos)
        (video / "pod").write_text("{}")
        _until(lambda: len(videos) > before)
        assert len(asked) == settled

        # A volume that opens or closes with no session is told, and asks nothing.
        (video / "pod").unlink()
        woken()
        woken()
        quiet = (len(asked), len(videos))
        told = broadcast.subscribe()
        window = tmp_path / "window"
        window.write_text(json.dumps({"ends": "2999-01-01T00:00:00Z"}))
        window.replace(video / "volume")
        assert told.get(timeout=20)[1]["video"]["volume"]["state"] == "open"
        (video / "volume").unlink()
        assert told.get(timeout=20)[1]["video"]["volume"] is None
        assert (len(asked), len(videos)) == quiet
    finally:
        billing.close()
        thread.join(20)
    assert not thread.is_alive()


@pytest.mark.spec("ui:billing:an-ask-that-raises-does-not-stop-the-asking")
def test_an_ask_that_raises_does_not_stop_the_watch(tmp_path: Path) -> None:
    records = tmp_path / ".gpunit"
    records.mkdir()
    asked: list[str] = []
    raising = {1, 3}
    consulted: list[int] = []

    def run(argv: Sequence[str], say: Say) -> GpunitExit:
        asked.append(" ".join(argv))
        if len(asked) in raising:
            raise OSError("gpunit did not run")
        return GpunitExit(0)

    def session() -> bool:
        # The first consult is the start's publish, so the second is the loop's own
        # condition at the first interval.
        consulted.append(1)
        if len(consulted) == 2:
            raise OSError("the records could not be read")
        return True

    videos: list[str] = []
    billing = Billing(
        Volume(run=run, records=records),
        tmp_path / "log",
        events.Broadcast(),
        session,
        video=_volume(tmp_path / "video", videos),
        filming=lambda: False,
        now=lambda: NOW,
    )

    thread = billing.watch(interval=0.01)
    try:
        _until(lambda: len(asked) >= 5)
        assert thread.is_alive()
    finally:
        billing.close()
        thread.join(20)
    assert not thread.is_alive()
    # The first ask raised, and the video project was asked all the same.
    assert videos == ["status --json"]

    raising.add(len(asked) + 1)
    with pytest.raises(OSError):
        billing.check()


@pytest.mark.spec("ui:billing:gpunit-is-asked-while-a-session-or-an-alert-is-open")
def test_an_alert_is_a_pod_or_a_volume_past_its_window(tmp_path: Path) -> None:
    records = tmp_path / ".gpunit"
    billing = Billing(
        _volume(records, []),
        tmp_path / "log",
        events.Broadcast(),
        lambda: False,
        video=NO_GPUNIT,
        filming=lambda: False,
        now=lambda: NOW,
    )
    assert billing.alerting() is False

    records.mkdir()
    (records / "pod").write_text("{}")
    assert billing.alerting() is True

    (records / "pod").unlink()
    _window(records, "2026-10-21T13:00:00Z")
    assert billing.alerting() is False

    (records / "volume").unlink()
    _window(records, "2026-10-21T11:00:00Z")
    assert billing.alerting() is True


@pytest.mark.spec("ui:billing:a-video-volume-is-quiet-then-banded")
def test_a_video_volume_is_quiet_then_takes_the_band(tmp_path: Path) -> None:
    video = tmp_path / "video"
    (tmp_path / "lib").mkdir()
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html>")
    wired = bare_wiring(
        runs_root=tmp_path / "lib" / "b" / "runs",
        volume=_volume(tmp_path / ".gpunit", []),
        video_volume=_volume(video, []),
    )
    raises: dict[str, Callable[[], None]] = {}

    def make_jobs(*args: Any, **kwargs: Any) -> Jobs:  # noqa: ANN401 -- Jobs' own
        raises.update({one: kwargs[one] for one in ("raise_video_volume",)})
        return Jobs(*args, **kwargs)

    app = create_app(
        tmp_path / "lib",
        wired,
        flows=("summon-anime-wai",),
        bundle=dist,
        wire=lambda runs: wired,
        host=HOST,
        port=PORT,
        make_jobs=make_jobs,
    )
    billing: Billing = app.state.billing
    clear = {"pod": False, "volume": None}

    _window(video, "2999-10-21T13:00:00Z")
    before = billing.state()
    assert billing.alerting() is False
    _window(video, "2000-10-21T11:00:00Z")
    after = billing.state()

    open_until = {"state": "open", "ends": "2999-10-21T13:00:00Z"}
    assert before == {**clear, "video": {"pod": False, "volume": open_until}}
    past = {"state": "band", "ends": "2000-10-21T11:00:00Z"}
    assert after == {**clear, "video": {"pod": False, "volume": past}}
    assert billing.alerting() is True
    # The video job's unanswered open or close raises the video volume's band alone.
    (video / "volume").unlink()
    raises["raise_video_volume"]()
    raised = {"state": "band", "ends": None}
    assert billing.state() == {**clear, "video": {"pod": False, "volume": raised}}
    # It clears on gpunit's word.
    assert billing.check() == {**clear, "video": clear}
