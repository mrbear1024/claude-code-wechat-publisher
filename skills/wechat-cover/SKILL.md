# WeChat Cover Generator

Generate article cover images: black background, gradient text (coral red → purple blue), 1600x640px.

## Dependencies

```bash
pip install playwright
python3 -m playwright install chromium
```

## Usage

```bash
python3 scripts/generate_cover.py \
  --title "大标题" \
  --subtitle "小标题" \
  --output cover.jpg
```

## Parameters

| Flag | Description |
|------|-------------|
| `--title` | Main title text (required) |
| `--subtitle` | Subtitle text (optional) |
| `--output` | Output path, default `cover.jpg`. Supports `.jpg` and `.png` |

## Design rules

- Canvas: 1600x640px, black background
- Gradient: left coral red (#F0586C) → right purple blue (#6B5CE7)
- Title font size auto-scales to fit canvas (max 180px, min 72px)
- Subtitle font size ≤ 42% of title size
- Both lines centered horizontally and vertically
- Font: PingFang SC / Heiti SC / Hiragino Sans GB
- Implementation: HTML + CSS rendered via Playwright headless Chromium
