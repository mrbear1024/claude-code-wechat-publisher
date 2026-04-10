#!/usr/bin/env python3
"""Publish HTML content to WeChat Official Account draft box.

Usage:
    python3 publish_to_wechat.py --html <file.html> --title <title> [options]

Required:
    --html          Path to HTML file
    --title         Article title (max 32 chars)

Optional:
    --author        Author name (max 16 chars)
    --digest        Article summary (max 128 chars, auto-extracted if omitted)
    --thumb         Path to cover image (JPG, max 64KB for thumb type; or larger for image type)
    --source-url    "Read original" link URL
    --appid         WeChat AppID (or set WECHAT_APPID env var)
    --appsecret     WeChat AppSecret (or set WECHAT_APPSECRET env var)
    --token         Reuse an existing access_token (skip auth)
    --open-comment  Enable comments (0=off, 1=on, default 0)

Output:
    JSON with media_id of created draft on success.
"""

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path


BASE_URL = "https://api.weixin.qq.com/cgi-bin"


def load_dotenv():
    """Load .env file from skill root directory (~/.claude/skills/wechat-publisher/)."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    skill_root = os.path.dirname(script_dir)  # scripts/ -> skill root
    for base in [skill_root, os.getcwd()]:
        env_path = os.path.join(base, ".env")
        if os.path.isfile(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, _, value = line.partition("=")
                        key = key.strip()
                        value = value.strip().strip("'\"")
                        if key and key not in os.environ:
                            os.environ[key] = value
            return


def api_get(path, params=None):
    url = f"{BASE_URL}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errcode") and data["errcode"] != 0:
        raise RuntimeError(f"WeChat API error: {data}")
    return data


def api_post_json(path, params, body):
    url = f"{BASE_URL}/{path}?" + urllib.parse.urlencode(params)
    payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errcode") and data["errcode"] != 0:
        raise RuntimeError(f"WeChat API error: {data}")
    return data


def api_upload_media(path, params, filepath, field_name="media"):
    """Upload a file using multipart/form-data (stdlib only)."""
    boundary = "----WeChatPublisherBoundary"
    filename = os.path.basename(filepath)

    with open(filepath, "rb") as f:
        file_data = f.read()

    # Guess content type
    ext = Path(filepath).suffix.lower()
    content_types = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".gif": "image/gif",
        ".bmp": "image/bmp",
    }
    ct = content_types.get(ext, "application/octet-stream")

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
        f"Content-Type: {ct}\r\n\r\n"
    ).encode("utf-8") + file_data + f"\r\n--{boundary}--\r\n".encode("utf-8")

    url = f"{BASE_URL}/{path}?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")

    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errcode") and data["errcode"] != 0:
        raise RuntimeError(f"WeChat API error: {data}")
    return data


def get_access_token(appid, appsecret):
    """Get access token from WeChat API."""
    print(f"[AUTH] Getting access token for appid={appid[:6]}...", file=sys.stderr)
    data = api_get("token", {
        "grant_type": "client_credential",
        "appid": appid,
        "secret": appsecret,
    })
    token = data["access_token"]
    print(f"[AUTH] Got access token (expires in {data.get('expires_in', '?')}s)", file=sys.stderr)
    return token


def upload_thumb(token, image_path):
    """Upload cover image as permanent material, return media_id."""
    fsize = os.path.getsize(image_path)
    ext = Path(image_path).suffix.lower()

    # Decide type: if <= 64KB and jpg, use thumb; otherwise use image
    if fsize <= 64 * 1024 and ext in (".jpg", ".jpeg"):
        mat_type = "thumb"
    else:
        mat_type = "image"

    print(f"[UPLOAD] Uploading cover image as {mat_type}: {image_path} ({fsize} bytes)", file=sys.stderr)
    data = api_upload_media("material/add_material", {
        "access_token": token,
        "type": mat_type,
    }, image_path)
    media_id = data["media_id"]
    print(f"[UPLOAD] Cover media_id: {media_id}", file=sys.stderr)
    return media_id


def upload_inline_image(token, image_path):
    """Upload an inline image for article content, return WeChat URL."""
    print(f"[UPLOAD] Uploading inline image: {image_path}", file=sys.stderr)
    data = api_upload_media("media/uploadimg", {
        "access_token": token,
    }, image_path)
    url = data["url"]
    print(f"[UPLOAD] Inline image URL: {url}", file=sys.stderr)
    return url


def download_image(img_url, tmp_dir):
    """Download an external image to temp directory, return local path."""
    try:
        req = urllib.request.Request(img_url)
        req.add_header("User-Agent", "Mozilla/5.0")
        with urllib.request.urlopen(req, timeout=30) as resp:
            content_type = resp.headers.get("Content-Type", "")
            data = resp.read()

        # Determine extension
        if "png" in content_type:
            ext = ".png"
        elif "gif" in content_type:
            ext = ".gif"
        else:
            ext = ".jpg"

        tmp_path = os.path.join(tmp_dir, f"img_{hash(img_url) & 0xFFFFFFFF:08x}{ext}")
        with open(tmp_path, "wb") as f:
            f.write(data)
        return tmp_path
    except Exception as e:
        print(f"[WARN] Failed to download image {img_url}: {e}", file=sys.stderr)
        return None


def process_html_images(token, html_content, html_dir):
    """Find all <img> tags, upload images to WeChat, replace src URLs.

    Handles:
    - Local file paths (relative to html_dir or absolute)
    - External URLs (downloads then uploads)
    - Already-WeChat URLs (mmbiz.qpic.cn) are skipped
    """
    img_pattern = re.compile(r'(<img\s[^>]*?src\s*=\s*["\'])([^"\']+)(["\'][^>]*?>)', re.IGNORECASE)

    with tempfile.TemporaryDirectory() as tmp_dir:
        def replace_img(match):
            prefix = match.group(1)
            src = match.group(2)
            suffix = match.group(3)

            # Skip WeChat-hosted images
            if "mmbiz.qpic.cn" in src:
                return match.group(0)

            # Skip data URIs
            if src.startswith("data:"):
                return match.group(0)

            local_path = None

            if src.startswith(("http://", "https://")):
                # External URL: download first
                local_path = download_image(src, tmp_dir)
            else:
                # Local file path
                if os.path.isabs(src):
                    local_path = src
                else:
                    local_path = os.path.join(html_dir, src)

            if local_path and os.path.exists(local_path):
                try:
                    wechat_url = upload_inline_image(token, local_path)
                    return f"{prefix}{wechat_url}{suffix}"
                except Exception as e:
                    print(f"[WARN] Failed to upload image {src}: {e}", file=sys.stderr)

            return match.group(0)

        return img_pattern.sub(replace_img, html_content)


def sanitize_html(html_content):
    """Light sanitization for WeChat compatibility.

    Removes class/id attributes. Keeps inline styles.
    """
    # Remove class attributes
    html_content = re.sub(r'\s+class\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re.IGNORECASE)
    # Remove id attributes
    html_content = re.sub(r'\s+id\s*=\s*["\'][^"\']*["\']', '', html_content, flags=re.IGNORECASE)
    return html_content


def create_draft(token, article):
    """Create a draft in WeChat Official Account."""
    print(f"[DRAFT] Creating draft: {article['title']}", file=sys.stderr)
    data = api_post_json("draft/add", {"access_token": token}, {
        "articles": [article]
    })
    media_id = data["media_id"]
    print(f"[DRAFT] Draft created! media_id: {media_id}", file=sys.stderr)
    return media_id


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Publish HTML to WeChat Official Account draft box")
    parser.add_argument("--html", required=True, help="Path to HTML file")
    parser.add_argument("--title", required=True, help="Article title (max 32 chars)")
    parser.add_argument("--author", default="", help="Author name (max 16 chars)")
    parser.add_argument("--digest", default="", help="Article summary (max 128 chars)")
    parser.add_argument("--thumb", default="", help="Path to cover image")
    parser.add_argument("--source-url", default="", help="Read original link URL")
    parser.add_argument("--appid", default="", help="WeChat AppID")
    parser.add_argument("--appsecret", default="", help="WeChat AppSecret")
    parser.add_argument("--token", default="", help="Reuse existing access_token")
    parser.add_argument("--open-comment", type=int, default=0, choices=[0, 1], help="Enable comments")
    args = parser.parse_args()

    # Resolve credentials
    appid = args.appid or os.environ.get("WECHAT_APPID", "")
    appsecret = args.appsecret or os.environ.get("WECHAT_APPSECRET", "")
    token = args.token or os.environ.get("WECHAT_ACCESS_TOKEN", "")

    if not token and (not appid or not appsecret):
        print("Error: Provide --appid and --appsecret (or set WECHAT_APPID/WECHAT_APPSECRET env vars), "
              "or provide --token.", file=sys.stderr)
        sys.exit(1)

    # Read HTML
    html_path = os.path.abspath(args.html)
    html_dir = os.path.dirname(html_path)
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    # Extract body content if full HTML document
    body_match = re.search(r'<body[^>]*>(.*?)</body>', html_content, re.DOTALL | re.IGNORECASE)
    if body_match:
        html_content = body_match.group(1).strip()

    # Get token
    if not token:
        token = get_access_token(appid, appsecret)

    # Upload cover image
    thumb_media_id = ""
    if args.thumb:
        thumb_media_id = upload_thumb(token, args.thumb)
    else:
        print("[WARN] No cover image provided. WeChat requires thumb_media_id for news articles.", file=sys.stderr)
        print("[WARN] The draft may fail without a cover image. Use --thumb to specify one.", file=sys.stderr)

    # Process inline images
    html_content = process_html_images(token, html_content, html_dir)

    # Sanitize HTML
    html_content = sanitize_html(html_content)

    # Build article
    article = {
        "title": args.title[:32],
        "content": html_content,
        "need_open_comment": args.open_comment,
        "only_fans_can_comment": 0,
    }
    if args.author:
        article["author"] = args.author[:16]
    if args.digest:
        article["digest"] = args.digest[:128]
    if thumb_media_id:
        article["thumb_media_id"] = thumb_media_id
    if args.source_url:
        article["content_source_url"] = args.source_url

    # Create draft
    media_id = create_draft(token, article)

    # Output result
    result = {"success": True, "media_id": media_id}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
