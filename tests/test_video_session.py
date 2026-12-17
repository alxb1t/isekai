"""The video session: its spec file, its pod, and the models it lands over SSH.

No test reaches a pod or runs `ssh`: the session is a context manager that records
how its block ended, and `ssh_run` a fake `subprocess.run` answering from a queue.
"""

import io
import json
import re
import subprocess
import tomllib
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import gpunit
import pytest
from gpunit.spec import parse_ceiling

from isekai.boundary import gpu
from isekai.boundary.comfy import ComfyTransport
from isekai.boundary.gpu import LAND_SCRIPT, LAND_TRIES, Pod, Seams, land_models
from isekai.boundary.pod_start import POD
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import REPOSITORY
from isekai.interface import video_session
from isekai.interface.progress import Steps
from isekai.interface.render import PORT, Record, Records
from isekai.interface.video_session import VIDEO, VIDEO_MODELS, VIDEO_PORT, video_pod
from tests.fakes import SESSION_IMAGE, FakeComfyClient
from tests.stages import bare_wiring

SPEC = VIDEO / "gpunit.toml"
SSH = ("ssh", "-F", "none", "root@203.0.113.7", "-p", "22022")
RETRY = "uv run python -m isekai render --videos b/runs"


def _spec() -> dict[str, Any]:
    return tomllib.loads(SPEC.read_text())


def pod_faults(spec: Mapping[str, Any]) -> list[str]:
    """Return each way `spec` departs from the video's pod.

    e.g. a spec with `vram_gb = 24` -> ["vram_gb"]
    """
    wanted = {
        "project": "isekai-video",
        "vram_gb": 32,
        "ram_gb": 48,
        "cuda": "12.8",
        "max_hourly": 1.10,
        "ceiling": "2h",
        "volume_gb": 70,
        "volume_ceiling": "4h",
        "ports": [{"remote": PORT, "local": VIDEO_PORT}],
    }
    faults = [key for key, value in wanted.items() if spec.get(key) != value]
    if not spec.get("gpus"):
        faults.append("gpus")
    if "env" in spec:
        faults.append("env")
    return faults


@pytest.mark.spec("video:pod:the-spec-states-the-pod")
def test_spec_states_the_video_pod() -> None:
    spec = _spec()

    assert pod_faults(spec) == []
    image = tomllib.loads((REPOSITORY / "gpunit.toml").read_text())["image"]
    assert spec["image"] == image
    loaded = gpunit.load_spec(SPEC)
    assert [(port.remote, port.local) for port in loaded.ports] == [(PORT, VIDEO_PORT)]


@pytest.mark.spec_exempt("structural: twin of test_spec_states_the_video_pod")
def test_spec_check_catches_a_floor_a_port_and_a_switch() -> None:
    spec = _spec() | {"vram_gb": 24, "ports": [PORT], "env": {"DO_NOT_TRACK": "1"}}

    assert pod_faults(spec) == ["vram_gb", "ports", "env"]


def window_faults(spec: Mapping[str, Any]) -> list[str]:
    """Return each way `spec`'s ceiling fails to end inside its volume's window.

    e.g. `ceiling = "4h"` with `volume_ceiling = "4h"` -> ["past three hours", ...]
    """
    ceiling = parse_ceiling(spec["ceiling"])
    window = parse_ceiling(spec["volume_ceiling"])
    faults = []
    if ceiling > 3 * 3600:
        faults.append("past three hours")
    if ceiling + spec["timeout"] >= window:
        faults.append("past the window")
    return faults


@pytest.mark.spec("video:pod:the-ceiling-ends-inside-the-window")
def test_spec_ceiling_ends_inside_the_window() -> None:
    assert window_faults(_spec()) == []


@pytest.mark.spec_exempt("structural: twin of test_spec_ceiling_ends_inside_the_window")
def test_spec_window_check_catches_a_long_ceiling() -> None:
    spec = _spec() | {"ceiling": "4h"}

    assert window_faults(spec) == ["past three hours", "past the window"]
    assert window_faults(_spec() | {"ceiling": "3h", "timeout": 3600}) == [
        "past the window"
    ]


@pytest.mark.spec("pod-image:boot:the-pinned-digest-is-booted")
def test_spec_boots_the_digest_the_image_config_pins() -> None:
    config = json.loads((REPOSITORY / "config" / "image.json").read_text())

    assert _spec()["image"] == f"{config['image']}@{config['digest']}"
    assert gpunit.load_spec(SPEC).image == f"{config['image']}@{config['digest']}"


@pytest.mark.spec_exempt(
    "structural: one video port, declared in video/gpunit.toml and here"
)
def test_spec_names_the_video_port_the_session_holds() -> None:
    assert _spec()["ports"] == [{"remote": PORT, "local": VIDEO_PORT}]
    assert VIDEO_PORT != PORT


class Ssh:
    """A fake `subprocess.run` for `ssh`: records each call, answers from a queue."""

    def __init__(
        self, *answers: tuple[int, bytes], seen: Callable[[], object] | None = None
    ) -> None:
        """Answer each call with the next `(exit, output)`; `seen` is asked at each."""
        self.answers = list(answers)
        self.calls: list[tuple[list[str], dict[str, object]]] = []
        self.seen = seen
        self.saw: list[object] = []

    def __call__(
        self, argv: list[str], **options: object
    ) -> subprocess.CompletedProcess[bytes]:
        """Record the call and return the next answer."""
        self.calls.append((argv, options))
        if self.seen is not None:
            self.saw.append(self.seen())
        code, out = self.answers.pop(0)
        return subprocess.CompletedProcess(argv, code, out)


@pytest.mark.spec("video:landing:a-failed-try-is-tried-again")
def test_models_a_failed_try_is_tried_again() -> None:
    said: list[str] = []
    ssh = Ssh((255, b"Connection reset\r\n"), (0, b"fetched \x1b[32mvae\x1b[0m\x07\n"))

    land_models(SSH, b"{}", said.append, run=ssh, pause_s=0)

    assert len(ssh.calls) == 2
    argv, options = ssh.calls[0]
    assert argv == [
        "ssh",
        *"-o BatchMode=yes -o ConnectTimeout=10".split(),
        *SSH[1:],
        LAND_SCRIPT,
    ]
    assert options["input"] == b"{}"
    assert options["stderr"] == subprocess.STDOUT
    assert said[0] == "Connection reset"
    assert said[-1] == "fetched [32mvae[0m"
    assert gpu.Seams().retry_s == 15


def unbuilt(script: str, dockerfile: str) -> list[str]:
    """Return what `script` runs that the image does not hold where it says.

    e.g. a Dockerfile with `ENV VIRTUAL_ENV=/opt/venv` -> ["the image's Python"]
    """
    venv = re.search(r"^ENV VIRTUAL_ENV=(\S+)$", dockerfile, re.MULTILINE)
    fetcher = re.search(
        r"^COPY isekai/boundary/provision\.py (\S+)$", dockerfile, re.MULTILINE
    )
    held = {
        "the image's Python": f"{venv[1]}/bin/python " if venv else None,
        "the image's fetcher": f" {fetcher[1]} " if fetcher else None,
        "the models root": f"--models-dir {POD.models_root} ",
    }
    return [name for name, text in held.items() if text is None or text not in script]


@pytest.mark.spec_exempt("structural: the landing runs what the image holds")
def test_models_are_landed_by_what_the_image_holds() -> None:
    dockerfile = (REPOSITORY / "Dockerfile").read_text()

    assert unbuilt(LAND_SCRIPT, dockerfile) == []
    assert LAND_SCRIPT.startswith("set -e\n")


@pytest.mark.spec_exempt(
    "structural: twin of test_models_are_landed_by_what_the_image_holds"
)
def test_models_check_catches_another_python_and_fetcher() -> None:
    dockerfile = (REPOSITORY / "Dockerfile").read_text()
    moved = dockerfile.replace("/opt/ComfyUI/.venv", "/opt/venv").replace(
        "/opt/isekai/isekai/boundary/provision.py", "/opt/provision.py"
    )

    assert unbuilt(LAND_SCRIPT, moved) == ["the image's Python", "the image's fetcher"]


@dataclass
class FakeSession:
    """What gpunit yields: the booted image, the SSH argv, the forwarded port."""

    image: str = SESSION_IMAGE
    ssh: tuple[str, ...] = SSH

    def port(self, remote: int) -> int:
        assert remote == PORT
        return VIDEO_PORT


@dataclass
class FakeOpen:
    """An `open_session` recording the folder of each session and how it closed."""

    folders: list[Path] = field(default_factory=list)
    closed: int = 0
    ended: BaseException | None = None

    def __call__(
        self,
        cwd: Path,
        environ: Mapping[str, str],
        say: Callable[[str], None],
        limit_s: int,
    ) -> AbstractContextManager[FakeSession]:
        self.folders.append(cwd)
        return self._block()

    @contextmanager
    def _block(self) -> Iterator[FakeSession]:
        try:
            yield FakeSession()
        except BaseException as fault:
            self.ended = fault
            raise
        finally:
            self.closed += 1


@dataclass
class VideoPod:
    """A video session on the fakes, and what its body saw."""

    folder: Path
    ssh: Ssh
    opener: FakeOpen = field(default_factory=FakeOpen)
    bodies: list[tuple[str, str]] = field(default_factory=list)
    out: io.StringIO = field(default_factory=io.StringIO)

    def record(self) -> dict[str, Any]:
        (path,) = self.folder.glob("*.json")
        return json.loads(path.read_text())

    def run(self) -> int:
        def body(session: Pod, client: ComfyTransport, server: str) -> bool:
            self.bodies.append((server, json.dumps(self.record()["steps"])))
            return False

        records = Records({self.folder.parent: Record(self.folder, None, 900, {})})
        steps = Steps(self.out, True)
        steps.record = records
        wired = bare_wiring()
        seams = Seams(
            open_session=self.opener,
            environ={},
            connect=lambda server: FakeComfyClient(),
            ssh_run=self.ssh,
            retry_s=0,
        )
        try:
            return video_pod(
                limit=900,
                retry=RETRY,
                body=body,
                wired=wired,
                seams=seams,
                steps=steps,
                record=records,
            )
        finally:
            records.close()


@pytest.mark.spec("video:landing:the-manifest-is-landed-first")
def test_the_manifest_is_landed_first(tmp_path: Path) -> None:
    folder = tmp_path / "b" / "video-sessions"
    pod = VideoPod(folder, Ssh((0, b"")))
    pod.ssh.seen = lambda: pod.record()["steps"]

    assert pod.run() == 0

    assert pod.opener.folders == [video_session.VIDEO]
    ((argv, options),) = pod.ssh.calls
    assert argv[-1] == LAND_SCRIPT
    assert options["input"] == VIDEO_MODELS.read_bytes()
    assert pod.ssh.saw == [{"pod": "starting"}]
    assert pod.bodies == [
        (f"http://127.0.0.1:{VIDEO_PORT}", json.dumps({"pod": "ready"}))
    ]
    record = pod.record()
    assert record["outcome"] == "done"
    assert record["steps"] == {"pod": "ready", "teardown": "done"}


@pytest.mark.spec("video:landing:three-failures-end-the-session")
def test_three_failed_landings(tmp_path: Path) -> None:
    folder = tmp_path / "b" / "video-sessions"
    pod = VideoPod(folder, Ssh(*[(255, b"")] * LAND_TRIES))

    with pytest.raises(Refusal, match=f"in {LAND_TRIES} tries.*`{RETRY}`"):
        pod.run()

    assert len(pod.ssh.calls) == LAND_TRIES
    assert pod.bodies == []
    assert pod.opener.closed == 1
    assert isinstance(pod.opener.ended, Refusal)
    record = pod.record()
    assert record["outcome"] == "failed"
    assert "every video stays queued" in record["message"]
    assert record["steps"] == {"pod": "starting", "teardown": "done"}
