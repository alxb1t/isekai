"""The video session: its spec file, its pod, the models it lands, the videos it makes.

No test reaches a pod or runs `ssh` or `ffmpeg`: the session is a context manager that
records how its block ended, `ssh_run` a fake `subprocess.run` answering from a queue,
the endpoint a fake client and the codec a fake reading and writing frames in memory.
"""

import io
import json
import os
import re
import subprocess
import tomllib
from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import gpunit
import numpy as np
import pytest
from gpunit.spec import parse_ceiling
from PIL import Image as Picture

from isekai.boundary import gpu
from isekai.boundary.comfy import ComfyTransport, TransportFailure, read_runtime
from isekai.boundary.gpu import LAND_SCRIPT, LAND_TRIES, Pod, Seams, land_models
from isekai.boundary.pod_start import POD
from isekai.foundation.artifacts import VIDEO_FILE, Runtime, VideoRecord, read
from isekai.foundation.flow import Workflow, graph_digest
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import FRAME_NAME, REPOSITORY, Run, digest_of
from isekai.foundation.video import load_recipe
from isekai.interface import video_session
from isekai.interface.progress import Steps, progress_line
from isekai.interface.render import PORT, Record, Records
from isekai.interface.video_session import (
    VIDEO,
    VIDEO_MODELS,
    VIDEO_PORT,
    make_videos,
    video_pod,
)
from isekai.pipeline.video import (
    FEWEST,
    FPS,
    Sampled,
    Video,
    finish,
    keep,
    sample,
    source_of,
    videos_of,
)
from isekai.shared.image import strip_metadata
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


# --- a video found, sampled, kept and finished ----------------------------------

FLOW = "summon-anime-wai"
# The video's size: half its source's, each side a multiple of the finish's shrink.
WIDTH, HEIGHT = 32, 48
# The still's one colour; the clip's frames are another, which the finish takes back.
STILL = (200, 120, 60)
CLIP = b"the pod's clip"
NOW = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
# The roles a request patches, by their nodes in `loop-wan`'s graph.
PATCHED = {"still", "half", "loop", "positive", "sample_high", "sample_low", "save"}


def _group(runs: Path, run_id: str = "0123_ada", flow: str = FLOW) -> Path:
    """Return a render group `001` of a run under `runs` that holds its frame."""
    run = runs / run_id
    group = run / flow / "outputs" / "001"
    group.mkdir(parents=True, exist_ok=True)
    (run / FRAME_NAME).write_text("{}")
    return group


def _video(group: Path, seed: int = 42, k: int = 1, prompt: str = "she turns") -> Video:
    """Queue video `k` of `seed` in `group`, made from a still of one colour."""
    source = group / f"{seed}.png"
    if not source.is_file():
        Picture.new("RGB", (2 * WIDTH, 2 * HEIGHT), STILL).save(source)
    recipe = load_recipe("loop-wan")
    body: VideoRecord = {
        "schema": VIDEO_FILE.schema,
        "recipe": recipe.id,
        "recipe_digest": recipe.digest,
        "source": source.name,
        "source_sha256": digest_of(source.read_bytes()),
        "size": [WIDTH, HEIGHT],
        "prompt": prompt,
        "motion": None,
        "edited": False,
        "seed": 5,
        "outcome": "queued",
        "at": "2026-12-16T09:12:00Z",
    }
    (group / f"{seed}.video-{k}.json").write_text(json.dumps(body))
    run = group.parent.parent.parent
    return Video(Run(run.name, run), group.parent.parent.name, group, seed, k)


def _names(group: Path) -> list[str]:
    return sorted(path.name for path in group.iterdir())


@pytest.mark.spec_exempt("structural: the listing a session finds its videos in")
def test_found_every_video_by_run_flow_group_seed_and_number(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    first = _group(runs)
    later = first.parent / "002"
    later.mkdir()
    other = _group(runs, "0456_bea", "conjure-anime-wai")
    held = ["42.video-2.json", "42.video-2.mp4", "7.video-1.raw.mp4", "42.png"]
    held += ["42.edit-1.json", "42.video-0.json", "x.video-1.json", "42.video-1"]
    for name in held:
        (first / name).write_bytes(b"x")
    (later / "9.video-3.mp4").write_bytes(b"x")
    (other / "5.video-1.json").write_bytes(b"x")
    frameless = runs / "0789_cid" / FLOW / "outputs" / "001"
    frameless.mkdir(parents=True)
    (frameless / "1.video-1.json").write_bytes(b"x")

    found = videos_of(runs)

    assert [
        (one.run.id, one.flow, one.group.name, one.seed, one.k) for one in found
    ] == [
        ("0123_ada", FLOW, "001", 7, 1),
        ("0123_ada", FLOW, "001", 42, 2),
        ("0123_ada", FLOW, "002", 9, 3),
        ("0456_bea", "conjure-anime-wai", "001", 5, 1),
    ]
    assert found[0].run == Run("0123_ada", runs / "0123_ada")
    files = (found[1].clip, found[1].raw, found[1].record)
    assert [path.name for path in files] == [
        "42.video-2.mp4",
        "42.video-2.raw.mp4",
        "42.video-2.json",
    ]
    assert videos_of(tmp_path / "absent") == []


@pytest.mark.spec("video:session:a-stale-record-refuses")
@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        ("gone", r"its source 42\.png is gone"),
        ("changed", r"its source 42\.png has changed"),
        ("outside", "not one plain filename"),
    ],
)
def test_found_a_source_gone_changed_or_outside_its_group_is_refused(
    change: str, refusal: str, tmp_path: Path
) -> None:
    video = _video(_group(tmp_path / "runs"))
    body = video.read()
    source = video.group / "42.png"
    if change == "gone":
        source.unlink()
    elif change == "changed":
        Picture.new("RGB", (2 * WIDTH, 2 * HEIGHT), (0, 0, 0)).save(source)
    else:
        # The same bytes beside the group, so the name alone can refuse.
        (video.group.parent / "42.png").write_bytes(source.read_bytes())
        body["source"] = "../42.png"

    with pytest.raises(Refusal, match=refusal) as refused:
        source_of(video, body)

    assert f"discard {video.clip.absolute()}" in str(refused.value)


@pytest.mark.spec_exempt(
    "structural: twin of "
    "test_found_a_source_gone_changed_or_outside_its_group_is_refused"
)
def test_found_a_source_on_disk_and_unchanged_is_returned(tmp_path: Path) -> None:
    video = _video(_group(tmp_path / "runs"))

    assert source_of(video, video.read()) == video.group / "42.png"


class Endpoint(FakeComfyClient):
    """A fake endpoint giving `CLIP`, refusing graphs and falling silent on cue.

    It refuses the first `refused` graphs, and answers `answers` reports before it
    falls silent, or every one when None.
    """

    def __init__(self, *, refused: int = 0, answers: int | None = None) -> None:
        super().__init__(view_bytes=CLIP)
        self.refused = refused
        self.answers = answers
        self.uploads: list[tuple[str, bytes]] = []

    def upload_image(self, name: str, data: bytes) -> str:
        self.uploads.append((name, data))
        return f"stored-{name}"

    def submit(self, workflow: Workflow) -> str:
        if self.refused:
            self.refused -= 1
            raise TransportFailure(
                "permanent", "the endpoint refused the graph: no FrameInterpolate"
            )
        return super().submit(workflow)

    def system_stats(self) -> dict[str, Any]:
        if self.answers is not None:
            if not self.answers:
                raise TransportFailure("transient", "the tunnel is closed")
            self.answers -= 1
        return super().system_stats()


@pytest.mark.spec("video:making:the-raw-clip-is-written-first")
def test_raw_clip_is_on_disk_before_its_record_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = _video(_group(tmp_path / "runs"))
    body = video.read()
    client = Endpoint()
    ticks = iter([100.0, 331.4])

    sampled = sample(client, video, body, poll=0, clock=lambda: next(ticks))

    assert _names(video.group) == ["42.png", "42.video-1.json"]
    assert (sampled.clip, sampled.duration) == (CLIP, 231.4)
    assert client.uploads == [
        ("42.video-1.png", strip_metadata(video.group / "42.png"))
    ]
    graph = client.submitted_workflow
    assert graph is not None
    assert sampled.graph_sha256 == graph_digest(graph)
    committed = load_recipe("loop-wan").graph()
    assert {node for node in graph if graph[node] != committed[node]} == PATCHED
    assert graph["still"]["inputs"]["image"] == "stored-42.video-1.png"
    for node in ("half", "loop"):
        sides = graph[node]["inputs"]["width"], graph[node]["inputs"]["height"]
        assert sides == (WIDTH, HEIGHT)
    assert graph["positive"]["inputs"]["text"] == "she turns"
    assert graph["sample_high"]["inputs"]["noise_seed"] == 5
    assert graph["sample_low"]["inputs"]["noise_seed"] == 5
    assert graph["save"]["inputs"]["filename_prefix"] == "42.video-1"

    moved: list[str] = []
    move = os.replace

    def watched(source: str, destination: Path) -> None:
        moved.append(Path(destination).name)
        move(source, destination)

    monkeypatch.setattr(os, "replace", watched)
    runtime = read_runtime(client)

    kept = keep(video, body, sampled, runtime)

    assert moved == ["42.video-1.raw.mp4", "42.video-1.json"]
    assert video.raw.read_bytes() == CLIP
    assert read(video.record, VIDEO_FILE) == kept
    assert kept == {
        **body,
        "graph_sha256": sampled.graph_sha256,
        "runtime": runtime,
        "duration": 231.4,
    }


@pytest.mark.spec("video:making:the-raw-clip-is-written-first")
def test_raw_clip_is_written_whole_or_not_at_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = _video(_group(tmp_path / "runs"))
    body = video.read()

    def full(source: str, destination: str) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(os, "replace", full)

    with pytest.raises(OSError, match="No space left"):
        keep(video, body, Sampled(CLIP, "c" * 64, 231.4), read_runtime(Endpoint()))

    assert _names(video.group) == ["42.png", "42.video-1.json"]
    assert video.read() == body


@dataclass
class FakeCodec:
    """A `Codec` in memory, reading frames of one colour and keeping what it writes.

    Any clip reads as `frames` frames; a write of a clip `fails` names is refused.
    """

    frames: int = 16
    fails: Mapping[str, Exception] = field(default_factory=dict)
    reads: list[tuple[str, bytes]] = field(default_factory=list)
    writes: list[tuple[Path, bytes, int, int, int]] = field(default_factory=list)

    def check(self) -> None:
        pass

    def read(self, clip: Path, width: int, height: int) -> bytes:
        self.reads.append((clip.name, clip.read_bytes()))
        return np.full((self.frames, height, width, 3), 100, np.uint8).tobytes()

    def write(
        self, path: Path, frames: bytes, width: int, height: int, fps: int
    ) -> None:
        if path.name in self.fails:
            raise self.fails[path.name]
        self.writes.append((path, frames, width, height, fps))
        path.write_bytes(b"the finished video")


def _kept(video: Video) -> tuple[VideoRecord, Runtime]:
    """Sample `video` on a fake endpoint, keep its clip; return the record, runtime."""
    client = Endpoint()
    body = video.read()
    runtime = read_runtime(client)
    return keep(video, body, sample(client, video, body, poll=0), runtime), runtime


@pytest.mark.spec("video:making:a-video-is-made")
def test_a_video_is_made(tmp_path: Path) -> None:
    video = _video(_group(tmp_path / "runs"))
    kept, runtime = _kept(video)
    codec = FakeCodec()

    assert finish(video, kept, codec, now=NOW) == video.clip

    assert codec.reads == [("42.video-1.raw.mp4", CLIP)]
    ((path, frames, width, height, fps),) = codec.writes
    assert (path, width, height, fps) == (video.clip, WIDTH, HEIGHT, 32)
    assert FPS == 32
    written = np.frombuffer(frames, np.uint8).reshape(-1, HEIGHT, WIDTH, 3)
    assert len(written) == codec.frames
    assert np.abs(written.mean((0, 1, 2)) - STILL).max() < 2
    record = read(video.record, VIDEO_FILE)
    assert record == {**kept, "outcome": "made", "at": "2026-12-17T09:30:00Z"}
    assert record["runtime"] == runtime
    assert {"graph_sha256", "duration"} <= record.keys()
    assert _names(video.group) == ["42.png", "42.video-1.json", "42.video-1.mp4"]


@pytest.mark.spec("video:making:a-fault-on-the-mac-keeps-the-clip")
def test_few_frames_are_refused(tmp_path: Path) -> None:
    video = _video(_group(tmp_path / "runs"))
    kept, _ = _kept(video)

    with pytest.raises(Refusal, match=f"holds {FEWEST - 1} frames.*at least 13"):
        finish(video, kept, FakeCodec(frames=FEWEST - 1), now=NOW)

    assert _names(video.group) == ["42.png", "42.video-1.json", "42.video-1.raw.mp4"]
    assert video.read() == kept
    assert video.raw.read_bytes() == CLIP

    # The twin: one frame more is finished.
    finish(video, kept, FakeCodec(frames=FEWEST), now=NOW)

    assert video.read()["outcome"] == "made"


@dataclass
class Making:
    """A video session under `runs` making its videos on the fakes."""

    runs: Path
    client: Endpoint
    codec: FakeCodec = field(default_factory=FakeCodec)
    opener: FakeOpen = field(default_factory=FakeOpen)
    out: io.StringIO = field(default_factory=io.StringIO)
    err: io.StringIO = field(default_factory=io.StringIO)

    def run(self, videos: list[Video]) -> int:
        folder = self.runs.parent / "video-sessions"
        records = Records({self.runs: Record(folder, None, 900, {})})
        steps = Steps(self.out, True)
        steps.record = records
        wired = bare_wiring(err=self.err)
        seams = Seams(
            open_session=self.opener,
            environ={},
            connect=lambda server: self.client,
            ssh_run=Ssh((0, b"")),
            retry_s=0,
        )
        body = make_videos(
            videos,
            total=len(videos),
            retry=RETRY,
            codec=self.codec,
            steps=steps,
            wired=wired,
            now=lambda: NOW,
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

    def record(self) -> dict[str, Any]:
        (path,) = (self.runs.parent / "video-sessions").glob("*.json")
        return json.loads(path.read_text())

    def images(self) -> list[dict[str, Any]]:
        lines = [progress_line(line) for line in self.out.getvalue().splitlines()]
        return [line for line in lines if line and line.get("step") == "image"]


def _two(tmp_path: Path) -> tuple[Path, Video, Video]:
    """Return a runs root holding two queued videos of one render."""
    runs = tmp_path / "b" / "runs"
    group = _group(runs)
    return runs, _video(group, k=1), _video(group, k=2, prompt="she looks away")


def _made_line(video: Video, n: int) -> dict[str, Any]:
    return {
        "step": "image",
        "n": n,
        "of": 2,
        "run": video.run.id,
        "digest": video.run.digest,
        "flow": FLOW,
        "version": 1,
        "seed": "42",
        "state": "done",
    }


@pytest.mark.spec("video:making:a-fault-on-the-mac-keeps-the-clip")
@pytest.mark.parametrize(
    "fault",
    [
        Refusal("ffmpeg could not write 42.video-1.mp4: Conversion failed!"),
        OSError(28, "No space left on device"),
    ],
    ids=["refusal", "oserror"],
)
def test_a_fault_on_the_mac_keeps_the_clip_and_goes_on(
    fault: Exception, tmp_path: Path
) -> None:
    runs, first, second = _two(tmp_path)
    session = Making(runs, Endpoint(), FakeCodec(fails={first.clip.name: fault}))

    assert session.run([first, second]) == 1

    assert first.raw.read_bytes() == CLIP
    assert not first.clip.exists()
    kept = first.read()
    assert kept["outcome"] == "queued"
    assert {"graph_sha256", "runtime", "duration"} <= kept.keys()
    assert second.read()["outcome"] == "made"
    assert not second.raw.exists()
    assert f"kept as {first.raw.name}" in session.err.getvalue()
    assert session.images() == [_made_line(second, 1)]
    record = session.record()
    assert record["outcome"] == "failed"
    assert record["images"] == [
        {"digest": second.run.digest, "flow": FLOW, "version": 1, "seed": "42"}
    ]


@pytest.mark.spec("video:failing:a-failed-video-records-why")
def test_a_failed_video_records_why_and_the_next_is_made(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    client = Endpoint(refused=1)
    session = Making(runs, client)

    assert session.run([first, second]) == 1

    failed = first.read()
    assert failed["outcome"] == "failed"
    assert "refused the graph: no FrameInterpolate" in failed["reason"]
    assert failed["at"] == "2026-12-17T09:30:00Z"
    assert _names(first.group) == [
        "42.png",
        "42.video-1.json",
        "42.video-2.json",
        "42.video-2.mp4",
    ]
    assert second.read()["outcome"] == "made"
    # Asked as the endpoint came up, before the first video, and after its failure.
    assert client.stats_calls == 3
    assert session.images() == [_made_line(second, 1)]
    assert session.record()["outcome"] == "failed"


@pytest.mark.spec("video:failing:a-silent-endpoint-ends-the-session")
def test_a_failed_video_before_a_silent_endpoint_ends_the_session(
    tmp_path: Path,
) -> None:
    runs, first, second = _two(tmp_path)
    queued = second.read()
    session = Making(runs, Endpoint(refused=1, answers=2))

    with pytest.raises(Refusal, match=f"no longer answers.*stays queued.*`{RETRY}`"):
        session.run([first, second])

    assert first.read()["outcome"] == "failed"
    assert second.read() == queued
    assert _names(first.group) == ["42.png", "42.video-1.json", "42.video-2.json"]
    assert session.opener.closed == 1
    assert session.images() == []
    record = session.record()
    assert record["outcome"] == "failed"
    assert record["steps"] == {"pod": "ready", "teardown": "done"}
