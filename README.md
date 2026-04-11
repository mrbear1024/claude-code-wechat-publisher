# Claude Code WeChat Publisher

用 Claude Code 实现 Markdown 文章自动排版、图片托管、封面生成、一键发布到微信公众号草稿箱。

## 效果图

![工作流](docs/workflow.svg)

## 功能

- **Markdown 排版** — 通过 [doocs/md](https://github.com/doocs/md) MCP 服务器将 Markdown 渲染为微信兼容的 HTML
- **图片托管** — 将本地图片上传到 Cloudflare R2 CDN，替换文章中的本地路径
- **封面生成** — 自动生成 1600×640px 公众号封面图（黑底渐变文字）
- **一键发布** — 通过微信公众号 API 将文章发布到草稿箱

## 项目结构

```
claude-code-wechat-publisher/
├── skills/
│   ├── r2-image-upload/        # 图片上传到 Cloudflare R2
│   │   ├── SKILL.md
│   │   ├── config/
│   │   │   └── .env.example
│   │   └── scripts/
│   │       ├── package.json
│   │       └── upload.mjs
│   │
│   ├── wechat-publisher/       # 发布到微信公众号草稿箱
│   │   ├── SKILL.md
│   │   ├── .env.example
│   │   └── scripts/
│   │       └── publish_to_wechat.py
│   │
│   └── wechat-cover/           # 生成公众号封面图
│       ├── SKILL.md
│       └── scripts/
│           └── generate_cover.py
│
├── docs/
│   └── tutorial.md             # 完整配置教程
├── README.md
└── LICENSE
```

## 快速开始

### 前置条件

- [Claude Code](https://claude.com/claude-code) CLI
- Node.js ≥ 18
- Python ≥ 3.9
- pnpm（用于 doocs-md）

### 1. 安装 Skills

将 `skills/` 下的三个目录复制到 `~/.claude/skills/`：

```bash
cp -r skills/* ~/.claude/skills/
```

### 2. 配置 doocs-md MCP 服务器

```bash
# 克隆 doocs/md
git clone https://github.com/doocs/md.git ~/tools/doocs-md
cd ~/tools/doocs-md && pnpm install

# 注册为 Claude Code MCP 服务器
claude mcp add doocs-md \
  npx --prefix ~/tools/doocs-md/packages/mcp-server \
  tsx ~/tools/doocs-md/packages/mcp-server/src/index.ts
```

### 3. 配置凭证

**Cloudflare R2：**

```bash
cp ~/.claude/skills/r2-image-upload/config/.env.example \
   ~/.claude/skills/r2-image-upload/config/.env
# 编辑 .env，填入 R2 凭证
```

**微信公众号：**

```bash
cp ~/.claude/skills/wechat-publisher/.env.example \
   ~/.claude/skills/wechat-publisher/.env
# 编辑 .env，填入 AppID 和 AppSecret
```

### 4. 安装依赖

```bash
# R2 上传脚本依赖
cd ~/.claude/skills/r2-image-upload/scripts && npm install

# 封面图生成依赖
pip install playwright
python3 -m playwright install chromium
```

### 5. 使用

在 Claude Code 中直接说：

```
把 my-article.md 排版后发布到微信公众号草稿箱
```

Claude Code 会自动完成：图片上传 → Markdown 渲染 → 样式内联 → 封面生成 → 发布草稿。

## 各组件详情

### doocs-md MCP 服务器

提供 `render_markdown`、`list_themes`、`get_renderer_options` 三个工具。支持 3 个主题（经典/优雅/简洁）和 3 种字体（无衬线/衬线/等宽）。

可在 `~/tools/doocs-md/packages/shared/src/configs/style.ts` 中修改默认主题、字体、主题色。

### R2 Image Upload

通过 S3 兼容 API 上传图片到 Cloudflare R2，返回公开 CDN URL。

```bash
node upload.mjs <图片路径> [article-slug] [自定义文件名]
# 输出: https://your-cdn.example.com/article-slug/image.png
```

### WeChat Publisher

纯 Python 标准库实现，无额外依赖。自动处理：
- 封面图上传（永久素材）
- 文章内图片下载 + 上传到微信图床 + URL 替换
- HTML 清理（移除 class/id，保留 inline style）
- 草稿创建

### WeChat Cover

基于 Playwright 的封面图生成器，HTML + CSS 渲染后截图：

```bash
python3 generate_cover.py --title "标题" --subtitle "副标题" --output cover.jpg
```

## 注意事项

- 微信公众号编辑器会剥离 `<style>` 标签和 `class` 属性，所有样式必须内联到 `style="..."` 中
- 微信内联图片限制：JPG/PNG，单张不超过 1MB
- 微信 API 需要将服务器 IP 加入公众平台白名单
- `access_token` 有效期 2 小时，脚本每次运行自动获取

## License

MIT
