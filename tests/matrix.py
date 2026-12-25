"""Where does the highlight survive in a browser? python tests/matrix.py <chromium executable>"""

import functools
import http.server
import io
import sys
import threading
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def main():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        page = p.chromium.launch(executable_path=sys.argv[1]).new_page(viewport={"width": 640, "height": 700}, device_scale_factor=2)
        page.goto(f"http://127.0.0.1:{server.server_port}/tests/matrix.html")
        page.wait_for_function("document.title=='ready'")
        page.screenshot(path=ROOT / "build/matrix.png")
        for id in page.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)"):
            image = Image.open(io.BytesIO(page.locator(f"#{id}").screenshot())).convert("RGB")
            pixels = list(image.get_flattened_data())
            colour = sum(max(c) - min(c) > 40 and max(c) > 200 for c in pixels)
            black = sum(max(c) < 40 for c in pixels)
            print(f"{id:20} coloured {colour:6}  black {black:6}")
    server.shutdown()


if __name__ == "__main__":
    main()
