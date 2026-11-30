# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.55.0"]
# ///
"""Render images/banner.src.html to images/banner.png (1280 x 400) and images/cta.src.html to images/cta.png (1280 x 200).

uv run tools/banner.py
"""
import pathlib

from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, height in (("banner", 400), ("cta", 200)):
        page = b.new_page(viewport={"width": 1280, "height": height}, device_scale_factor=1)
        page.goto((root / "images" / f"{name}.src.html").as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        page.locator("#banner").screenshot(path=str(root / "images" / f"{name}.png"))
        print(f"wrote images/{name}.png")
    b.close()
