"""The app's videos: their routes, and the CLI's own child they queue and take back."""

import dataclasses
import json
import shlex
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from isekai.foundation.artifacts import (  # noqa: E402
    EDIT_FILE,
    VIDEO_FILE,
    VideoOutcome,
    VideoRecord,
    read,
    replace,
)
from isekai.foundation.flow import Schema, load_flow  # noqa: E402
from isekai.foundation.refusal import Refusal  # noqa: E402
from isekai.foundation.run import FRAME_NAME, Run, edit_files, open_run  # noqa: E402
from isekai.interface.ui import HOST  # noqa: E402
from isekai.interface.ui.app import create_app  # noqa: E402
from isekai.interface.ui.jobs import Jobs  # noqa: E402
from isekai.interface.ui.routes.video_sessions import (  # noqa: E402
    _listed as session_listed,
)
from isekai.interface.ui.videos import (  # noqa: E402
    Listed,
    listed,
    queue,
    take_back,
)
from isekai.pipeline.caption import FakeReader  # noqa: E402
from isekai.pipeline.generate import prepare  # noqa: E402
from isekai.pipeline.review import approve, review  # noqa: E402
from isekai.pipeline.video import videos_of  # noqa: E402
from isekai.shared.vocabulary import Vocabulary  # noqa: E402
from tests.conftest import snapshot  # noqa: E402
from tests.fakes import FakeComfyClient  # noqa: E402
from tests.images import jpeg_bytes, png_bytes  # noqa: E402
from tests.stages import bare_wiring, caption, render, sheet  # noqa: E402

FLOW = "summon-anime-wai"
# A prompt that opens as a flag does, which the child must read as a prompt.
PROMPT = "-- she turns her head"


def _image(tmp_path: Path) -> Path:
    """Return a render's image in the outputs group of a run that holds its frame."""
    run = tmp_path / "runs" / "0123_ada"
    group = run / FLOW / "outputs" / "001"
    group.mkdir(parents=True)
    (run / FRAME_NAME).write_text("{}")
    image = group / "42.png"
    image.write_bytes(png_bytes(832, 1216))
    return image


def _queue(
    image: Path,
    *,
    seed: int = 5,
    edited: bool = True,
    seconds: int = 5,
    motion: str = "breathing",
) -> int:
    return queue(
        image,
        motion=motion,
        prompt=PROMPT,
        edited=edited,
        seed=seed,
        seconds=seconds,
    )


def _names(group: Path) -> list[str]:
    return sorted(path.name for path in group.iterdir())


@pytest.mark.spec("ui:video:queue-runs-the-verb")
def test_queue_writes_what_was_sent_and_answers_its_number(tmp_path: Path) -> None:
    image = _image(tmp_path)

    first = _queue(image)
    second = _queue(image, seed=6, edited=False)

    assert (first, second) == (1, 2)
    sent = read(image.parent / "42.video-1.json", VIDEO_FILE)
    assert (sent["source"], sent["motion"], sent["prompt"]) == (
        "42.png",
        "breathing",
        PROMPT,
    )
    assert (sent["edited"], sent["seed"], sent["outcome"]) == (True, 5, "queued")
    assert read(image.parent / "42.video-2.json", VIDEO_FILE)["edited"] is False


@pytest.mark.spec("ui:video:queue-runs-the-verb")
def test_queue_sends_seconds_to_the_verb(tmp_path: Path) -> None:
    image = _image(tmp_path)

    _queue(image, seconds=8, motion="walks away")

    assert read(image.parent / "42.video-1.json", VIDEO_FILE)["seconds"] == 8


@pytest.mark.spec("ui:video:a-refusal-is-the-verbs")
def test_queue_answers_the_verbs_refusal_and_writes_no_second_record(
    tmp_path: Path,
) -> None:
    image = _image(tmp_path)
    _queue(image)

    with pytest.raises(Refusal) as refused:
        _queue(image)

    said = str(refused.value)
    assert said.startswith(f"{image}: ")
    assert "already holds this image, prompt and seed" in said
    assert _names(image.parent) == ["42.png", "42.video-1.json"]

    with pytest.raises(Refusal):
        _queue(image, seed=6, seconds=11)

    assert _names(image.parent) == ["42.png", "42.video-1.json"]


def _take_back(clip: Path) -> None:
    """Take `clip` back as a view of the video `_queue` queued does."""
    take_back(clip, prompt=PROMPT, seed=5, edit=None)


def _queued(tmp_path: Path, outcome: VideoOutcome) -> tuple[Path, Path]:
    """Queue a video and give it `outcome`; return its image and its clip's path."""
    image = _image(tmp_path)
    _queue(image)
    record = image.parent / "42.video-1.json"
    body: VideoRecord = {**read(record, VIDEO_FILE), "outcome": outcome}
    replace(record, VIDEO_FILE, body)
    return image, image.parent / "42.video-1.mp4"


@pytest.mark.spec("ui:video:take-back-deletes-a-queued-video")
def test_take_back_deletes_a_queued_video_and_keeps_its_render(
    tmp_path: Path,
) -> None:
    image, clip = _queued(tmp_path, "queued")

    _take_back(clip)

    assert _names(image.parent) == ["42.png"]


@pytest.mark.spec("ui:video:take-back-refuses-a-made-or-paid-video")
@pytest.mark.parametrize(
    ("outcome", "raw", "verb"),
    [
        ("made", False, "discard"),
        ("failed", False, "discard"),
        ("queued", True, "render --videos"),
    ],
)
def test_take_back_refuses_a_made_or_paid_video_naming_what_to_run(
    outcome: VideoOutcome, raw: bool, verb: str, tmp_path: Path
) -> None:
    image, clip = _queued(tmp_path, outcome)
    if raw:
        (image.parent / "42.video-1.raw.mp4").write_bytes(b"x")
    held = _names(image.parent)
    target = tmp_path / "runs" if raw else clip

    with pytest.raises(Refusal) as refused:
        _take_back(clip)

    assert f"`python -m isekai {verb} {shlex.quote(str(target))}`" in str(refused.value)
    assert _names(image.parent) == held


@pytest.mark.spec("ui:video:take-back-refuses-a-made-or-paid-video")
def test_take_back_refuses_a_chain_holding_a_segment(tmp_path: Path) -> None:
    image, clip = _queued(tmp_path, "queued")
    (image.parent / "42.video-1.raw-1.mp4").write_bytes(b"x")
    held = _names(image.parent)
    runs = shlex.quote(str(tmp_path / "runs"))

    with pytest.raises(Refusal) as refused:
        _take_back(clip)

    assert "it holds a paid segment of its chain" in str(refused.value)
    assert f"`python -m isekai render --videos {runs}`" in str(refused.value)
    assert _names(image.parent) == held


@pytest.mark.spec("ui:video:take-back-refuses-a-made-or-paid-video")
def test_take_back_refuses_a_record_it_cannot_read_naming_the_discard(
    tmp_path: Path,
) -> None:
    image, clip = _queued(tmp_path, "queued")
    (image.parent / "42.video-1.json").write_text("{")

    with pytest.raises(Refusal) as refused:
        _take_back(clip)

    assert f"`python -m isekai discard {shlex.quote(str(clip))}`" in str(refused.value)
    assert _names(image.parent) == ["42.png", "42.video-1.json"]


@pytest.mark.spec_exempt("structural: a video already gone is refused by name")
def test_take_back_of_no_video_is_refused_naming_its_path(tmp_path: Path) -> None:
    image = _image(tmp_path)
    clip = image.parent / "42.video-1.mp4"

    with pytest.raises(Refusal) as refused:
        _take_back(clip)

    assert str(refused.value).startswith(f"{clip}: is not a video's path")
    assert _names(image.parent) == ["42.png"]


@pytest.mark.spec("ui:videos:a-damaged-record-marks-its-row")
@pytest.mark.parametrize(
    ("body", "said"),
    [
        ("{", "is not valid JSON"),
        ('{"schema": {"name": "video", "version": 1}}', "records no `source`"),
        (
            '{"schema": {"name": "video", "version": 1}, "source": "42.png", '
            '"prompt": "p", "edited": false, "seed": 5, "size": [416, 608]}',
            "records no `at`",
        ),
        (
            '{"schema": {"name": "video", "version": 1}, "source": "42.png", '
            '"prompt": "p", "edited": false, "seed": 5, "size": [416, 608], '
            '"at": "2026-12-16T09:12:00Z", "outcome": "lost"}',
            "records no `outcome` it can have",
        ),
    ],
)
def test_listed_marks_a_damaged_record_and_keeps_the_others_whole(
    body: str, said: str, tmp_path: Path
) -> None:
    image = _image(tmp_path)
    _queue(image)
    _queue(image, seed=6)
    (image.parent / "42.video-1.json").write_text(body)

    broken, whole = listed(image.parent, 42)

    assert (broken.k, broken.state, broken.edit, broken.motion) == (
        1,
        "damaged",
        None,
        None,
    )
    assert broken.refusal is not None
    assert broken.refusal.startswith("42.video-1.json: ")
    assert said in broken.refusal
    assert whole == Listed(2, "queued", None, "breathing", None)


@pytest.mark.spec("ui:videos:a-damaged-record-marks-its-row")
def test_listed_marks_a_video_with_no_record_damaged(tmp_path: Path) -> None:
    image = _image(tmp_path)
    (image.parent / "42.video-3.mp4").write_bytes(b"x")

    (only,) = listed(image.parent, 42)

    assert (only.k, only.state) == (3, "damaged")
    assert str(only.refusal).startswith("42.video-3.json: cannot be read")


def _seconds(image: Path, k: int, seconds: int | None) -> None:
    """Give video `k` of `image`'s group `seconds`, or no `seconds` key."""
    record = image.parent / f"42.video-{k}.json"
    body = read(record, VIDEO_FILE)
    body.pop("seconds", None)
    if seconds is not None:
        body["seconds"] = seconds
    replace(record, VIDEO_FILE, body)


@pytest.mark.spec("ui:video-drawer:a-chains-tile-names-its-segment")
def test_a_session_lists_a_chains_segments(tmp_path: Path) -> None:
    image = _image(tmp_path)
    asked = [10, 6, 3, None]
    for k, seconds in enumerate(asked, start=1):
        _queue(image, seed=k)
        _seconds(image, k, seconds)

    found = [
        session_listed("b", video, video.read(), {})
        for video in videos_of(tmp_path / "runs")
    ]

    # Ten and six seconds are two passes; three, and a record with none, one.
    assert [one.get("segments") for one in found] == [2, 2, 1, 1]
    assert {one["state"] for one in found} == {"waiting"}
    assert {one.get("segment") for one in found} == {None}


@dataclasses.dataclass(frozen=True)
class Served:
    """The app over one render of seed 42 and its bake, and the render's address."""

    client: TestClient
    run: Run
    at: str
    group: Path


@pytest.fixture
def served(tmp_path: Path, schema: Schema, vocabulary: Vocabulary) -> Served:
    """Serve a library holding an 832x1216 render and a 640x960 bake of it."""
    library = tmp_path / "lib"
    (library / "b" / "sources").mkdir(parents=True)
    photo = tmp_path / "ada.jpg"
    photo.write_bytes(jpeg_bytes(1200, 900))
    run = open_run(photo, library / "b" / "runs")
    caption(run, FakeReader(prose="Dark brown hair, brown eyes."))
    sheet(run, schema, vocabulary)
    review(run, FLOW)
    approve(run, FLOW, schema, vocabulary)
    flow = load_flow(FLOW)
    prepare(run, {FLOW: flow})
    pod = FakeComfyClient(view_bytes=png_bytes(832, 1216))
    render(run, flow, pod, seeds=[42], poll=0)
    group = run.directory(FLOW, "outputs", "001")
    image, record, _ = edit_files(group, 42, 1)
    body = {"schema": EDIT_FILE.schema, "edit": "tattoo", "source": "42.png"}
    record.write_text(json.dumps(body))
    image.write_bytes(png_bytes(640, 960))

    wired = bare_wiring(runs_root=library / "b" / "runs")
    bundle = tmp_path / "dist"
    bundle.mkdir()
    (bundle / "index.html").write_text("<!doctype html>")
    app = create_app(
        library,
        wired,
        flows=(FLOW,),
        bundle=bundle,
        wire=lambda runs: dataclasses.replace(wired, runs_root=runs),
        host=HOST,
        port=8765,
    )
    return Served(
        TestClient(app, base_url=f"http://{HOST}:8765"),
        run,
        f"/api/c/b/renders/{run.digest}/{FLOW}/v1/42",
        group,
    )


@pytest.mark.spec("ui:video:the-offer-is-served")
def test_offer_is_served_for_a_render_and_its_bake_and_writes_nothing(
    served: Served,
) -> None:
    before = snapshot(served.run.path)

    render_offer = served.client.get(f"{served.at}/videos/offer").json()
    bake_offer = served.client.get(f"{served.at}/videos/offer?edit=1").json()

    loop = [
        "breathing",
        "hair in a breeze",
        "a slight head tilt",
        "a blink and a smile",
        "camera only",
    ]
    one_way = [
        "walks away",
        "turns around",
        "raises both hands",
        "hands on the head",
        "waves",
        "walks toward the camera",
    ]
    assert list(render_offer["prompts"]) == [*loop, *one_way]
    assert render_offer["recipes"] == {
        **dict.fromkeys(loop, "loop-wan"),
        **dict.fromkeys(one_way, "oneway-wan"),
    }
    assert render_offer["prompts"]["camera only"].startswith(
        "Anime illustration, Live2D style, very limited motion. "
    )
    assert render_offer["prompts"]["waves"].startswith(
        "Anime illustration, smooth natural motion. "
    )
    assert (render_offer["size"], bake_offer["size"]) == ([416, 608], [320, 480])
    assert "frames" not in render_offer
    assert (render_offer["fps"], render_offer["seconds"]) == (32, 5)
    assert [render_offer[key] for key in ("least", "most", "loop_most")] == [2, 10, 5]
    assert str(int(render_offer["seed"])) == render_offer["seed"]
    assert bake_offer["prompts"] == render_offer["prompts"]
    assert bake_offer["recipes"] == render_offer["recipes"]
    assert snapshot(served.run.path) == before


@pytest.mark.spec_exempt("structural: an offer of no such bake is refused by name")
def test_offer_of_a_bake_the_render_lacks_is_refused(served: Served) -> None:
    refused = served.client.get(f"{served.at}/videos/offer?edit=7")

    assert refused.status_code == 409
    assert "holds no bake '7'" in refused.json()["refusal"]


# A body the page could send for the render's bake.
BODY: dict[str, Any] = {
    "motion": "breathing",
    "prompt": PROMPT,
    "edited": True,
    "seed": "18446744073709551615",
    "seconds": 5,
    "edit": 1,
}


@pytest.mark.spec("ui:video:queue-runs-the-verb")
def test_queue_route_queues_the_bake_it_names_and_answers_its_number(
    served: Served,
) -> None:
    queued = served.client.post(f"{served.at}/videos", json=BODY)

    assert (queued.status_code, queued.json()) == (200, {"k": 1})
    sent = read(served.group / "42.video-1.json", VIDEO_FILE)
    assert (sent["source"], sent["prompt"], sent["seed"], sent["edited"]) == (
        "42.edit-1.png",
        PROMPT,
        18446744073709551615,
        True,
    )


@pytest.mark.spec("ui:videos:the-detail-lists-the-videos")
def test_listed_videos_are_in_the_renders_detail_each_with_its_bake(
    served: Served,
) -> None:
    assert served.client.get(served.at).json()["videos"] == []
    served.client.post(f"{served.at}/videos", json={**BODY, "edit": None})
    served.client.post(f"{served.at}/videos", json=BODY)

    row = {"state": "queued", "motion": "breathing", "refusal": None}
    assert served.client.get(served.at).json()["videos"] == [
        {**row, "k": 1, "edit": None},
        {**row, "k": 2, "edit": 1},
    ]


@pytest.mark.spec("ui:videos:a-render-carries-its-count")
def test_videos_of_a_render_are_counted_in_the_served_hub(served: Served) -> None:
    served.client.post(f"{served.at}/videos", json={**BODY, "edit": None})
    served.client.post(f"{served.at}/videos", json=BODY)
    # The hub lists a source by its file, the photograph the run was opened from.
    sources = served.run.path.parent.parent / "sources"
    (sources / "ada.jpg").write_bytes(jpeg_bytes(1200, 900))

    (source,) = served.client.get("/api/c/b/hub").json()["sources"]

    assert source["cells"][FLOW]["images"] == [
        {"version": 1, "seed": "42", "videos": 2}
    ]


@pytest.mark.spec("ui:videos:a-queued-video-shows-its-record")
def test_read_video_answers_a_queued_videos_record(served: Served) -> None:
    served.client.post(f"{served.at}/videos", json=BODY)
    sent = read(served.group / "42.video-1.json", VIDEO_FILE)

    answered = served.client.get(f"{served.at}/videos/1")

    assert answered.json() == {
        "state": "queued",
        "motion": "breathing",
        "recipe": "loop-wan",
        "prompt": PROMPT,
        "edited": True,
        "seed": "18446744073709551615",
        "seconds": 5,
        "size": [320, 480],
        "edit": 1,
        "at": sent["at"],
        "reason": None,
    }

    # A video's own length is read back, for *Make another* to open on.
    served.client.post(f"{served.at}/videos", json={**BODY, "edit": None, "seconds": 3})
    assert served.client.get(f"{served.at}/videos/2").json()["seconds"] == 3


@pytest.mark.spec_exempt("structural: a video there is no reading is refused by name")
@pytest.mark.parametrize(
    ("n", "said"),
    [
        ("2", "holds no video '2'"),
        ("01", "holds no video '01'"),
        ("x", "holds no video 'x'"),
        ("1", "42.video-1.json: is not valid JSON"),
    ],
)
def test_read_video_of_none_or_of_a_damaged_one_is_refused(
    n: str, said: str, served: Served
) -> None:
    served.client.post(f"{served.at}/videos", json=BODY)
    (served.group / "42.video-1.json").write_text("{")

    refused = served.client.get(f"{served.at}/videos/{n}")

    assert refused.status_code == 409
    assert said in refused.json()["refusal"]


@pytest.mark.spec("ui:video:take-back-deletes-a-queued-video")
def test_take_back_route_deletes_the_video_it_names(served: Served) -> None:
    def take(shown: dict[str, Any]) -> Any:  # noqa: ANN401 -- the client's response
        named = {key: shown[key] for key in ("prompt", "seed", "edit")}
        return served.client.request("DELETE", f"{served.at}/videos/1", json=named)

    served.client.post(f"{served.at}/videos", json=BODY)
    first = served.client.get(f"{served.at}/videos/1").json()
    # Another view takes video 1 back and queues another, which takes its number.
    take(first)
    served.client.post(f"{served.at}/videos", json={**BODY, "prompt": "she waves"})
    before = _names(served.group)

    stale = take(first)

    assert stale.status_code == 409
    assert "reload" in stale.json()["refusal"]
    assert _names(served.group) == before

    taken = take(served.client.get(f"{served.at}/videos/1").json())

    assert (taken.status_code, taken.json()) == (200, {"deleted": True})
    assert _names(served.group) == [
        name for name in before if name != "42.video-1.json"
    ]


def _recorded(served: Served, outcome: VideoOutcome) -> tuple[Path, Path]:
    """Queue video 1 of the render, give it `outcome`; return its record and clip."""
    served.client.post(f"{served.at}/videos", json={**BODY, "edit": None})
    record = served.group / "42.video-1.json"
    body: VideoRecord = {**read(record, VIDEO_FILE), "outcome": outcome}
    replace(record, VIDEO_FILE, body)
    return record, served.group / "42.video-1.mp4"


def _shown(served: Served) -> dict[str, Any]:
    """Return what video 1's view shows of it, as its writes send it back."""
    view = served.client.get(f"{served.at}/videos/1").json()
    return {key: view[key] for key in ("prompt", "seed", "edit")}


@pytest.mark.spec("ui:videos:a-gone-clip-reads-missing")
def test_video_missing_is_what_a_made_video_with_no_clip_reads(served: Served) -> None:
    def read_both() -> tuple[str, dict[str, Any]]:
        (row,) = served.client.get(served.at).json()["videos"]
        return row["state"], served.client.get(f"{served.at}/videos/1").json()

    record, clip = _recorded(served, "made")
    clip.write_bytes(b"clip")
    listed_as, view = read_both()
    assert (listed_as, view["state"], view["reason"]) == ("made", "made", None)
    clip.unlink()
    held = record.read_bytes()

    listed_as, view = read_both()

    assert (listed_as, view["state"]) == ("missing", "missing")
    assert f"`python -m isekai discard {shlex.quote(str(clip))}`" in view["reason"]
    refused = served.client.get(f"{served.at}/videos/1/clip").json()["refusal"]
    assert refused == f"{clip.name}: {view['reason']}"
    assert record.read_bytes() == held


@pytest.mark.spec("ui:delete-video:yes-discards-the-video")
@pytest.mark.parametrize(
    ("outcome", "clipped"),
    [("made", True), ("failed", False), ("made", False)],
)
def test_video_discard_deletes_a_finished_video_and_keeps_its_render(
    outcome: VideoOutcome, clipped: bool, served: Served
) -> None:
    before = _names(served.group)
    _, clip = _recorded(served, outcome)
    if clipped:
        clip.write_bytes(b"clip")

    answered = served.client.post(f"{served.at}/videos/1/discard", json=_shown(served))

    assert (answered.status_code, answered.json()) == (200, {"deleted": True})
    assert _names(served.group) == before


@pytest.mark.spec("ui:delete-video:a-queued-or-changed-video-is-refused")
@pytest.mark.parametrize(
    ("outcome", "changed", "said"),
    [
        ("queued", {}, "Take back"),
        ("made", {"prompt": "she waves"}, "reload"),
        ("made", {"seed": "6"}, "reload"),
        ("made", {"edit": 1}, "reload"),
    ],
)
def test_video_discard_refuses_a_queued_or_changed_video(
    outcome: VideoOutcome, changed: dict[str, Any], said: str, served: Served
) -> None:
    _recorded(served, outcome)
    sent = {**_shown(served), **changed}
    before = snapshot(served.run.path)

    refused = served.client.post(f"{served.at}/videos/1/discard", json=sent)

    assert refused.status_code == 409
    assert said in refused.json()["refusal"]
    assert snapshot(served.run.path) == before


@pytest.mark.spec("ui:videos:queue-again-queues-the-video")
def test_video_again_queues_a_failed_video_under_its_number_prompt_and_seed(
    served: Served,
) -> None:
    record, _ = _recorded(served, "failed")
    failed: VideoRecord = {**read(record, VIDEO_FILE), "reason": "the endpoint failed"}
    replace(record, VIDEO_FILE, failed)

    answered = served.client.post(f"{served.at}/videos/1/again", json=_shown(served))

    assert (answered.status_code, answered.json()) == (200, {"k": 1})
    queued = read(record, VIDEO_FILE)
    assert (queued["outcome"], queued["prompt"], queued["seed"]) == (
        "queued",
        failed["prompt"],
        failed["seed"],
    )
    assert "reason" not in queued


@pytest.mark.spec("ui:videos:queue-again-is-refused")
@pytest.mark.parametrize(
    ("outcome", "changed", "said"),
    [
        ("queued", {}, "not failed"),
        ("made", {}, "not failed"),
        ("failed", {"prompt": "she waves"}, "reload"),
        ("failed", {"seed": "6"}, "reload"),
        ("failed", {"edit": 1}, "reload"),
    ],
)
def test_video_again_refuses_a_video_not_failed_or_changed(
    outcome: VideoOutcome, changed: dict[str, Any], said: str, served: Served
) -> None:
    _recorded(served, outcome)
    sent = {**_shown(served), **changed}
    before = snapshot(served.run.path)

    refused = served.client.post(f"{served.at}/videos/1/again", json=sent)

    assert refused.status_code == 409
    assert said in refused.json()["refusal"]
    assert snapshot(served.run.path) == before


@pytest.mark.spec_exempt("structural: the video slot holds before the verb's lock does")
@pytest.mark.parametrize(
    ("method", "tail", "outcome"),
    [
        ("DELETE", "", "queued"),
        ("POST", "/discard", "made"),
        ("POST", "/again", "failed"),
    ],
)
def test_video_writes_are_refused_while_the_video_job_holds_the_collection(
    method: str,
    tail: str,
    outcome: VideoOutcome,
    served: Served,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _recorded(served, outcome)
    sent = _shown(served)
    before = snapshot(served.run.path)
    # The job holds its slot while the volume comes up; no verb holds the lock yet.
    running = {"state": "running", "collection": "b", "collections": ["b"]}
    monkeypatch.setattr(Jobs, "slot", lambda self, kind: running)

    at = f"{served.at}/videos/1{tail}"
    refused = served.client.request(method, at, json=sent)

    assert refused.status_code == 409
    assert "A video session is running." in refused.json()["refusal"]
    assert snapshot(served.run.path) == before


@pytest.mark.spec_exempt("structural: a malformed body is refused, never failed")
@pytest.mark.parametrize(
    ("key", "value", "said"),
    [
        ("motion", None, "motion"),
        ("motion", "a\x00b", "motion"),
        ("prompt", 3, "prompt"),
        ("prompt", "a\x00b", "prompt"),
        ("prompt", "a\ud800b", "prompt"),
        ("edited", "yes", "edited"),
        ("seed", 5, "seed"),
        ("seed", "18446744073709551616", "seed"),
        ("seconds", "5", "seconds"),
        ("seconds", 5.5, "seconds"),
        ("seconds", True, "seconds"),
        ("edit", True, "edit"),
        ("edit", 0, "edit"),
        ("edit", "1", "edit"),
    ],
)
def test_queue_route_refuses_a_malformed_body_and_writes_nothing(
    key: str, value: object, said: str, served: Served
) -> None:
    before = snapshot(served.run.path)

    # A lone surrogate travels escaped, as `json.dumps` writes it.
    refused = served.client.post(
        f"{served.at}/videos",
        content=json.dumps({**BODY, key: value}),
        headers={"content-type": "application/json"},
    )

    assert refused.status_code == 409
    assert refused.json()["refusal"].startswith(said)
    assert snapshot(served.run.path) == before


@pytest.mark.spec_exempt("structural: a body lacking a key is refused by name")
def test_queue_route_refuses_a_body_lacking_a_key(served: Served) -> None:
    body = {key: value for key, value in BODY.items() if key != "seed"}

    refused = served.client.post(f"{served.at}/videos", json=body)

    assert refused.status_code == 409
    assert "the request lacks seed" in refused.json()["refusal"]
