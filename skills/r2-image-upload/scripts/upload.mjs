#!/usr/bin/env node
// Upload files to Cloudflare R2 via S3-compatible API
import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";
import { readFileSync, existsSync } from "fs";
import { basename, extname, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));

function loadEnv(path) {
  if (!existsSync(path)) return {};
  const env = {};
  for (const line of readFileSync(path, "utf-8").split("\n")) {
    const t = line.trim();
    if (!t || t.startsWith("#")) continue;
    const eq = t.indexOf("=");
    if (eq === -1) continue;
    env[t.slice(0, eq).trim()] = t.slice(eq + 1).trim();
  }
  return env;
}

// Load config: skill config takes precedence over workspace .env
const configEnv = loadEnv(resolve(__dirname, "../config/.env"));
const workspaceEnv = loadEnv(resolve(process.cwd(), ".env"));
const env = { ...workspaceEnv, ...configEnv };

const args = process.argv.slice(2);
if (args.length < 1) {
  console.error(
    "Usage: node upload.mjs <file-path> [key-prefix] [custom-filename]"
  );
  console.error("  file-path:       Path to the image file");
  console.error(
    '  key-prefix:      R2 key prefix / article slug (default: "articles")'
  );
  console.error(
    "  custom-filename: Custom filename (default: original filename)"
  );
  process.exit(1);
}

const filePath = resolve(args[0]);
const keyPrefix = args[1] || "articles";
const customName = args[2];

if (!existsSync(filePath)) {
  console.error(`File not found: ${filePath}`);
  process.exit(1);
}

const accountId = env.R2_ACCOUNT_ID;
const accessKeyId = env.R2_ACCESS_KEY_ID;
const secretAccessKey = env.R2_SECRET_ACCESS_KEY;
const bucket = env.R2_BUCKET || "article-images";
const publicUrl = (
  env.R2_PUBLIC_URL || "https://your-cdn-domain.example.com"
).replace(/\/$/, "");

if (!accountId || !accessKeyId || !secretAccessKey) {
  console.error("Missing R2 credentials.");
  console.error(
    "Set R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY in:"
  );
  console.error(`  ${resolve(__dirname, "../config/.env")}`);
  process.exit(1);
}

const r2 = new S3Client({
  region: "auto",
  endpoint: `https://${accountId}.r2.cloudflarestorage.com`,
  credentials: { accessKeyId, secretAccessKey },
});

const ext = extname(filePath).toLowerCase();
const contentTypes = {
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".png": "image/png",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".svg": "image/svg+xml",
  ".avif": "image/avif",
};
const contentType = contentTypes[ext] || "application/octet-stream";

const fileName = customName || basename(filePath);
const key = `${keyPrefix}/${fileName}`;
const fileBuffer = readFileSync(filePath);

try {
  await r2.send(
    new PutObjectCommand({
      Bucket: bucket,
      Key: key,
      Body: fileBuffer,
      ContentType: contentType,
    })
  );
  console.log(`${publicUrl}/${key}`);
} catch (err) {
  console.error(`Upload failed: ${err.message}`);
  process.exit(1);
}
