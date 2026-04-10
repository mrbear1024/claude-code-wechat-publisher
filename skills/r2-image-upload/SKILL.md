# R2 图片上传

将本地图片上传到 Cloudflare R2，返回 CDN URL 用于文章引用。

## 触发条件

1. **手动触发**：用户使用 `/r2-upload` 命令
2. **自动触发**：在创建或编辑 Markdown 文章时，需要插入图片

## 首次使用

### 1. 安装依赖（只需一次）

```bash
cd ~/.claude/skills/r2-image-upload/scripts && npm install
```

### 2. 配置凭证

复制并编辑配置文件：

```bash
cp ~/.claude/skills/r2-image-upload/config/.env.example \
   ~/.claude/skills/r2-image-upload/config/.env
```

填写 R2 凭证（在 Cloudflare Dashboard > R2 > Manage R2 API Tokens 中获取）。

## 上传脚本

```bash
node ~/.claude/skills/r2-image-upload/scripts/upload.mjs <图片路径> [article-slug] [自定义文件名]
```

- `article-slug`：文章的英文短横线标识，作为 R2 key 前缀
- `自定义文件名`：可选，默认用原文件名

输出上传后的公共 URL，例如：
`https://your-cdn.example.com/my-article/cover.png`

## 工作流程

### 手动模式 (/r2-upload)

用户可能提供：
- 一个或多个图片文件路径
- 一个目录路径（上传目录内所有图片）
- 一个 Markdown 文件路径（扫描并上传其中引用的本地图片）

**步骤：**

1. 确认要上传的图片文件
2. 确认 article-slug（从文件名或文章标题推导）
3. 检查依赖是否已安装（`~/.claude/skills/r2-image-upload/scripts/node_modules` 是否存在），未安装则先安装
4. 逐个上传图片，收集返回的 URL
5. 如果提供了 Markdown 文件，自动将本地图片路径替换为 R2 URL

### 自动模式（写文章时）

当创建或编辑 Markdown 文章且需要插入图片时：

1. 先将图片文件上传到 R2
2. 在 Markdown 中直接使用 R2 URL

### Article Slug 生成规则

- 从文章标题或文件名生成英文 slug
- 全小写，空格和特殊字符替换为短横线
- 中文标题翻译为英文后再转 slug

### 扫描 Markdown 中的本地图片

识别以下模式并替换：

```
![alt](./images/xxx.png)           → 上传后替换
![alt](images/xxx.png)             → 上传后替换
![alt](../illustrations/xxx.png)   → 上传后替换
![alt](/Users/.../xxx.png)         → 上传后替换
```

不替换已经是 HTTP URL 的图片引用。

## 支持格式

jpg, jpeg, png, gif, webp, svg, avif
