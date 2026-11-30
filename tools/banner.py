# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.55.0"]
# ///
"""Render images/banner.src.html to images/banner.png (1280 x 400).

uv run tools/banner.py
"""
import pathlib

from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parent.parent
src = root / "images" / "banner.src.html"
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1280, "height": 400}, device_scale_factor=1)
    page.goto(src.as_uri(), wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.locator("#banner").screenshot(path=str(root / "images" / "banner.png"))
    b.close()
print("wrote images/banner.png")
