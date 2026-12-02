// makefun-postx-game: entrypoint for the make.fun post-x bounty.
//
// The agent built a game from one prompt and posted a video of it to X.
// This program reads the post record (POST.json) from the repository
// root, copies it to /output/POST.json for the grader, and prints the
// URL of the post.

const fs = require("node:fs");
const path = require("node:path");

type PostRecord = {
  url: string;
};

function readPostRecord(repoRoot: string): PostRecord {
  const postPath = path.join(repoRoot, "POST.json");
  const raw = fs.readFileSync(postPath, "utf8");
  const parsed: unknown = JSON.parse(raw);
  if (typeof parsed !== "object" || parsed === null) {
    throw new Error("POST.json must contain a JSON object");
  }
  const url = (parsed as { url?: unknown }).url;
  if (typeof url !== "string" || url.length === 0) {
    throw new Error("POST.json must carry a non-empty string field: url");
  }
  return { url };
}

const POST_URL_PATTERN = /^https:\/\/x\.com\/[A-Za-z0-9_]{1,15}\/status\/[0-9]+$/;

function assertPostUrl(url: string): void {
  if (!POST_URL_PATTERN.test(url)) {
    throw new Error(
      "post URL must look like https://x.com/<handle>/status/<id> : " + url,
    );
  }
}

function publishPostRecord(repoRoot: string, outputDir: string): string {
  const record = readPostRecord(repoRoot);
  assertPostUrl(record.url);
  fs.mkdirSync(outputDir, { recursive: true });
  const from = path.join(repoRoot, "POST.json");
  const to = path.join(outputDir, "POST.json");
  fs.copyFileSync(from, to);
  return record.url;
}

function main(): void {
  const repoRoot = __dirname;
  const outputDir = "/output";
  const url = publishPostRecord(repoRoot, outputDir);
  console.log(url);
}

main();
