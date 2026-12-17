"""The app's videos: queued and taken back through the CLI's own child."""

import shlex
from pathlib import Path

import pytest

from isekai.foundation.artifacts import (
    VIDEO_FILE,
    VideoOutcome,
    VideoRecord,
    read,
    replace,
)
from isekai.foundation.refusal import Refusal
from isekai.foundation.run import FRAME_NAME
from isekai.interface.ui.videos import queue, take_back
from tests.images import png_bytes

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


def _queue(image: Path, *, seed: int = 5, edited: bool = True) -> int:
    return queue(image, motion="breathing", prompt=PROMPT, edited=edited, seed=seed)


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

    take_back(clip)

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
        take_back(clip)

    assert f"`python -m isekai {verb} {shlex.quote(str(target))}`" in str(refused.value)
    assert _names(image.parent) == held


@pytest.mark.spec("ui:video:take-back-refuses-a-made-or-paid-video")
def test_take_back_refuses_a_record_it_cannot_read_naming_the_discard(
    tmp_path: Path,
) -> None:
    image, clip = _queued(tmp_path, "queued")
    (image.parent / "42.video-1.json").write_text("{")

    with pytest.raises(Refusal) as refused:
        take_back(clip)

    assert f"`python -m isekai discard {shlex.quote(str(clip))}`" in str(refused.value)
    assert _names(image.parent) == ["42.png", "42.video-1.json"]


@pytest.mark.spec_exempt("structural: a video already gone is refused by name")
def test_take_back_of_no_video_is_refused_naming_its_path(tmp_path: Path) -> None:
    image = _image(tmp_path)
    clip = image.parent / "42.video-1.mp4"

    with pytest.raises(Refusal) as refused:
        take_back(clip)

    assert str(refused.value).startswith(f"{clip}: is not a video's path")
    assert _names(image.parent) == ["42.png"]
