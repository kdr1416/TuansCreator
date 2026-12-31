import shutil
import tempfile
import unittest
from pathlib import Path

from tools.render_scenes import CHROMIUM_ARGS, render_scene, serve

ROOT = Path(__file__).resolve().parents[1]
SCENE = """<!doctype html><body><script src="kit.js"></script><script>
window.EDOPI_SCENE_TIMING = { durationFrames: 2 };
const clip = EDOPI.blocks.evidenceVideo({ assetId: "R04", src: "/thieu/R04.webm", naturalSize: [1080, 1920],
  crop: { x: 0, y: 0, width: 1080, height: 1920 } });
document.body.appendChild(clip);
window.__edopiSeek = (f) => clip.atFrame(f, 0);
</script></body>"""


class MissingVideoTest(unittest.TestCase):
    def test_render_stops_and_names_the_missing_video(self):
        from playwright.sync_api import sync_playwright

        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp)
            shutil.copyfile(ROOT / "brand/components/edopi-motion-kit.js", here / "kit.js")
            (here / "index.html").write_text(SCENE, encoding="utf-8")
            server, port = serve(here)
            try:
                with sync_playwright() as p:
                    browser = p.chromium.launch(args=CHROMIUM_ARGS)
                    page = browser.new_page()
                    page.goto(f"http://127.0.0.1:{port}/index.html")
                    page.evaluate("window.__edopiSeek(0)")
                    said = page.evaluate("""() => Promise.race([
                        EDOPI.mediaReady().then(() => "ready", (e) => e.message),
                        new Promise((r) => setTimeout(() => r("still waiting"), 5000))])""")
                    self.assertIn("/thieu/R04.webm", said)
                    with self.assertRaisesRegex(Exception, "/thieu/R04.webm"):
                        render_scene(browser, f"http://127.0.0.1:{port}/index.html", 2, here / "S01.mp4", 30)
                    browser.close()
            finally:
                server.shutdown()


if __name__ == "__main__":
    unittest.main()
