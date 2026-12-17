"""What may be billing, read from each project's gpunit records.

The image project keeps its records under `.gpunit/`, the video project under
`video/.gpunit/`; each has a pod and a volume of its own, and is judged apart.
gpunit records each pod and window volume it creates; reading those records adds
no state to disagree with them. gpunit is asked for a project's status only at
start, every half minute while its session runs or its alert is open, and on
Check again.

```
pod or pending, no session of its own   ─▶ the pod alert; its button disabled
volume, its end in the future           ─▶ the quiet item, until `ends`
volume past its end · volume.pending    ─▶ the band
the job's open or close went unanswered ─▶ the band, until gpunit holds no volume
```
"""

import contextlib
import json
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from isekai.boundary.gpu import Volume
from isekai.interface.ui.events import Broadcast

# How often gpunit is asked while a session runs or an alert is open, in seconds.
INTERVAL_S = 30.0


def utc_now() -> str:
    """Return now in gpunit's form, which orders as its strings do."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def read(records: Path, *, running: bool, raised: bool, now: str) -> dict[str, Any]:
    """Return what gpunit's records under `records` say may be billing.

    `running` is whether a session runs, whose own pod is not an alert; `raised`
    is a volume alert the job raised.
    e.g. a `pod` record and no session -> {"pod": True, "volume": None}
    """
    pod = (records / "pod").exists() or (records / "pending").exists()
    volume: dict[str, Any] | None = None
    held = records / "volume"
    if held.exists():
        ends = _ends(held)
        past = ends is None or ends <= now
        volume = {"state": "band" if past or raised else "open", "ends": ends}
    elif (records / "volume.pending").exists() or raised:
        volume = {"state": "band", "ends": None}
    return {"pod": pod and not running, "volume": volume}


def _ends(path: Path) -> str | None:
    """Return the window's recorded end, or None for a record that does not say."""
    try:
        ends = json.loads(path.read_text(encoding="utf-8")).get("ends")
    except (OSError, ValueError, AttributeError):
        return None
    return ends if isinstance(ends, str) else None


def _alerts(found: dict[str, Any]) -> bool:
    """Return whether one project's state holds an alert: a pod, or a volume band."""
    return found["pod"] or (found["volume"] or {}).get("state") == "band"


@dataclass
class _Project:
    """One gpunit project: its volume, whether its session runs, its raised alert."""

    volume: Volume
    running: Callable[[], bool]
    raised: bool = False


class Billing:
    """The billing state the page shows, and when gpunit is asked again."""

    def __init__(
        self,
        volume: Volume,
        log: Path,
        broadcast: Broadcast,
        running: Callable[[], bool],
        *,
        video: Volume,
        filming: Callable[[], bool],
        now: Callable[[], str] = utc_now,
    ) -> None:
        """Read each project's records, asking gpunit through its volume.

        `volume` and `running` are the image project's, `video` and `filming` the
        video project's; what gpunit prints is appended to `log`.
        """
        self._image = _Project(volume, running)
        self._video = _Project(video, filming)
        self._log = log
        self._broadcast = broadcast
        self._now = now
        self._told: dict[str, Any] | None = None
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def state(self) -> dict[str, Any]:
        """Return each project's billing state from the records as they are now.

        The image project's stands at the top, the video project's under `video`.
        """
        return {**self._read(self._image), "video": self._read(self._video)}

    def _read(self, project: _Project) -> dict[str, Any]:
        """Return one project's billing state."""
        with self._lock:
            raised = project.raised
        return read(
            project.volume.records,
            running=project.running(),
            raised=raised,
            now=self._now(),
        )

    def alerting(self) -> bool:
        """Return whether a pod may be billing or a volume is past its window."""
        found = self.state()
        return _alerts(found) or _alerts(found["video"])

    def raise_volume(self) -> None:
        """Raise the volume alert: the render job's open or close went unanswered."""
        self._raise(self._image)

    def raise_video_volume(self) -> None:
        """Raise the video volume's alert: the video job's went unanswered."""
        self._raise(self._video)

    def _raise(self, project: _Project) -> None:
        """Raise one project's volume alert, and tell every page."""
        with self._lock:
            project.raised = True
        self.publish()

    def check(self) -> dict[str, Any]:
        """Ask gpunit of each project; an alert clears only on its records' word."""
        for project in (self._image, self._video):
            self._sweep(project)
        return self.publish()

    def _sweep(self, project: _Project) -> None:
        """Ask gpunit what one project holds, then clear a raise it denies."""
        with self._log.open("a", encoding="utf-8") as log:
            project.volume.status(lambda line: print(line, file=log))
        records = project.volume.records
        with self._lock:
            if project.raised and not any(
                (records / name).exists() for name in ("volume", "volume.pending")
            ):
                project.raised = False

    def _ask(self, *, due: bool = False) -> None:
        """Ask of each project apart; a raise costs that project's ask alone.

        `due` asks of a project only while its session runs or its alert is open,
        the test inside the guard, so a raise in reading its records costs this
        interval alone. Records that changed since the pages were last told, as a
        job closing its volume leaves them, are published with no ask.
        """
        asked = False
        for project in (self._image, self._video):
            with contextlib.suppress(Exception):
                if not due or project.running() or _alerts(self._read(project)):
                    self._sweep(project)
                    asked = True
        with contextlib.suppress(Exception):
            if asked or self.state() != self._told:
                self.publish()

    def publish(self) -> dict[str, Any]:
        """Tell every page the billing state, and return it."""
        found = self.state()
        self._told = found
        self._broadcast.publish("billing", found)
        return found

    def watch(self, interval: float = INTERVAL_S) -> threading.Thread:
        """Ask gpunit once now, then every `interval` while a session or alert is."""

        def loop() -> None:
            self._ask()
            while not self._stop.wait(interval):
                self._ask(due=True)

        thread = threading.Thread(target=loop, daemon=True)
        thread.start()
        return thread

    def close(self) -> None:
        """Stop asking."""
        self._stop.set()
