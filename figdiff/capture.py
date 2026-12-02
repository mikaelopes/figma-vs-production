"""Screenshot the live page at the same width as the design frame."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

# Freeze things that make screenshots flaky: animations, transitions, the blinking caret.
STABILIZE_CSS = """
*, *::before, *::after { animation: none !important; transition: none !important; caret-color: transparent !important; }
"""


def screenshot(url: str, out: Path, width: int, height: int | None = None, hide: list[str] | None = None) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height or 900}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle")
        page.add_style_tag(content=STABILIZE_CSS)
        for selector in hide or []:  # dynamic content (dates, carousels, chat widgets)
            page.add_style_tag(content=f"{selector} {{ visibility: hidden !important; }}")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(out), full_page=height is None)
        browser.close()
    return out
