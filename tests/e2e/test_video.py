"""A made video's view in a browser: its player, its chip, `space` and reduced motion.

Chromium decodes no H.264, so no step reads a frame: the player's source and attributes
say what it was asked to do, and the chip says what was asked last.
"""

import pytest
from playwright.sync_api import Page, expect

from isekai.foundation.artifacts import VIDEO_FILE, VideoRecord, create
from isekai.foundation.run import VIDEO_CLIP, VIDEO_RECORD, video_file
from tests.e2e.conftest import FLOW, SHOWN, Served

RECORD: VideoRecord = {
    "schema": VIDEO_FILE.schema,
    "recipe": "loop-wan",
    "recipe_digest": "0" * 64,
    "source": "7.png",
    "source_sha256": "0" * 64,
    "size": [416, 608],
    "prompt": "she breathes",
    "motion": "breathing",
    "edited": False,
    "seed": 1,
    "outcome": "made",
    "at": "2026-12-16T09:12:00Z",
}


@pytest.mark.spec("ui:videos:a-made-video-plays")
@pytest.mark.spec("ui:videos:space-pauses-and-plays")
@pytest.mark.spec("ui:videos:reduced-motion-opens-paused")
def test_a_made_video_plays_on_its_view(page: Page, served: Served) -> None:
    group = served.shown.directory(FLOW, "outputs", "001")
    record = video_file(group, 7, 1, VIDEO_RECORD)
    clip = video_file(group, 7, 1, VIDEO_CLIP)
    render = f"/api/c/{SHOWN}/renders/{served.shown.digest}/{FLOW}/v1/7"
    try:
        create(record, VIDEO_FILE, RECORD)
        clip.write_bytes(b"clip")
        page.goto(
            f"{served.url}/c/{SHOWN}/renders/{served.shown.digest}/{FLOW}/v1/7/video/1"
        )
        player = page.locator("video")
        chip = page.locator("[data-chip]")
        expect(player).to_have_attribute("src", f"{render}/videos/1/clip")
        expect(player).to_have_attribute("poster", f"{render}/image")
        expect(player).to_have_js_property("muted", True)
        expect(player).to_have_js_property("loop", True)
        expect(player).to_have_js_property("autoplay", True)
        expect(chip).to_have_text("playing")

        page.keyboard.press("Space")
        expect(chip).to_have_text("paused")
        page.keyboard.press("Space")
        expect(chip).to_have_text("playing")

        # A click on the clip flips it, and the focused chip keeps `space` to itself.
        player.click()
        expect(chip).to_have_text("paused")
        chip.click()
        expect(chip).to_have_text("playing")
        expect(chip).to_be_focused()
        page.keyboard.press("Space")
        expect(chip).to_have_text("paused")

        page.emulate_media(reduced_motion="reduce")
        page.reload()
        expect(chip).to_have_text("paused")
        expect(player).to_have_js_property("autoplay", False)
        expect(player).to_have_js_property("paused", True)
    finally:
        clip.unlink(missing_ok=True)
        record.unlink(missing_ok=True)
