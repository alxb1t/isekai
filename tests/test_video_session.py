"""The video session: its spec file, its pod, the models it lands, the videos it makes.

No test reaches a pod or runs `ssh` or `ffmpeg`: the session is a context manager that
records how its block ended, `ssh_run` a fake `subprocess.run` answering from a queue,
the endpoint a fake client and the codec a fake reading and writing frames in memory.
"""

import argparse
import dataclasses
import io
import json
import os
import re
import subprocess
import threading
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
from isekai.boundary.ffmpeg import UnfinishableClip
from isekai.boundary.gpu import LAND_SCRIPT, LAND_TRIES, Pod, Seams, land_models
from isekai.boundary.pod_start import POD
from isekai.foundation.artifacts import (
    EDIT_FILE,
    SESSIONS,
    VIDEO_FILE,
    VIDEO_SESSIONS,
    Runtime,
    VideoRecord,
    read,
)
from isekai.foundation.discard import takes_videos
from isekai.foundation.flow import Schema, Workflow, graph_digest
from isekai.foundation.library import video_hold
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import FRAME_NAME, REPOSITORY, Run, digest_of
from isekai.foundation.video import load_recipe
from isekai.interface import video_session
from isekai.interface.cli import build_parser, dispatch
from isekai.interface.plan import (
    FLOOR_S,
    RECENT,
    Estimate,
    estimate_videos,
    load_timing,
    recent_videos,
    weight_of,
)
from isekai.interface.progress import Steps, progress_line
from isekai.interface.render import PORT, Record, Records
from isekai.interface.requests import again
from isekai.interface.verbs.drafts import run_discard
from isekai.interface.video_session import (
    VIDEO,
    VIDEO_MODELS,
    VIDEO_PORT,
    found_videos,
    make_videos,
    priced,
    run_video_session,
    video_pod,
)
from isekai.interface.wiring import wiring_from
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
from isekai.shared.vocabulary import Vocabulary
from tests.fakes import SESSION_IMAGE, FakeComfyClient
from tests.stages import bare_wiring
from tests.test_render import approved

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
    folder = tmp_path / "b" / VIDEO_SESSIONS
    pod = VideoPod(folder, Ssh((0, b"")))
    pod.ssh.seen = lambda: pod.record()["steps"]

    assert pod.run() == 0

    assert pod.opener.folders == [video_session.VIDEO]
    ((argv, options),) = pod.ssh.calls
    assert argv[-1] == LAND_SCRIPT
    assert options["input"] == VIDEO_MODELS.read_bytes()
    assert pod.ssh.saw == [{"pod": "ready", "models": "starting"}]
    assert pod.bodies == [
        (
            f"http://127.0.0.1:{VIDEO_PORT}",
            json.dumps({"pod": "ready", "models": "done"}),
        )
    ]
    record = pod.record()
    assert record["outcome"] == "done"
    assert record["steps"] == {"pod": "ready", "models": "done", "teardown": "done"}


@pytest.mark.spec("video:landing:three-failures-end-the-session")
def test_three_failed_landings(tmp_path: Path) -> None:
    folder = tmp_path / "b" / VIDEO_SESSIONS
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
    assert record["steps"] == {"pod": "ready", "models": "failed", "teardown": "done"}


# --- a video found, sampled, kept and finished ----------------------------------

FLOW = "summon-anime-wai"
# The video's size: half its source's, each side a multiple of the finish's shrink.
WIDTH, HEIGHT = 32, 48
# The still's one colour; the clip's frames are another, which the finish takes back.
STILL = (200, 120, 60)
CLIP = b"the pod's clip"
NOW = datetime(2026, 12, 17, 9, 30, tzinfo=UTC)
# The roles a request patches.
PATCHED = {"still", "half", "loop", "positive", "sample_high", "sample_low", "save"}


def _group(runs: Path, run_id: str = "0123_ada", flow: str = FLOW) -> Path:
    """Return a render group `001` of a run under `runs` that holds its frame."""
    run = runs / run_id
    group = run / flow / "outputs" / "001"
    group.mkdir(parents=True, exist_ok=True)
    (run / FRAME_NAME).write_text("{}")
    return group


def _video(
    group: Path,
    seed: int = 42,
    k: int = 1,
    prompt: str = "she turns",
    recipe: str = "loop-wan",
    seconds: int | None = None,
) -> Video:
    """Queue video `k` of `seed` in `group`, made from a still of one colour.

    The record holds `seconds` when given, and else none, as an older record does.
    """
    source = group / f"{seed}.png"
    if not source.is_file():
        Picture.new("RGB", (2 * WIDTH, 2 * HEIGHT), STILL).save(source)
    taken = load_recipe(recipe)
    body: VideoRecord = {
        "schema": VIDEO_FILE.schema,
        "recipe": taken.id,
        "recipe_digest": taken.digest,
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
    if seconds is not None:
        body["seconds"] = seconds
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

    It drops the tunnel under the first `dropped` graphs, refuses the next `refused`,
    and answers `answers` reports before it falls silent, or every one when None.
    """

    def __init__(
        self, *, refused: int = 0, answers: int | None = None, dropped: int = 0
    ) -> None:
        super().__init__(view_bytes=CLIP)
        self.dropped = dropped
        self.refused = refused
        self.answers = answers
        self.uploads: list[tuple[str, bytes]] = []

    def upload_image(self, name: str, data: bytes) -> str:
        self.uploads.append((name, data))
        return f"stored-{name}"

    def submit(self, workflow: Workflow) -> str:
        if self.dropped:
            self.dropped -= 1
            raise TransportFailure("transient", "the tunnel is closed")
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
@pytest.mark.spec("video:making:a-one-way-video-runs-its-own-graph")
@pytest.mark.parametrize("name", ["loop-wan", "oneway-wan"])
def test_raw_clip_is_on_disk_before_its_record_moves(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = _video(_group(tmp_path / "runs"), recipe=name)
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
    recipe = load_recipe(name)
    committed = recipe.graph()
    assert graph.keys() == committed.keys()
    assert {node for node in graph if graph[node] != committed[node]} == {
        recipe.node(role) for role in PATCHED
    }

    def patched(role: str) -> dict[str, Any]:
        return graph[recipe.node(role)]["inputs"]

    assert patched("still")["image"] == "stored-42.video-1.png"
    for role in ("half", "loop"):
        assert (patched(role)["width"], patched(role)["height"]) == (WIDTH, HEIGHT)
    assert patched("positive")["text"] == "she turns"
    assert patched("sample_high")["noise_seed"] == 5
    assert patched("sample_low")["noise_seed"] == 5
    assert patched("save")["filename_prefix"] == "42.video-1"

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

    # A session says so with the clip's own remedy: a retry refuses it again.
    session = Making(video.run.path.parent, Endpoint(), FakeCodec(frames=FEWEST - 1))
    assert session.run([video]) == 1
    said = session.err.getvalue()
    assert f"kept as {video.raw.name}" not in said
    assert "delete it, and a session renders the video again" in said
    assert "finishes it free" not in said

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
        folder = self.runs.parent / VIDEO_SESSIONS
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
        (path,) = (self.runs.parent / VIDEO_SESSIONS).glob("*.json")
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
        "video": video.k,
        "state": "done",
    }


def _unmade_line(video: Video, n: int, message: str) -> dict[str, Any]:
    return {**_made_line(video, n), "state": "failed", "message": message}


def _refused(said: str) -> list[str]:
    """Return each sentence `said` on standard error after `refused: `."""
    return [
        line.removeprefix("refused: ")
        for line in said.splitlines()
        if line.startswith("refused: ")
    ]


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
    said = session.err.getvalue()
    assert f"kept as {first.raw.name}, and `{RETRY}` finishes it free" in said
    (why,) = _refused(said)
    assert session.images() == [_unmade_line(first, 1, why), _made_line(second, 2)]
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
    (why,) = _refused(session.err.getvalue())
    assert session.images() == [_unmade_line(first, 1, why), _made_line(second, 2)]
    assert session.record()["outcome"] == "failed"


@pytest.mark.spec_exempt(
    "structural: twin of test_a_failed_video_records_why_and_the_next_is_made"
)
def test_a_dropped_tunnel_leaves_the_video_queued(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    queued = first.read()
    client = Endpoint(dropped=1)
    session = Making(runs, client)

    assert session.run([first, second]) == 1

    assert first.read() == queued
    assert second.read()["outcome"] == "made"
    assert client.stats_calls == 3
    said = session.err.getvalue()
    assert f"it stays queued, and `{RETRY}` makes it" in said
    assert "recorded failed" not in said


@pytest.mark.spec_exempt("structural: a disk fault in the paid session is refused")
@pytest.mark.parametrize(
    ("full", "refused", "said"),
    [
        ("42.video-1.raw.mp4", 0, "its paid clip is lost"),
        ("42.video-1.json", 0, "its clip is kept as 42.video-1.raw.mp4"),
        ("42.video-1.json", 1, "could not be recorded failed"),
    ],
    ids=["raw", "record", "failure"],
)
def test_a_full_disk_ends_the_session_refused(
    full: str,
    refused: int,
    said: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runs, first, second = _two(tmp_path)
    queued = first.read(), second.read()
    move = os.replace

    def filled(source: str, destination: str) -> None:
        if Path(destination).name == full:
            raise OSError(28, "No space left on device")
        move(source, destination)

    monkeypatch.setattr(os, "replace", filled)
    client = Endpoint(refused=refused)
    session = Making(runs, client)

    with pytest.raises(Refusal, match="No space left") as ended:
        session.run([first, second])

    assert said in str(ended.value)
    assert f"`{RETRY}`" in str(ended.value)
    assert (first.read(), second.read()) == queued
    assert [name for name, _ in client.uploads] == ["42.video-1.png"]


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
    # The failed video's line is printed before the endpoint is asked again.
    (why,) = _refused(session.err.getvalue())
    assert session.images() == [_unmade_line(first, 1, why)]
    record = session.record()
    assert record["outcome"] == "failed"
    assert record["steps"] == {"pod": "ready", "models": "done", "teardown": "done"}


# --- a chain of segments --------------------------------------------------------

# The level of each clip's last frame, which a later segment starts from.
LAST = 7


@dataclass
class Ending(FakeCodec):
    """A `FakeCodec` whose every clip ends on a frame of `LAST`, noting each read.

    `read_as` holds each clip read, with its video's outcome at that moment.
    """

    video: Video | None = None
    read_as: list[tuple[str, str]] = field(default_factory=list)

    def read(self, clip: Path, width: int, height: int) -> bytes:
        if self.video is not None:
            self.read_as.append((clip.name, self.video.read()["outcome"]))
        frames = np.frombuffer(super().read(clip, width, height), np.uint8).copy()
        frames = frames.reshape(-1, height, width, 3)
        frames[-1] = LAST
        return frames.tobytes()


class Unreadable(FakeCodec):
    """A `FakeCodec` that can read no clip."""

    def read(self, clip: Path, width: int, height: int) -> bytes:
        raise UnfinishableClip(f"ffmpeg could not read {clip.name}: bad data")


class RefusesSecond(Endpoint):
    """An `Endpoint` that refuses the second graph it is given, and no other."""

    def __init__(self) -> None:
        super().__init__()
        self.given = 0

    def submit(self, workflow: Workflow) -> str:
        self.given += 1
        if self.given == 2:
            raise TransportFailure(
                "permanent", "the endpoint refused the graph: no FrameInterpolate"
            )
        return super().submit(workflow)


def _chain(tmp_path: Path, seconds: int = 10) -> tuple[Path, Video]:
    """Return a runs root holding one queued one-way video of `seconds`."""
    runs = tmp_path / "b" / "runs"
    return runs, _video(_group(runs), recipe="oneway-wan", seconds=seconds)


def _inputs(client: Endpoint, role: str) -> list[dict[str, Any]]:
    """Return the inputs of `role`'s node in each graph `client` was given, in turn."""
    recipe = load_recipe("oneway-wan")
    return [graph[recipe.node(role)]["inputs"] for graph in client.submissions]


@pytest.mark.spec("video:chain:a-later-segment-starts-from-the-last-frame")
def test_chain_starts_a_later_segment_from_the_last_frame(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    client = Endpoint()

    assert Making(runs, client, Ending()).run([video]) == 0

    (first, stripped), (second, start) = client.uploads
    assert (first, stripped) == (
        "42.video-1.png",
        strip_metadata(video.group / "42.png"),
    )
    assert second == "42.video-1.start-2.png"
    still = np.asarray(Picture.open(io.BytesIO(start)))
    assert still.shape == (HEIGHT, WIDTH, 3)
    assert (still == LAST).all()
    assert [one["image"] for one in _inputs(client, "still")] == [
        "stored-42.video-1.png",
        "stored-42.video-1.start-2.png",
    ]
    assert [one["length"] for one in _inputs(client, "kept")] == [160, 161]
    for role in ("sample_high", "sample_low"):
        assert [one["noise_seed"] for one in _inputs(client, role)] == [5, 5]
    assert video.read()["outcome"] == "made"


@pytest.mark.spec("video:chain:each-segment-is-kept-before-it-is-read")
def test_chain_keeps_each_segment_before_it_reads_it(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    codec = Ending(video=video)

    assert Making(runs, Endpoint(), codec).run([video]) == 0

    # The first clip is read for its last frame, then both for the finish.
    assert codec.reads == [
        ("42.video-1.raw-1.mp4", CLIP),
        ("42.video-1.raw-1.mp4", CLIP),
        ("42.video-1.raw-2.mp4", CLIP),
    ]
    assert codec.read_as[0] == ("42.video-1.raw-1.mp4", "queued")
    assert _names(video.group) == ["42.png", "42.video-1.json", "42.video-1.mp4"]


@pytest.mark.spec("video:chain:a-stopped-chain-resumes")
def test_chain_resumes_at_the_first_segment_not_kept(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    video.record.write_text(json.dumps({**video.read(), "duration": 200.0}))
    (video.group / "42.video-1.raw-1.mp4").write_bytes(CLIP)
    client = Endpoint()

    assert Making(runs, client, Ending()).run([video]) == 0

    assert [name for name, _ in client.uploads] == ["42.video-1.start-2.png"]
    assert [one["length"] for one in _inputs(client, "kept")] == [161]
    made = video.read()
    assert made["outcome"] == "made"
    # The second segment's seconds are added to the first's, not put in their place.
    assert made["duration"] >= 200.0


@pytest.mark.spec("video:chain:a-failed-segment-fails-the-video")
def test_chain_a_failed_segment_fails_the_video(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    session = Making(runs, RefusesSecond(), Ending())

    assert session.run([video]) == 1

    failed = video.read()
    assert failed["outcome"] == "failed"
    assert "refused the graph: no FrameInterpolate" in failed["reason"]
    assert _names(video.group) == ["42.png", "42.video-1.json", "42.video-1.raw-1.mp4"]
    (why,) = _refused(session.err.getvalue())
    assert "it is recorded failed" in why


@pytest.mark.spec("video:chain:a-clip-of-five-seconds-is-one-pass")
def test_chain_of_five_seconds_is_one_pass(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path, seconds=5)
    client = Endpoint()
    codec = FakeCodec()

    assert Making(runs, client, codec).run([video]) == 0

    assert [name for name, _ in client.uploads] == ["42.video-1.png"]
    assert [one["length"] for one in _inputs(client, "kept")] == [160]
    assert codec.reads == [("42.video-1.raw.mp4", CLIP)]
    assert video.read()["outcome"] == "made"


class Telling(Endpoint):
    """An `Endpoint` noting, at each graph it is given, the segment lines printed."""

    def __init__(self, out: io.StringIO) -> None:
        super().__init__()
        self.out = out
        self.told: list[int] = []

    def submit(self, workflow: Workflow) -> str:
        self.told.append(self.out.getvalue().count('"step": "segment"'))
        return super().submit(workflow)


def _segment_lines(out: io.StringIO) -> list[dict[str, Any]]:
    lines = [progress_line(line) for line in out.getvalue().splitlines()]
    return [line for line in lines if line and line.get("step") == "segment"]


def _segments_said(err: io.StringIO) -> list[str]:
    return [line for line in err.getvalue().splitlines() if line.startswith("segment")]


@pytest.mark.spec("video:record:a-segment-is-reported")
def test_chain_reports_its_segment(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    out = io.StringIO()
    client = Telling(out)
    session = Making(runs, client, Ending(), out=out)

    assert session.run([video]) == 0

    lines = _segment_lines(out)
    assert [(one["n"], one["of"], one["video"]) for one in lines] == [
        (1, 2, 1),
        (2, 2, 1),
    ]
    assert all("state" not in one for one in lines)
    assert [one["seed"] for one in lines] == ["42", "42"]
    # Each line is printed before the graph of its segment is given.
    assert client.told == [1, 2]
    assert _segments_said(session.err) == ["segment 1/2", "segment 2/2"]
    # The twin: a clip of one pass has none.
    one_runs, one_video = _chain(tmp_path / "one", seconds=5)
    quiet = Making(one_runs, Endpoint(), Ending())

    assert quiet.run([one_video]) == 0

    assert _segment_lines(quiet.out) == []
    assert _segments_said(quiet.err) == []


@pytest.mark.spec("video:session:a-chain-short-of-a-segment-is-made")
def test_chain_a_short_chain_is_made(tmp_path: Path) -> None:
    runs, video = _chain(tmp_path)
    (video.group / "42.video-1.raw-1.mp4").write_bytes(CLIP)
    queued = video.read()

    found = found_videos([runs], [])[runs]

    assert (found.finish, found.make, found.refused) == ([], [(video, queued)], [])

    session = Session([runs], codec=Ending())

    assert session.run() == 0

    assert session.rented
    assert [name for name, _ in session.client.uploads] == ["42.video-1.start-2.png"]
    assert video.read()["outcome"] == "made"
    # The twin: with every segment kept, the chain is finished free.
    finished = _video(video.group, k=2, recipe="oneway-wan", seconds=10, prompt="away")
    for n in (1, 2):
        (video.group / f"42.video-2.raw-{n}.mp4").write_bytes(CLIP)

    found = found_videos([runs], [])[runs]

    assert (found.finish, found.make) == ([(finished, finished.read())], [])


# --- the limit and the price ----------------------------------------------------


def _made(video: Video, outcome: str, seconds: float, at: int) -> None:
    """Rewrite `video`'s record at `outcome` and `seconds`, written at `at`."""
    body = {**video.read(), "outcome": outcome, "duration": seconds}
    video.record.write_text(json.dumps(body))
    os.utime(video.record, (at, at))


@pytest.mark.spec("video:limit:the-limit-is-estimated")
def test_estimate_of_two_videos_none_recorded(tmp_path: Path) -> None:
    runs = tmp_path / "runs"

    got = estimate_videos({runs: 2}, {runs: recent_videos(runs)}, load_timing(), 7200)

    # 1.5 x (boot 600 + models 360 + 2 videos x 360 + teardown 120)
    assert got == Estimate(1800.0, 2700, False)


@pytest.mark.spec("video:limit:the-limit-is-estimated")
def test_estimate_takes_the_median_above_the_configured_video(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    timing = load_timing()

    got = estimate_videos({runs: 2}, {runs: [500.0, 900.0, 400.0]}, timing, 7200)

    assert got == Estimate(2080.0, 3120, False)
    # The twin: a median under the configured video counts as the configured one.
    assert estimate_videos({runs: 2}, {runs: [100.0]}, timing, 7200).seconds == 1800
    assert estimate_videos({runs: 9}, {runs: []}, timing, 3600).capped


@pytest.mark.spec("video:limit:the-limit-is-estimated")
def test_estimate_reads_the_newest_made_videos_alone(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    group = _group(runs)
    for k in range(1, RECENT + 2):
        _made(_video(group, k=k, prompt=f"turn {k}"), "made", 100.0 * k, 1000 + k)
    left = _video(group, k=RECENT + 2, prompt="kept, not finished")
    _made(left, "queued", 99999.0, 9000)
    _video(group, k=RECENT + 3, prompt="still queued")

    got = recent_videos(runs)

    assert got == [100.0 * k for k in range(RECENT + 1, 1, -1)]


@pytest.mark.spec("video:limit:a-long-video-is-quoted-by-its-segments")
def test_a_long_video_is_quoted_by_its_segments(tmp_path: Path) -> None:
    runs = tmp_path / "b" / "runs"
    group = _group(runs)
    long = _video(group, k=1, recipe="oneway-wan", seconds=10, prompt="far")
    short = _video(group, k=2, recipe="oneway-wan", seconds=3, prompt="near")
    old = _video(group, k=3, prompt="no seconds recorded")

    quote = priced([(long, long.read()), (short, short.read())], 7200)

    # 1.5 x (boot 600 + models 360 + 3 segments x 360 + teardown 120)
    assert quote.estimate == Estimate(2160.0, 3240, False)
    assert priced([(old, old.read())], 7200).estimate == Estimate(1440.0, 2160, False)

    # A made video's duration is taken a segment: 900 s of 2 segments is 450 s.
    _made(
        _video(group, k=4, recipe="oneway-wan", seconds=10, prompt="a"),
        "made",
        900,
        1000,
    )
    _made(_video(group, k=5, prompt="b"), "made", 300.0, 2000)

    assert recent_videos(runs) == [300.0, 450.0]
    # The median is 375 s a segment, above the configured 360 s: 2 segments at it.
    queued = _video(group, k=6, recipe="oneway-wan", seconds=10, prompt="c")
    assert priced([(queued, queued.read())], 7200).estimate.seconds == 1830.0
    # The twin: a segment's median below the configured time counts as the configured.
    _made(_video(group, k=7, prompt="d"), "made", 100.0, 3000)
    _made(_video(group, k=8, prompt="e"), "made", 100.0, 3001)
    assert priced([(queued, queued.read())], 7200).estimate.seconds == 1800.0


@pytest.mark.spec("video:limit:a-long-video-is-quoted-by-its-segments")
def test_a_video_is_quoted_by_its_seconds_in_segments(tmp_path: Path) -> None:
    runs = tmp_path / "b" / "runs"
    group = _group(runs)
    six = _video(group, k=1, recipe="oneway-wan", seconds=6, prompt="a")
    three = _video(group, k=2, recipe="oneway-wan", seconds=3, prompt="b")

    # A 6 s video weighs 1.2 segments and a 3 s one a whole segment, none less.
    assert weight_of(6) == 1.2
    assert weight_of(3) == 1.0
    quote = priced([(six, six.read()), (three, three.read())], 7200)
    # 1.5 x (boot 600 + models 360 + 2.2 segments x 360 + teardown 120)
    assert quote.estimate == Estimate(1872.0, 2808, False)

    # A 6 s chain made in 600 s took 500 s a segment, not the 300 s of its two passes.
    _made(six, "made", 600.0, 1000)
    assert recent_videos(runs) == [500.0]


@pytest.mark.spec("video:chain:a-stopped-chain-resumes")
def test_a_kept_segment_no_codec_reads_is_refused_before_a_pod_is_rented(
    tmp_path: Path,
) -> None:
    runs, video = _chain(tmp_path)
    kept = video.group / "42.video-1.raw-1.mp4"
    kept.write_bytes(CLIP)
    session = Session([runs], codec=Unreadable())

    assert session.run() == 1

    assert not session.rented
    (why,) = _refused(session.err.getvalue())
    assert "ffmpeg could not read 42.video-1.raw-1.mp4" in why
    assert f"delete {kept}" in why
    assert video.read()["outcome"] == "queued"
    assert kept.read_bytes() == CLIP


# --- render --videos: the free pass ---------------------------------------------


@dataclass
class Session:
    """`render --videos` over `roots` on the fakes, and what it rented and printed."""

    roots: list[Path]
    client: Endpoint = field(default_factory=Endpoint)
    codec: FakeCodec = field(default_factory=FakeCodec)
    opener: FakeOpen = field(default_factory=FakeOpen)
    busy: bool = False
    out: io.StringIO = field(default_factory=io.StringIO)
    err: io.StringIO = field(default_factory=io.StringIO)

    def run(
        self,
        *requests: str,
        without: list[Path] | None = None,
        limit: int | None = None,
        **seams: object,
    ) -> int:
        args = argparse.Namespace(
            runs=self.roots,
            requests=list(requests),
            without=without,
            limit=limit,
            session=None,
            progress="json",
        )
        wired = bare_wiring(out=self.out, err=self.err)
        fakes: dict[str, Any] = {
            "open_session": self.opener,
            "environ": {},
            "connect": lambda server: self.client,
            "busy": lambda port: self.busy,
            "kill": lambda: None,
            "codec": self.codec,
            "ssh_run": Ssh((0, b"")),
            "retry_s": 0,
        }
        fakes.update(seams)
        return run_video_session(args, wired, Seams(**fakes))

    @property
    def rented(self) -> bool:
        return bool(self.opener.folders)

    def records(self, runs: Path | None = None) -> list[dict[str, Any]]:
        folder = (runs or self.roots[0]).parent / VIDEO_SESSIONS
        return [json.loads(path.read_text()) for path in folder.glob("*.json")]

    def lines(self, step: str) -> list[dict[str, Any]]:
        lines = [progress_line(line) for line in self.out.getvalue().splitlines()]
        return [line for line in lines if line and line.get("step") == step]


@pytest.mark.spec("video:session:a-left-clip-is-finished-free")
def test_free_pass_finishes_a_left_clip_and_rents_nothing(tmp_path: Path) -> None:
    runs, first, _ = _two(tmp_path)
    _kept(first)
    second = _video(first.group, k=2, prompt="she looks away")
    _made(second, "made", 300.0, 1000)
    session = Session([runs])

    assert session.run() == 0

    assert not session.rented
    assert first.read()["outcome"] == "made"
    assert not first.raw.exists()
    assert first.clip.read_bytes() == b"the finished video"
    assert "nothing left to render; nothing was rented" in session.err.getvalue()
    assert [line["seed"] for line in session.lines("image")] == ["42"]
    assert session.records() == []


@pytest.mark.spec("video:session:a-failed-free-finish-rents-nothing")
def test_free_pass_a_failed_finish_rents_nothing(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    _kept(first)
    fault = Refusal("ffmpeg could not write 42.video-1.mp4: Conversion failed!")
    session = Session([runs], codec=FakeCodec(fails={first.clip.name: fault}))

    assert session.run() == 1

    assert not session.rented
    assert first.raw.read_bytes() == CLIP
    assert first.read()["outcome"] == "queued"
    assert second.read()["outcome"] == "queued"
    said = session.err.getvalue()
    assert "Conversion failed!" in said
    keeping = f"--without {first.clip}"
    assert keeping in said
    assert said.index(keeping) < said.index(f"deleting {first.raw}")
    assert session.records() == []

    # A clip no codec can finish has its line, saying why; a disk fault has none.
    assert session.lines("image") == []
    short = UnfinishableClip("it holds no frame")
    again = Session([runs], codec=FakeCodec(fails={first.clip.name: short}))
    assert again.run() == 1
    (why,) = _refused(again.err.getvalue())
    assert why.startswith(f"{first.clip} was not finished (it holds no frame)")
    assert again.lines("image") == [_unmade_line(first, 1, why)]


def _stale_by(change: str, video: Video) -> None:
    """Make `video` stale by `change`: its source gone or changed, recipe or record."""
    body = video.read()
    if change == "gone":
        (video.group / body["source"]).unlink()
    elif change == "changed":
        Picture.new("RGB", (2 * WIDTH, 2 * HEIGHT), (0, 0, 0)).save(
            video.group / body["source"]
        )
    elif change == "recipe":
        video.record.write_text(json.dumps({**body, "recipe_digest": "0" * 64}))
    else:
        video.record.write_text("{")


@pytest.mark.spec("video:session:a-stale-record-refuses")
@pytest.mark.parametrize(
    ("change", "refusal"),
    [
        ("gone", "its source 42.png is gone"),
        ("changed", "its source 42.png has changed"),
        ("recipe", "the recipe loop-wan has changed"),
        ("record", "42.video-1.json: is not valid JSON"),
    ],
)
def test_free_pass_a_stale_video_refuses_the_session(
    change: str, refusal: str, tmp_path: Path
) -> None:
    runs, first, second = _two(tmp_path)
    other = _video(_group(runs, "0456_bea"))
    _stale_by(change, first)
    _stale_by("recipe", other)
    session = Session([runs])

    assert session.run() == 1

    assert not session.rented
    said = session.err.getvalue()
    assert refusal in said
    assert f"discard {first.clip.absolute()}" in said
    # Every refusal is printed, not the first alone.
    assert f"discard {other.clip.absolute()}" in said
    assert second.read()["outcome"] == "queued"
    assert session.records() == []


@pytest.mark.spec("video:session:a-stale-record-refuses")
def test_free_pass_a_left_clip_of_a_gone_source_is_refused(tmp_path: Path) -> None:
    runs, first, _ = _two(tmp_path)
    _kept(first)
    _stale_by("gone", first)
    session = Session([runs])

    assert session.run() == 1

    assert not session.rented
    assert session.codec.reads == []
    assert first.raw.read_bytes() == CLIP
    assert "its source 42.png is gone" in session.err.getvalue()


@pytest.mark.spec("video:session:a-wrong-argument-is-refused")
@pytest.mark.parametrize("wrong", ["request", "made", "nowhere"])
def test_free_pass_a_wrong_argument_is_refused(wrong: str, tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    made = _video(first.group, k=3, prompt="made already")
    _made(made, "made", 300.0, 1000)
    session = Session([runs])

    if wrong == "request":
        status = session.run(f"{FLOW}=1")
        refusal = f"{FLOW}=1 names images"
    else:
        named = made.clip if wrong == "made" else tmp_path / "42.video-1.mp4"
        status = session.run(without=[named])
        refusal = f"--without {named} names no video this session"

    assert status == 1
    assert refusal in session.err.getvalue()
    assert not session.rented
    assert first.read()["outcome"] == second.read()["outcome"] == "queued"


@pytest.mark.spec("video:session:nothing-queued-rents-nothing")
def test_free_pass_nothing_queued_rents_nothing(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    _made(first, "made", 300.0, 1000)
    _made(second, "made", 300.0, 1000)
    session = Session([runs])

    assert session.run() == 0

    assert not session.rented
    assert "nothing queued; nothing was rented" in session.err.getvalue()
    assert session.records() == []


@pytest.mark.spec("video:failing:a-failed-video-is-not-taken")
def test_free_pass_a_failed_video_is_not_taken(tmp_path: Path) -> None:
    runs = tmp_path / "b" / "runs"
    video = _video(_group(runs))
    failed = {**video.read(), "outcome": "failed", "reason": "no FrameInterpolate"}
    video.record.write_text(json.dumps(failed))
    session = Session([runs])

    assert session.run() == 0

    assert not session.rented
    assert video.read() == failed
    assert "nothing queued; nothing was rented" in session.err.getvalue()


@pytest.mark.spec("video:pod:a-busy-port-is-refused")
def test_free_pass_a_busy_port_is_refused_before_a_finish(tmp_path: Path) -> None:
    runs, first, _ = _two(tmp_path)
    _kept(first)
    session = Session([runs], busy=True)

    assert session.run() == 1

    assert f"127.0.0.1:{VIDEO_PORT} already answers" in session.err.getvalue()
    assert session.codec.reads == []
    assert first.raw.read_bytes() == CLIP
    assert not session.rented


# --- render --videos: the rented half -------------------------------------------


@pytest.mark.spec("video:session:queued-videos-alone")
@pytest.mark.spec("video:record:written-apart")
def test_rented_makes_the_queued_videos_alone(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    short = approved(tmp_path, schema, vocabulary, "ada")
    runs = short.path.parent
    video = _video(_group(runs, "0123_bea"))
    done = _video(video.group, k=2, prompt="made already")
    _made(done, "made", 300.0, 1000)
    made = done.read()
    session = Session([runs])

    assert session.run() == 0

    assert [name for name, _ in session.client.uploads] == ["42.video-1.png"]
    assert video.read()["outcome"] == "made"
    assert done.read() == made
    assert not (runs.parent / SESSIONS).exists()
    (record,) = session.records()
    assert record["outcome"] == "done"
    assert record["asked"] == {FLOW: 1}
    digest = video.run.digest
    assert record["planned"] == [{"digest": digest, "flow": FLOW, "images": 1}]
    assert record["images"] == [
        {"digest": digest, "flow": FLOW, "version": 1, "seed": "42"}
    ]


@pytest.mark.spec("video:record:progress-is-reported")
def test_rented_reports_its_steps_and_each_video(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    session = Session([runs])

    assert session.run() == 0

    assert [line["state"] for line in session.lines("pod")] == ["starting", "ready"]
    assert [line["state"] for line in session.lines("teardown")] == ["done"]
    assert session.lines("image") == [_made_line(first, 1), _made_line(second, 2)]
    said = session.err.getvalue()
    assert f"made {first.clip}" in said
    assert f"made {second.clip}" in said


@pytest.mark.spec("video:record:progress-is-reported")
def test_progress_names_the_models_and_each_video(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    session = Session([runs])

    assert session.run() == 0

    lines = [progress_line(line) for line in session.out.getvalue().splitlines()]
    assert lines == [
        {"step": "pod", "state": "starting"},
        {"step": "pod", "state": "ready"},
        {"step": "models", "state": "starting"},
        {"step": "models", "state": "done"},
        _made_line(first, 1),
        _made_line(second, 2),
        {"step": "teardown", "state": "done"},
    ]
    (record,) = session.records()
    assert record["steps"] == {"pod": "ready", "models": "done", "teardown": "done"}


@pytest.mark.spec("video:record:an-unmade-video-is-reported")
@pytest.mark.parametrize(
    ("unmade", "said"),
    [
        ({"refused": 1}, "it is recorded failed"),
        ({"dropped": 1}, "it stays queued"),
        ({}, "was not finished"),
    ],
    ids=["failed", "dropped", "unfinished"],
)
def test_progress_reports_a_video_left_unmade(
    unmade: dict[str, int], said: str, tmp_path: Path
) -> None:
    runs, first, second = _two(tmp_path)
    fails = {} if unmade else {first.clip.name: UnfinishableClip("it holds no frame")}
    session = Session([runs], client=Endpoint(**unmade), codec=FakeCodec(fails=fails))

    assert session.run() == 1

    (why,) = _refused(session.err.getvalue())
    assert why.startswith(str(first.clip))
    assert said in why
    assert session.lines("image") == [
        _unmade_line(first, 1, why),
        _made_line(second, 2),
    ]
    (record,) = session.records()
    assert record["images"] == [
        {"digest": second.run.digest, "flow": FLOW, "version": 1, "seed": "42"}
    ]


@pytest.mark.spec("video:limit:the-limit-is-estimated")
@pytest.mark.spec("video:limit:the-price-is-printed")
def test_rented_prints_its_limit_and_price_before_it_rents(tmp_path: Path) -> None:
    runs, _, _ = _two(tmp_path)
    seen: list[str] = []
    session = Session([runs])
    opened = session.opener.__call__

    def opening(
        cwd: Path, environ: Mapping[str, str], say: Callable[[str], None], limit_s: int
    ) -> AbstractContextManager[FakeSession]:
        seen.append(session.err.getvalue())
        return opened(cwd, environ, say, limit_s)

    assert session.run(open_session=opening) == 0

    (said,) = seen
    assert "session limit 2700s\n" in said
    assert "2 video(s), about 30 min and $0.55, at most $0.83\n" in said
    (record,) = session.records()
    assert record["limit"] == 2700
    assert "before every video is made" not in said

    # A limit under the estimate says the session ends before its work.
    short, _, _ = _two(tmp_path / "short")
    cut = Session([short])
    assert cut.run(limit=1200) == 0
    assert "at most $0.37\n" in cut.err.getvalue()
    assert "ends before every video is made" in cut.err.getvalue()


@pytest.mark.spec("video:limit:a-limit-outside-the-bounds-is-refused")
@pytest.mark.parametrize(
    ("limit", "refusal"),
    [
        (7201, "--limit 7201s is above video/gpunit.toml's ceiling of 7200s"),
        (FLOOR_S - 1, f"--limit {FLOOR_S - 1}s ends before a pod held"),
    ],
)
def test_rented_a_limit_outside_the_bounds_is_refused(
    limit: int, refusal: str, tmp_path: Path
) -> None:
    runs, first, _ = _two(tmp_path)
    _kept(first)
    session = Session([runs])

    assert session.run(limit=limit) == 1

    assert refusal in session.err.getvalue()
    assert not session.rented
    assert session.codec.reads == []

    # The twin: the floor itself is the session's limit.
    assert Session([runs]).run(limit=FLOOR_S) == 0
    assert [record["limit"] for record in Session([runs]).records()] == [FLOOR_S]


@pytest.mark.spec("video:session:without-takes-a-video-out")
def test_rented_without_takes_a_video_out(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    session = Session([runs])

    assert session.run(without=[first.clip]) == 0

    assert first.read()["outcome"] == "queued"
    assert second.read()["outcome"] == "made"
    assert [name for name, _ in session.client.uploads] == ["42.video-2.png"]
    (record,) = session.records()
    assert record["asked"] == {FLOW: 1}


class Interrupted(Endpoint):
    """An endpoint whose first upload waits for the watchdog, then is interrupted.

    gpunit's handler raises `Interrupted` on the signal the watchdog sends.
    """

    def __init__(self, fired: threading.Event) -> None:
        super().__init__()
        self.fired = fired

    def upload_image(self, name: str, data: bytes) -> str:
        assert self.fired.wait(5)
        raise gpunit.Interrupted(15)


@pytest.mark.spec("video:pod:every-exit-closes-the-session")
def test_rented_a_silent_endpoint_closes_the_session(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    session = Session([runs], client=Endpoint(answers=0))

    assert session.run(wait_s=0, poll_s=0) == 1

    assert session.opener.closed == 1
    assert isinstance(session.opener.ended, Refusal)
    assert first.read()["outcome"] == second.read()["outcome"] == "queued"
    (record,) = session.records()
    assert record["outcome"] == "failed"
    assert "did not answer" in record["message"]


@pytest.mark.spec("video:pod:every-exit-closes-the-session")
def test_rented_the_limit_closes_the_session(tmp_path: Path) -> None:
    runs, first, second = _two(tmp_path)
    fired = threading.Event()
    session = Session([runs], client=Interrupted(fired))

    assert session.run(kill=fired.set, watchdog_s=0.05) == 143

    assert session.opener.closed == 1
    assert first.read()["outcome"] == second.read()["outcome"] == "queued"
    said = session.err.getvalue()
    assert f"`{again([runs], videos=True)}` makes only the rest" in said
    (record,) = session.records()
    assert record["outcome"] == "stopped"
    assert record["message"].startswith("the session reached its")


# --- the guards on a delete and a cancel ----------------------------------------


def _discard(path: Path) -> tuple[int, str]:
    """Run `discard` on `path`; return its exit and what it printed on stderr."""
    err = io.StringIO()
    status = run_discard(argparse.Namespace(image=path), bare_wiring(err=err))
    return status, err.getvalue()


def _edited(group: Path) -> Path:
    """Write edit 1 of seed 42 made from its render, with a video made from it."""
    (group / "42.edit-1.json").write_text(
        json.dumps({"schema": EDIT_FILE.schema, "source": "42.png"})
    )
    (group / "42.edit-1.png").write_bytes(b"an edit")
    video = _video(group, k=2, prompt="the edit turns")
    video.record.write_text(json.dumps({**video.read(), "source": "42.edit-1.png"}))
    return group / "42.edit-1.png"


@pytest.mark.spec("video:held:a-delete-is-refused")
@pytest.mark.parametrize("named", ["video", "render", "edit"])
def test_held_a_delete_that_takes_a_video_is_refused(
    named: str, tmp_path: Path
) -> None:
    runs = tmp_path / "b" / "runs"
    group = _group(runs)
    video = _video(group)
    (group / "42.render.json").write_text("{}")
    path = {"video": video.clip, "render": group / "42.png", "edit": _edited(group)}
    before = _names(group)

    with video_hold(runs.parent):
        status, said = _discard(path[named])

    assert status == 1
    assert "A video session is running" in said
    assert _names(group) == before
    assert takes_videos(path[named])

    # The twin: once no session holds the root, the delete goes.
    assert _discard(path[named])[0] == 0
    assert not path[named].exists()


@pytest.mark.spec("video:held:an-image-with-no-video-goes")
def test_held_an_image_with_no_video_goes(tmp_path: Path) -> None:
    runs = tmp_path / "b" / "runs"
    group = _group(runs)
    _video(group)
    Picture.new("RGB", (8, 8), STILL).save(group / "7.png")
    (group / "7.render.json").write_text("{}")

    with video_hold(runs.parent):
        status, _ = _discard(group / "7.png")

    assert status == 0
    assert _names(group) == ["42.png", "42.video-1.json"]
    # An edit no video was made from takes none, though its render's seed has one.
    (group / "42.edit-1.json").write_text(
        json.dumps({"schema": EDIT_FILE.schema, "source": "42.png"})
    )
    assert not takes_videos(group / "42.edit-1.png")


@pytest.mark.spec("video:held:a-free-finish-holds-its-root")
@pytest.mark.parametrize("spelled", ["whole", "dot"])
def test_held_a_free_finish_holds_its_root(
    spelled: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = tmp_path / "b" / "runs"
    video = _video(_group(runs))
    _kept(video)
    root = runs
    if spelled == "dot":
        # The root named from inside itself holds the same collection.
        monkeypatch.chdir(runs)
        root = Path()
    tried: list[tuple[int, str]] = []

    @dataclass
    class Discarding(FakeCodec):
        """A codec whose read tries to discard the video it reads."""

        def read(self, clip: Path, width: int, height: int) -> bytes:
            tried.append(_discard(video.clip))
            return super().read(clip, width, height)

    session = Session([root], codec=Discarding())

    assert session.run() == 0

    ((status, said),) = tried
    assert status == 1
    assert "A video session is running" in said
    assert not session.rented
    assert video.read()["outcome"] == "made"
    assert _names(video.group) == ["42.png", "42.video-1.json", "42.video-1.mp4"]

    # A rented session's record lands in the folder the guards ask.
    _video(video.group, k=2, prompt="she looks away")
    assert Session([root]).run() == 0
    assert len(session.records(runs)) == 1


@pytest.mark.spec("video:held:a-cancel-is-refused")
def test_held_a_cancel_is_refused(
    tmp_path: Path, schema: Schema, vocabulary: Vocabulary
) -> None:
    run = approved(tmp_path, schema, vocabulary, "ada")
    runs = run.path.parent
    review = run.directory(FLOW, "review")

    def cancel() -> tuple[int, str]:
        argv = ["approve", "--flow", FLOW, "--cancel", "--runs", str(runs), run.id]
        err = io.StringIO()
        wired = dataclasses.replace(wiring_from(runs=runs), err=err)
        return dispatch(build_parser().parse_args(argv), wired), err.getvalue()

    with video_hold(runs.parent):
        status, said = cancel()

    assert status == 1
    assert "A video session is running" in said
    assert (review / "001.approved.json").is_file()

    # The twin: once no session holds the root, the cancel goes.
    assert cancel()[0] == 0
    assert not (review / "001.approved.json").exists()
