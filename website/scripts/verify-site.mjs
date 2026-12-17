import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const websiteDir = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const repoDir = path.resolve(websiteDir, "..");
const distDir = path.join(websiteDir, "dist");
const ssrDir = path.join(websiteDir, ".ssr");

const errors = [];
let checkedAssets = 0;
let checkedJsonSnippets = 0;
let checkedUpSnippets = 0;

function fail(msg) {
  errors.push(msg);
  console.error(`[verify] FAIL: ${msg}`);
}

function findRealUpxBinary() {
  const candidates = [
    process.env.UPX_RUNTIME_BIN,
    path.join(os.homedir(), ".local/bin/upx"),
    "/usr/local/bin/upx",
  ].filter(Boolean);

  try {
    const onPath = execFileSync("which", ["upx"], { encoding: "utf8" }).trim();
    if (onPath) candidates.push(onPath);
  } catch {}

  for (const bin of candidates) {
    try {
      fs.accessSync(bin, fs.constants.X_OK);
      const help = execFileSync(bin, ["--help"], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
      if (help.includes("sandbox") || help.includes("check")) {
        return bin;
      }
    } catch {}
  }
  return null;
}

function walkFiles(dir, extFilter) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      out.push(...walkFiles(full, extFilter));
    } else if (!extFilter || extFilter(full)) {
      out.push(full);
    }
  }
  return out;
}

function extractMarkdownFences(mdText) {
  const blocks = [];
  const re = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
  let m;
  while ((m = re.exec(mdText)) !== null) {
    blocks.push({ lang: (m[1] || "").toLowerCase(), code: m[2] });
  }
  return blocks;
}

function verifyDistAssets() {
  if (!fs.existsSync(distDir)) {
    fail("dist/ directory does not exist. Run `npm run build` first.");
    return;
  }

  // 1. Verify zero unresolved @import directives in built CSS
  const cssFiles = walkFiles(distDir, (f) => f.endsWith(".css"));
  if (cssFiles.length === 0) {
    fail("No built CSS files found in dist/");
  }
  for (const cssFile of cssFiles) {
    const css = fs.readFileSync(cssFile, "utf8");
    const imports = css.match(/@import\s+[^;]+;/g) || [];
    for (const imp of imports) {
      fail(`Unresolved CSS @import in ${path.relative(websiteDir, cssFile)}: ${imp}`);
    }
  }

  // 2. Verify every local asset reference in every prerendered HTML exists in dist/
  const htmlFiles = walkFiles(distDir, (f) => f.endsWith(".html"));
  if (htmlFiles.length === 0) {
    fail("No built HTML files found in dist/");
  }

  const assetRe = /\b(?:src|href)="(\/(?!\/)[^"#?]+)(?:[?#][^"]*)?"/g;
  for (const htmlFile of htmlFiles) {
    const html = fs.readFileSync(htmlFile, "utf8");
    let m;
    while ((m = assetRe.exec(html)) !== null) {
      const refPath = m[1];
      // Route links like /downloads, /docs/quick-start, /playground resolve to <path>/index.html
      const directFile = path.join(distDir, refPath);
      const indexFile = path.join(distDir, refPath, "index.html");
      const exists =
        (fs.existsSync(directFile) && fs.statSync(directFile).isFile()) ||
        (fs.existsSync(indexFile) && fs.statSync(indexFile).isFile());
      checkedAssets++;
      if (!exists) {
        fail(`Broken local reference "${refPath}" in ${path.relative(websiteDir, htmlFile)}`);
      }
    }

    // Verify no malformed closing </span> right after </button> inside .code-actions
    if (html.includes('class="code-actions"') && html.includes("</button></span>")) {
      fail(`Malformed JSX closing tag in CodeBlock output (${path.relative(websiteDir, htmlFile)})`);
    }

    // Verify zero double-escaped HTML entities (e.g. &amp;amp;, &amp;lt;, &amp;gt;, &amp;rarr;)
    const dblEntRe = /&amp;(?:amp|lt|gt|quot|apos|nbsp|mdash|ndash|middot|copy|rarr|larr|uarr|darr|times|bull|hellip|#x?[0-9a-fA-F]+);/g;
    const dblHits = html.match(dblEntRe);
    if (dblHits && dblHits.length > 0) {
      fail(`Double-escaped HTML entity ${dblHits[0]} in ${path.relative(websiteDir, htmlFile)} (${dblHits.length} hit(s))`);
    }
  }
}

async function verifyPrerenderRoutesAndSnippets() {
  const ssrEntry = path.join(ssrDir, "ssr.js");
  const docsModPath = path.join(ssrDir, "data", "docs.js");
  if (!fs.existsSync(ssrEntry) || !fs.existsSync(docsModPath)) {
    fail(".ssr/ output missing. Run `npm run build` first.");
    return;
  }

  const ssrMod = await import(pathToFileURL(ssrEntry).href);
  const docsMod = await import(pathToFileURL(docsModPath).href);

  // Verify every SSR route has a prerendered HTML file in dist/
  const routes = ssrMod.getPrerenderRoutes();
  for (const r of routes) {
    const htmlPath =
      r.path === "/"
        ? path.join(distDir, "index.html")
        : path.join(distDir, r.path.replace(/^\/+/, ""), "index.html");
    if (!fs.existsSync(htmlPath)) {
      fail(`Missing prerendered HTML for route ${r.path}`);
    }
  }

  const upSnippets = [];
  const jsonSnippets = [];

  // Collect snippets from website/src/data/docs.upx
  for (const ch of docsMod.DOC_CHAPTERS) {
    for (const sec of ch.sections) {
      if (!sec.code) continue;
      const lang = String(sec.codeLang || "").toLowerCase();
      if (lang === "up") {
        upSnippets.push({ source: `website/src/data/docs.upx#${ch.slug}/${sec.id}`, code: sec.code });
      } else if (lang === "json") {
        jsonSnippets.push({ source: `website/src/data/docs.upx#${ch.slug}/${sec.id}`, code: sec.code });
      }
    }
  }

  // Collect snippets from README.md and docs/*.md
  const mdFiles = [
    path.join(repoDir, "README.md"),
    ...walkFiles(path.join(repoDir, "docs"), (f) => f.endsWith(".md")),
  ].filter((f) => fs.existsSync(f));

  for (const mdFile of mdFiles) {
    const text = fs.readFileSync(mdFile, "utf8");
    const rel = path.relative(repoDir, mdFile);
    if (text.includes("45 built-in")) {
      fail(`Stale theme count ("45 built-in") in ${rel}`);
    }
    const fences = extractMarkdownFences(text);
    fences.forEach((b, idx) => {
      if (b.lang === "up") {
        upSnippets.push({ source: `${rel}#fence-${idx + 1}`, code: b.code });
      } else if (b.lang === "json") {
        jsonSnippets.push({ source: `${rel}#fence-${idx + 1}`, code: b.code });
      }
    });
  }

  // Collect built-in extensions/*/index.up
  const extFiles = walkFiles(path.join(repoDir, "extensions"), (f) => f.endsWith(".up"));
  for (const extFile of extFiles) {
    upSnippets.push({
      source: path.relative(repoDir, extFile),
      filePath: extFile,
    });
  }

  // Validate all JSON snippets
  for (const item of jsonSnippets) {
    try {
      JSON.parse(item.code);
      checkedJsonSnippets++;
    } catch (err) {
      fail(`Invalid JSON snippet in ${item.source}: ${err.message}`);
    }
  }

  // Validate all .up snippets against real upx runtime if available
  const upxBin = findRealUpxBinary();
  if (upxBin) {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "upterm-verify-"));
    try {
      for (let i = 0; i < upSnippets.length; i++) {
        const item = upSnippets[i];
        const target = item.filePath || path.join(tmpDir, `snippet_${i}.up`);
        if (!item.filePath) {
          fs.writeFileSync(target, item.code, "utf8");
        }
        try {
          execFileSync(upxBin, ["check", target], { stdio: ["ignore", "pipe", "pipe"] });
          const srcText = item.filePath ? fs.readFileSync(target, "utf8") : item.code;
          const isNativeHostPkg = /\b(?:from|import)\s+(?:upkit|upterm|rich|module|app|vt|pty|agent|workspace)\./.test(srcText);
          if (!isNativeHostPkg) {
            execFileSync(upxBin, ["run", "--sandbox", "--max-steps", "50000", target], {
              stdio: ["ignore", "pipe", "pipe"],
            });
          }
          checkedUpSnippets++;
        } catch (err) {
          const out = `${err.stdout || ""}${err.stderr || ""}`.trim();
          fail(`upx sandbox check failed for ${item.source}: ${out || err.message}`);
        }
      }
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  } else {
    console.log("[verify] note: `upx` runtime binary not found on PATH; skipped live upx sandbox execution.");
  }
}

async function main() {
  verifyDistAssets();
  await verifyPrerenderRoutesAndSnippets();

  if (errors.length > 0) {
    console.error(`[verify] FAILED with ${errors.length} error(s).`);
    process.exit(1);
  }
  console.log(
    `[verify] PASS: ${checkedAssets} local HTML asset refs, ${checkedJsonSnippets} JSON snippets, ${checkedUpSnippets} .up sandbox snippets verified with 0 errors.`
  );
}

main().catch((err) => {
  console.error("[verify] fatal:", err);
  process.exit(1);
});
