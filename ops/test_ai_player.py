"""Playtest the browser worker with a deterministic four-role response. Requires Playwright and Pillow."""
from io import BytesIO
from pathlib import Path
import sys
import os
import tempfile
import time
from unittest.mock import patch

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.test_ai_game import SAMPLE
from ai_game import Build, roles
from playwright.sync_api import sync_playwright


def run():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        output = Path(tmp) / "Browser game"
        team = {r: ("Ollama", "example") for r in roles(2)}
        job = Build("QA", "Make an interactive canvas", team, {}, 4096, print)
        with patch("ai_providers.complete", return_value=(SAMPLE, 4, 8)):
            job.design()
            job.finish(output)
        browser = pw.chromium.launch(channel=os.getenv("GCE_BROWSER_CHANNEL", "chrome"))
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((output / "Play.html").as_uri())
        page.get_by_text("Playing", exact=True).wait_for(timeout=10000)
        canvas = page.locator("canvas")
        def check_frame(expected_score, expected_color):
            # Inspect a composited frame. An OffscreenCanvas can discard its
            # backing buffer after presentation, even when the page is correct.
            until = time.monotonic() + 5
            while time.monotonic() < until:
                image = Image.open(BytesIO(canvas.screenshot())).convert("RGB")
                color = image.getpixel((image.width // 8, image.height // 2))
                score = page.workers[-1].evaluate("game.score")
                if score == expected_score and color == expected_color:
                    return
            raise AssertionError((score, color, errors))

        check_frame(0, (128, 225, 200))
        canvas.click(position={"x": 380, "y": 310})
        check_frame(1, (16, 23, 41))
        page.get_by_text("Pause", exact=True).click()
        page.get_by_text("Paused", exact=True).wait_for(timeout=3000)
        page.get_by_text("Restart", exact=True).click()
        page.get_by_text("Playing", exact=True).wait_for(timeout=3000)
        check_frame(0, (128, 225, 200))
        page.keyboard.down("ArrowRight")
        check_frame(0, (16, 23, 41))
        page.keyboard.up("ArrowRight")
        assert page.workers[-1].evaluate("game.x") > 100
        assert not errors, errors
        browser.close()
        print("Browser play, pointer input, pause and restart passed")


if __name__ == "__main__":
    run()
