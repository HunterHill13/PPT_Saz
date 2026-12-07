#!/usr/bin/env python3
"""
High-DPI Transparent Diagram Renderer (PPT_Saz v8.0)
Renders HTML/CSS/SVG diagrams to transparent 2.5x (~300 DPI) PNGs using Playwright,
injecting bundled Yekan Bakh @font-face rules automatically so Persian/BiDi diagrams
render identically across any machine.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

from playwright.sync_api import sync_playwright

SKILL_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FONT_DIR = SKILL_ROOT / "assets" / "fonts"


def build_font_face_css(font_dir: Path = DEFAULT_FONT_DIR) -> str:
    """Builds @font-face declarations pointing to bundled YekanBakh-*.ttf files."""
    weights = [
        ("YekanBakh-Thin.ttf", 100),
        ("YekanBakh-Light.ttf", 300),
        ("YekanBakh-Regular.ttf", 400),
        ("YekanBakh-SemiBold.ttf", 600),
        ("YekanBakh-Bold.ttf", 700),
        ("YekanBakh-ExtraBold.ttf", 800),
        ("YekanBakh-Black.ttf", 900),
    ]
    rules: List[str] = []
    for fname, weight in weights:
        fpath = font_dir / fname
        if fpath.exists():
            uri = fpath.as_uri()
            rules.append(
                f"@font-face {{ font-family: 'Yekan Bakh'; src: url('{uri}') format('truetype'); font-weight: {weight}; font-style: normal; }}"
            )
    if not rules:
        rules.append("@font-face { font-family: 'Yekan Bakh'; src: local('Yekan Bakh'); }")
    return "\n".join(rules)


def render_html_diagram(
    html_body: str,
    out_png_path: str | Path,
    width: int = 1100,
    height: int = 560,
    extra_css: str = "",
    scale: float = 2.5,
    font_dir: Path = DEFAULT_FONT_DIR,
) -> Path:
    """Renders a single HTML fragment to a transparent high-DPI PNG."""
    out_p = Path(out_png_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    font_css = build_font_face_css(font_dir)

    full_html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<style>
{font_css}
* {{ box-sizing: border-box; font-family: 'Yekan Bakh', Tahoma, sans-serif; }}
html, body {{
  margin: 0; padding: 0;
  width: {width}px; height: {height}px;
  background: transparent;
  overflow: hidden;
}}
{extra_css}
</style>
</head>
<body>
{html_body}
</body>
</html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height},
            device_scale_factor=scale,
        )
        page.set_content(full_html, wait_until="load")
        page.wait_for_timeout(150)
        page.screenshot(path=str(out_p), omit_background=True)
        browser.close()

    return out_p


def render_diagrams_batch(specs: List[Dict], font_dir: Path = DEFAULT_FONT_DIR) -> List[Path]:
    """Batch-renders a list of {out_path, html_body, width?, height?, extra_css?} in one browser session."""
    font_css = build_font_face_css(font_dir)
    outputs: List[Path] = []
    if not specs:
        return outputs

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for item in specs:
            w = int(item.get("width", 1100))
            h = int(item.get("height", 560))
            scale = float(item.get("scale", 2.5))
            extra_css = item.get("extra_css", "")
            out_p = Path(item["out_path"])
            out_p.parent.mkdir(parents=True, exist_ok=True)

            full_html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<style>
{font_css}
* {{ box-sizing: border-box; font-family: 'Yekan Bakh', Tahoma, sans-serif; }}
html, body {{
  margin: 0; padding: 0;
  width: {w}px; height: {h}px;
  background: transparent;
  overflow: hidden;
}}
{extra_css}
</style>
</head>
<body>
{item["html_body"]}
</body>
</html>"""
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=scale)
            page.set_content(full_html, wait_until="load")
            page.wait_for_timeout(120)
            page.screenshot(path=str(out_p), omit_background=True)
            page.close()
            outputs.append(out_p)
        browser.close()
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Render HTML diagrams to 2.5x transparent PNGs with bundled Yekan Bakh")
    parser.add_argument("spec_json", help="JSON file containing a list of diagram specs")
    args = parser.parse_args()

    specs = json.loads(Path(args.spec_json).read_text(encoding="utf-8"))
    out_files = render_diagrams_batch(specs)
    print(f"Rendered {len(out_files)} diagram(s) successfully.")


if __name__ == "__main__":
    main()
