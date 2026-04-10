# WeChat Publisher

Publish HTML content to WeChat Official Account draft box.

## Prerequisites

Copy and edit `.env` in the skill root directory (`~/.claude/skills/wechat-publisher/.env`):

```bash
cp ~/.claude/skills/wechat-publisher/.env.example ~/.claude/skills/wechat-publisher/.env
```

Fill in your WeChat AppID and AppSecret.

The user's server IP must be whitelisted in WeChat Platform > Development > Basic Configuration.

## Workflow

### 1. Prepare HTML content

If the user provides a Markdown file or raw text, convert it to HTML first. If the user provides an HTML file, use it directly.

For full HTML documents (`<html><body>...</body></html>`), the script auto-extracts `<body>` content.

### 2. Prepare cover image

WeChat requires `thumb_media_id` for news articles. Ask the user for a cover image if not provided. Supported: JPG (<=64KB for thumb, <=10MB for image type), PNG, BMP, GIF.

### 3. Run the publish script

```bash
python3 scripts/publish_to_wechat.py \
  --html <path/to/article.html> \
  --title "文章标题" \
  --author "作者" \
  --digest "摘要" \
  --thumb <path/to/cover.jpg>
```

The script handles:
- Authentication (get access_token)
- Cover image upload (permanent material)
- Inline image detection, download, upload, and URL replacement
- HTML sanitization (strip class/id attributes)
- Draft creation via API

### 4. Verify result

On success, the script outputs JSON: `{"success": true, "media_id": "..."}`.
The user can then preview and publish from the WeChat Official Account backend.

## Script options

| Flag | Description |
|------|-------------|
| `--html` | Path to HTML file (required) |
| `--title` | Article title, max 32 chars (required) |
| `--author` | Author name, max 16 chars |
| `--digest` | Summary, max 128 chars (auto-extracted if omitted) |
| `--thumb` | Cover image path |
| `--source-url` | "Read original" link |
| `--appid` | WeChat AppID (overrides env var) |
| `--appsecret` | WeChat AppSecret (overrides env var) |
| `--token` | Reuse existing access_token |
| `--open-comment` | 0=off, 1=on |

## Image handling

- Local images (relative/absolute paths in `<img src>`) are auto-uploaded
- External URLs are downloaded then uploaded to WeChat
- Images already on `mmbiz.qpic.cn` are skipped
- Inline images: JPG/PNG only, max 1MB each
- Data URIs are skipped

## Common errors

- **40164 / IP not in whitelist**: Add server IP to WeChat Platform whitelist
- **40001 / invalid credential**: Check AppSecret, or token expired
- **40013 / invalid appid**: Verify AppID
- **No cover image**: WeChat requires `thumb_media_id` for news-type articles
