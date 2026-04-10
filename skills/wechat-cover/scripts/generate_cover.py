#!/usr/bin/env python3
"""Generate WeChat article cover image via HTML + Playwright screenshot.

Usage:
    python3 generate_cover.py --title "大标题" --subtitle "小标题" --output cover.jpg
    python3 generate_cover.py --title "大标题" --output cover.jpg

Style: black background, left-to-right gradient text (coral red → purple blue),
       bold centered text, 1600x640px.
"""

import argparse
import os
import sys
import tempfile

WIDTH = 1600
HEIGHT = 640


def build_html(title, subtitle=None):
    """Build HTML for cover image."""
    # Auto-scale: fewer chars → bigger font
    title_len = len(title)
    if title_len <= 4:
        title_size = 180
    elif title_len <= 6:
        title_size = 150
    elif title_len <= 8:
        title_size = 130
    elif title_len <= 10:
        title_size = 110
    elif title_len <= 14:
        title_size = 90
    else:
        title_size = 72

    subtitle_size = int(title_size * 0.42)
    gap = int(title_size * 0.35)

    subtitle_html = ""
    if subtitle:
        subtitle_html = f'<div class="subtitle">{subtitle}</div>'

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    width: {WIDTH}px;
    height: {HEIGHT}px;
    background: #000;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    font-family: "PingFang SC", "Heiti SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    overflow: hidden;
  }}
  .title {{
    font-size: {title_size}px;
    font-weight: 900;
    background: linear-gradient(90deg, #F0586C, #D64D8A, #6B5CE7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    line-height: 1.2;
    padding: 0 60px;
  }}
  .subtitle {{
    font-size: {subtitle_size}px;
    font-weight: 700;
    background: linear-gradient(90deg, #F0586C, #D64D8A, #6B5CE7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    text-align: center;
    margin-top: {gap}px;
    line-height: 1.2;
    padding: 0 60px;
  }}
</style>
</head>
<body>
  <div class="title">{title}</div>
  {subtitle_html}
</body>
</html>"""


def generate_cover(title, subtitle=None, output_path="cover.jpg"):
    """Generate cover image by rendering HTML and taking a screenshot."""
    from playwright.sync_api import sync_playwright

    html_content = build_html(title, subtitle)

    with tempfile.NamedTemporaryFile(suffix=".html", mode="w", encoding="utf-8", delete=False) as f:
        f.write(html_content)
        html_path = f.name

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
            page.goto(f"file://{html_path}")
            page.wait_for_load_state("networkidle")

            screenshot_opts = {"path": output_path, "clip": {"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT}}
            if output_path.lower().endswith(".jpg") or output_path.lower().endswith(".jpeg"):
                screenshot_opts["type"] = "jpeg"
                screenshot_opts["quality"] = 95
            else:
                screenshot_opts["type"] = "png"

            page.screenshot(**screenshot_opts)
            browser.close()
    finally:
        os.unlink(html_path)

    print(f"Cover image saved: {output_path} ({WIDTH}x{HEIGHT})", file=sys.stderr)
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Generate WeChat article cover image")
    parser.add_argument("--title", required=True, help="Main title text")
    parser.add_argument("--subtitle", default="", help="Subtitle text")
    parser.add_argument("--output", default="cover.jpg", help="Output file path (default: cover.jpg)")
    args = parser.parse_args()

    generate_cover(args.title, args.subtitle or None, args.output)


if __name__ == "__main__":
    main()
