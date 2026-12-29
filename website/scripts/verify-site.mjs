import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const websiteDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoDir = path.resolve(websiteDir, "..");
const distDir = path.join(websiteDir, "dist");
const ssrDir = path.join(websiteDir, ".ssr");
const srcDir = path.join(websiteDir, "src");

const ENTITY_NAMES =
  "amp|lt|gt|quot|apos|nbsp|mdash|ndash|middot|copy|reg|trade|rarr|larr|uarr|darr|times|bull|hellip|lsquo|rsquo|ldquo|rdquo|#x?[0-9a-fA-F]+";
const DOUBLE_ESCAPED_HTML_ENTITY_RE = new RegExp(`&amp;(?:${ENTITY_NAMES});`, "g");
const LITERAL_HTML_ENTITY_RE = new RegExp(`&(?:${ENTITY_NAMES});`, "g");
const PURE_ESCAPE_REPLACEMENT_RE = /^&(?:amp|lt|gt|quot|apos|#39|#x27);$/;

const errors = [];
let checkedAssets = 0;
let checkedJsFiles = 0;
let checkedUpxFiles = 0;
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

export function findDoubleEscapedHtmlEntities(html) {
  const hits = [];
  DOUBLE_ESCAPED_HTML_ENTITY_RE.lastIndex = 0;
  let m;
  while ((m = DOUBLE_ESCAPED_HTML_ENTITY_RE.exec(html)) !== null) {
    hits.push({ entity: m[0], index: m.index });
  }
  return hits;
}

function isJsxTextContext(prefix) {
  // Matches JSX runtime text nodes: children: "...", children: ["...", "..."],
  // createElement("tag", props, "..."), or common UI text object properties.
  if (/(?:children|title|summary|label|placeholder|description|caption|badge|tab|aria-label|alt)\s*:\s*(?:\[[^\]]*)?$/.test(prefix)) {
    return true;
  }
  if (/(?:createElement|_?jsxs?)\s*\([^;{}]{0,240},\s*$/.test(prefix)) {
    return true;
  }
  return false;
}

function isHtmlEscaperContext(prefix) {
  // Legitimate HTML entity encoders only: `out += "&amp;"`, `replace("&", "&amp;")`, `{"&": "&amp;"}`, `? "&amp;" :`
  if (/(?:\+=|\?|:\s*$|replace\s*\(\s*["'`][^"'`]+["'`]\s*,\s*$)/.test(prefix)) {
    return true;
  }
  if (/["'](?:&|<|>|"|')["']\s*:\s*$/.test(prefix)) {
    return true;
  }
  return false;
}

export function findLiteralEntitiesInJs(code) {
  const findings = [];
  const n = code.length;
  let i = 0;
  let line = 1;

  while (i < n) {
    const ch = code[i];
    if (ch === "\n") {
      line++;
      i++;
      continue;
    }
    // Skip single-line comments
    if (ch === "/" && code[i + 1] === "/") {
      i += 2;
      while (i < n && code[i] !== "\n") i++;
      continue;
    }
    // Skip multi-line comments
    if (ch === "/" && code[i + 1] === "*") {
      i += 2;
      while (i < n && !(code[i] === "*" && code[i + 1] === "/")) {
        if (code[i] === "\n") line++;
        i++;
      }
      i += 2;
      continue;
    }
    // Scan JS string literals ("...", '...', `...`)
    if (ch === '"' || ch === "'" || ch === "`") {
      const quote = ch;
      const startIdx = i;
      const startLine = line;
      i++;
      let raw = "";
      while (i < n) {
        const c = code[i];
        if (c === "\\") {
          if (i + 1 < n) {
            if (code[i + 1] === "\n") line++;
            raw += c + code[i + 1];
            i += 2;
            continue;
          }
          i++;
          break;
        }
        if (c === "\n") line++;
        if (c === quote) {
          i++;
          break;
        }
        raw += c;
        i++;
      }

      if (raw.includes("&")) {
        LITERAL_HTML_ENTITY_RE.lastIndex = 0;
        const m = LITERAL_HTML_ENTITY_RE.exec(raw);
        if (m) {
          const prefix = code.slice(Math.max(0, startIdx - 120), startIdx);
          const inJsxText = isJsxTextContext(prefix);
          const isAllowedEscaper =
            !inJsxText &&
            PURE_ESCAPE_REPLACEMENT_RE.test(raw) &&
            isHtmlEscaperContext(prefix);

          if (!isAllowedEscaper) {
            findings.push({
              entity: m[0],
              line: startLine,
              inJsxText,
              snippet: raw.length > 72 ? `${raw.slice(0, 72)}...` : raw,
            });
          }
        }
      }
      continue;
    }
    i++;
  }
  return findings;
}

export function findLiteralEntitiesInUpx(source) {
  const findings = [];
  const lines = source.split("\n");
  for (let idx = 0; idx < lines.length; idx++) {
    const ln = lines[idx];
    const trimmed = ln.trim();
    if (trimmed.startsWith("//") || trimmed.startsWith("*")) continue;
    LITERAL_HTML_ENTITY_RE.lastIndex = 0;
    const m = LITERAL_HTML_ENTITY_RE.exec(ln);
    if (m) {
      findings.push({
        entity: m[0],
        line: idx + 1,
        snippet: trimmed.length > 80 ? `${trimmed.slice(0, 80)}...` : trimmed,
      });
    }
  }
  return findings;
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

  // 2. Verify every local asset reference & zero double-escaped entities in prerendered HTML
  const htmlFiles = walkFiles(distDir, (f) => f.endsWith(".html"));
  if (htmlFiles.length === 0) {
    fail("No built HTML files found in dist/");
  }

  const rootHtml = fs.readFileSync(path.join(distDir, "index.html"), "utf8");
  if (!rootHtml.includes('gtag("config", "G-QQ2JG815GE", { send_page_view: false })')) {
    fail('dist/index.html must configure gtag with { send_page_view: false } for SPA page_view tracking');
  }
  const pgHtmlPath = path.join(distDir, "playground", "index.html");
  if (fs.existsSync(pgHtmlPath)) {
    const pgHtml = fs.readFileSync(pgHtmlPath, "utf8");
    if (!pgHtml.includes('data-ga-event="code_run"') || !pgHtml.includes('data-ga-site="upterm"')) {
      fail('dist/playground/index.html missing data-ga-event="code_run" or data-ga-site="upterm"');
    }
  }
  const extDocHtmlPath = path.join(distDir, "docs", "plugins-and-extensions", "index.html");
  if (fs.existsSync(extDocHtmlPath)) {
    const extDocHtml = fs.readFileSync(extDocHtmlPath, "utf8");
    if (!extDocHtml.includes('data-ga-event="code_run"') || !extDocHtml.includes('data-ga-site="upterm"') || !extDocHtml.includes('data-ga-surface="code_block"')) {
      fail('dist/docs/plugins-and-extensions/index.html missing CodeBlock data-ga-* attributes');
    }
  }

  const assetRe = /\b(?:src|href)="(\/(?!\/)[^"#?]+)(?:[?#][^"]*)?"/g;
  for (const htmlFile of htmlFiles) {
    const html = fs.readFileSync(htmlFile, "utf8");
    let m;
    while ((m = assetRe.exec(html)) !== null) {
      const refPath = m[1];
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

    if (html.includes('class="code-actions"') && html.includes("</button></span>")) {
      fail(`Malformed JSX closing tag in CodeBlock output (${path.relative(websiteDir, htmlFile)})`);
    }

    // Catch double-escaped HTML entities (e.g. &amp;amp;, &amp;lt;, &amp;gt;, &amp;rarr;)
    const dblHits = findDoubleEscapedHtmlEntities(html);
    if (dblHits.length > 0) {
      fail(
        `Double-escaped HTML entity ${dblHits[0].entity} in ${path.relative(websiteDir, htmlFile)} (${dblHits.length} hit(s))`
      );
    }
  }

  // 3. Verify zero literal HTML entities (&amp;, &lt;, &gt;, &rarr;, ...) in built JS text nodes (dist/ and .ssr/)
  const jsFiles = [
    ...walkFiles(distDir, (f) => f.endsWith(".js")),
    ...walkFiles(ssrDir, (f) => f.endsWith(".js")),
  ];
  if (jsFiles.length === 0) {
    fail("No built JS files found in dist/ or .ssr/");
  }
  for (const jsFile of jsFiles) {
    const code = fs.readFileSync(jsFile, "utf8");
    checkedJsFiles++;
    const hits = findLiteralEntitiesInJs(code);
    for (const h of hits) {
      const kind = h.inJsxText ? "JSX text node" : "JS string literal";
      fail(
        `Literal HTML entity ${h.entity} in built ${kind} (${path.relative(websiteDir, jsFile)}:${h.line}): "${h.snippet}"`
      );
    }
  }

  // 4. Audit source .upx files for literal HTML entities
  const upxFiles = walkFiles(srcDir, (f) => f.endsWith(".upx"));
  for (const upxFile of upxFiles) {
    const src = fs.readFileSync(upxFile, "utf8");
    checkedUpxFiles++;
    const hits = findLiteralEntitiesInUpx(src);
    for (const h of hits) {
      fail(
        `Literal HTML entity ${h.entity} in source ${path.relative(websiteDir, upxFile)}:${h.line}: ${h.snippet}`
      );
    }
  }

  // 5. Enforce canonical flat monochrome UI chrome in global.css (zero blue/slate UI overrides, zero box-shadow)
  const globalCssPath = path.join(srcDir, "styles", "global.css");
  if (fs.existsSync(globalCssPath)) {
    const gcss = fs.readFileSync(globalCssPath, "utf8");
    if (/\bbox-shadow\s*:/.test(gcss)) {
      fail("Disallowed box-shadow found in website/src/styles/global.css (canonical up design system uses zero drop shadows)");
    }
    const rootBlock = gcss.match(/:root\s*\{([\s\S]*?)\}/);
    const darkBlock = gcss.match(/html\[data-theme="dark"\]\s*\{([\s\S]*?)\}/);
    if (!rootBlock || !darkBlock) {
      fail("Missing :root or html[data-theme=\"dark\"] token blocks in website/src/styles/global.css");
    } else {
      const checkTokens = (label, body, required) => {
        for (const [k, v] of Object.entries(required)) {
          const re = new RegExp(`${k}\\s*:\\s*${v}\\s*;`, "i");
          if (!re.test(body)) {
            fail(`${label} in global.css must define canonical monochrome token ${k}: ${v}`);
          }
        }
        if (/--ul-/.test(body)) {
          fail(`${label} in global.css must not override UI chrome with --ul-* tokens`);
        }
        if (/#(?:1864cf|6eb8ff|0a0c10|f3f4f6|101217|7fa4d4|cce2ff|13734a|9a5d06)\b/i.test(body)) {
          fail(`${label} in global.css contains disallowed non-monochrome UI chrome color`);
        }
      };
      checkTokens(":root", rootBlock[1], {
        "--bg-canvas": "#ffffff",
        "--bg-subtle": "#fafafa",
        "--text-primary": "#101216",
        "--accent": "#101216",
        "--accent-contrast": "#ffffff",
        "--bar-primary": "#101216",
      });
      checkTokens('html[data-theme="dark"]', darkBlock[1], {
        "--bg-canvas": "#000000",
        "--bg-subtle": "#111111",
        "--text-primary": "#ffffff",
        "--accent": "#ffffff",
        "--accent-contrast": "#000000",
        "--bar-primary": "#ffffff",
      });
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

  // Verify Docs Standard v2 integrity (chapter count, related links, and all demo dark/light images)
  const validSlugs = new Set(docsMod.DOC_CHAPTERS.map((c) => c.slug));
  if (docsMod.DOC_CHAPTERS.length < 18) {
    fail(`Expected >= 18 single-concept doc chapters, found ${docsMod.DOC_CHAPTERS.length}`);
  }
  const verifyDemoAsset = (refPath, ctx) => {
    if (!refPath) return;
    const target = path.join(distDir, refPath.replace(/^\/+/, ""));
    checkedAssets++;
    if (!fs.existsSync(target) || !fs.statSync(target).isFile()) {
      fail(`Missing docs demo image "${refPath}" referenced by ${ctx}`);
    }
  };

  // Collect snippets & verify assets from DOC_CHAPTERS
  for (const ch of docsMod.DOC_CHAPTERS) {
    if (!Array.isArray(ch.related) || ch.related.length < 2) {
      fail(`Chapter "${ch.slug}" must specify at least 2 related chapters`);
    } else {
      for (const rel of ch.related) {
        if (!validSlugs.has(rel)) {
          fail(`Chapter "${ch.slug}" references unknown related slug "${rel}"`);
        }
      }
    }
    for (const sec of ch.sections) {
      if (sec.demo) {
        verifyDemoAsset(sec.demo.dark, `${ch.slug}/${sec.id} (dark)`);
        verifyDemoAsset(sec.demo.light, `${ch.slug}/${sec.id} (light)`);
      }
      if (Array.isArray(sec.demos)) {
        for (const d of sec.demos) {
          verifyDemoAsset(d.dark, `${ch.slug}/${sec.id}[${d.os}] (dark)`);
          verifyDemoAsset(d.light, `${ch.slug}/${sec.id}[${d.os}] (light)`);
        }
      }
      if (!sec.code) continue;
      const lang = String(sec.codeLang || "").toLowerCase();
      if (lang === "up") {
        upSnippets.push({
          source: `website/src/data/docs.upx#${ch.slug}/${sec.id}`,
          code: sec.code,
          runnable: Boolean(sec.codeRunnable),
          expectedOutput: typeof sec.codeOutput === "string" ? sec.codeOutput : null,
        });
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

  // Validate runnable website .up snippets with the browser runner (parity with CodeBlock Run button)
  const runnerModPath = path.join(ssrDir, "lib", "upRunner.js");
  if (fs.existsSync(runnerModPath)) {
    const runnerMod = await import(pathToFileURL(runnerModPath).href);
    for (const item of upSnippets) {
      if (!item.runnable) continue;
      const res = runnerMod.runUpInBrowser(item.code);
      if (!res.ok) {
        fail(`Browser upRunner failed for runnable snippet ${item.source}: ${res.error}`);
      } else if (item.expectedOutput !== null && res.output.trim() !== item.expectedOutput.trim()) {
        fail(
          `Browser upRunner output mismatch for ${item.source}:\n  expected: ${JSON.stringify(item.expectedOutput.trim())}\n  actual:   ${JSON.stringify(res.output.trim())}`
        );
      }
    }
  }

  // Verify compiled analytics.js zero-PII redaction & GA4 event payload compliance
  const analyticsModPath = path.join(ssrDir, "lib", "analytics.js");
  if (!fs.existsSync(analyticsModPath)) {
    fail(".ssr/lib/analytics.js missing. Check website/src/lib/analytics.upx");
  } else {
    const analytics = await import(pathToFileURL(analyticsModPath).href);
    const sigEmail = analytics.sanitizeErrorSignature(
      "Error for alice@secret.org at https://priv.example.com/tok?k=1 10.20.30.40:8080 /Users/alice/secret.up Bearer eyJhbGciOiJIUzI1NiJ9 sk_live_1234567890abcdef 'my secret'"
    );
    for (const forbidden of ["alice@secret.org", "priv.example.com", "10.20.30.40", "/Users/alice", "eyJhbGciOiJIUzI1NiJ9", "sk_live_1234567890abcdef", "my secret"]) {
      if (sigEmail.includes(forbidden)) {
        fail(`analytics.sanitizeErrorSignature leaked sensitive value: ${forbidden} -> ${sigEmail}`);
      }
    }
    if (sigEmail.length > 96) {
      fail(`analytics.sanitizeErrorSignature exceeded 96 chars (${sigEmail.length})`);
    }
    const sigAssert = analytics.sanitizeErrorSignature("assertEq failed: secretVal != otherVal");
    if (sigAssert !== "assertEq failed") {
      fail(`analytics.sanitizeErrorSignature did not strip assert operands: ${sigAssert}`);
    }
    const sigRef = analytics.sanitizeErrorSignature("ReferenceError: myPrivateVar is not defined");
    if (sigRef.includes("myPrivateVar")) {
      fail(`analytics.sanitizeErrorSignature leaked identifier in ReferenceError: ${sigRef}`);
    }
    const clsUnknown = analytics.classifyRunError("E_UNKNOWN_COMMAND: command not found", "");
    if (clsUnknown.code !== "E_UNKNOWN_COMMAND" || clsUnknown.category !== "undefined_symbol") {
      fail(`analytics.classifyRunError unexpected unknown command classification: ${JSON.stringify(clsUnknown)}`);
    }
    const clsGuard = analytics.classifyRunError("E_SANDBOX: guardrail blocked destructive command", "");
    if (clsGuard.code !== "E_SANDBOX" || clsGuard.category !== "sandbox_blocked") {
      fail(`analytics.classifyRunError unexpected guardrail classification: ${JSON.stringify(clsGuard)}`);
    }
    // Simulate window.gtag on production origin and verify emitted events
    const sent = [];
    const prevWin = globalThis.window;
    const prevDoc = globalThis.document;
    globalThis.window = {
      location: { hostname: "upterm.uplang.dev", pathname: "/playground", origin: "https://upterm.uplang.dev" },
      gtag: (...args) => sent.push(args),
    };
    globalThis.document = { title: "Interactive Preview | upterm" };
    try {
      analytics.trackPageView("/playground", { title: "Interactive Preview | upterm" });
      analytics.trackCodeRun({
        site: "upterm",
        surface: "playground",
        preset: "sysinfo",
        modified: false,
        codeLines: 1,
        ok: true,
        engine: "terminal_simulator",
        elapsedMs: 1.2,
      });
      analytics.trackCodeRun({
        site: "upterm",
        surface: "playground",
        preset: "custom",
        modified: true,
        codeLines: 1,
        ok: false,
        engine: "terminal_simulator",
        elapsedMs: 0.4,
        error: "E_UNKNOWN_COMMAND: command not found",
      });
    } finally {
      globalThis.window = prevWin;
      globalThis.document = prevDoc;
    }
    if (sent.length !== 4) {
      fail(`Expected 4 GA4 events (page_view + code_run ok + code_run err + code_run_error), got ${sent.length}`);
    } else {
      if (sent[0][1] !== "page_view" || sent[0][2].run_site !== "upterm" || sent[0][2].page_location !== "https://upterm.uplang.dev/playground") {
        fail(`Unexpected page_view payload: ${JSON.stringify(sent[0])}`);
      }
      if (sent[1][1] !== "code_run" || sent[1][2].run_status !== "ok" || sent[1][2].run_preset !== "sysinfo") {
        fail(`Unexpected code_run ok payload: ${JSON.stringify(sent[1])}`);
      }
      if (sent[2][1] !== "code_run" || sent[3][1] !== "code_run_error" || sent[3][2].error_code !== "E_UNKNOWN_COMMAND") {
        fail(`Unexpected code_run_error payload: ${JSON.stringify(sent[3])}`);
      }
    }
  }

  // Validate 100% of .up snippets via scripts/verify-snippets.mjs when `up` or REQUIRE_SNIPPET_TESTS=1 is set
  const snippetVerifier = path.join(repoDir, "scripts", "verify-snippets.mjs");
  const requireSnippets = process.env.REQUIRE_SNIPPET_TESTS === "1";
  const upxBin = findRealUpxBinary();
  let hasUpBin = false;
  try {
    execFileSync("up", ["version"], { stdio: ["ignore", "pipe", "pipe"] });
    hasUpBin = true;
  } catch {
    if (process.env.UP_BIN && fs.existsSync(process.env.UP_BIN)) hasUpBin = true;
  }
  const hasUpkit = fs.existsSync(path.resolve(repoDir, "..", "upkit"));

  if (requireSnippets || (hasUpBin && upxBin && hasUpkit)) {
    try {
      execFileSync(process.execPath, [snippetVerifier], { stdio: "inherit" });
      checkedUpSnippets = upSnippets.length;
    } catch (err) {
      fail(`scripts/verify-snippets.mjs failed: ${err.message}`);
    }
  } else if (upxBin) {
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
    console.log("[verify] note: `up`/`upx` runtime binaries not found; set REQUIRE_SNIPPET_TESTS=1 in CI to enforce zero-skip snippet execution.");
  }
}

function runGuardSelfTest() {
  const assert = (cond, msg) => {
    if (!cond) {
      throw new Error(`Self-test failed: ${msg}`);
    }
  };

  // 1. HTML double-escaped entities
  const htmlBad = `<p>Tabs &amp;amp; Splits &amp;rarr; &amp;lt;div&amp;gt;</p>`;
  const htmlHits = findDoubleEscapedHtmlEntities(htmlBad);
  assert(htmlHits.length === 4, `expected 4 double-escaped HTML hits, got ${htmlHits.length}`);
  assert(findDoubleEscapedHtmlEntities(`<p>Tabs &amp; Splits &lt;tag&gt;</p>`).length === 0, "valid HTML should pass");

  // 2. Built JS text nodes with literal entities
  const jsBad1 = `_jsx("span", { children: "Tabs &amp; Splits" })`;
  const jsBad2 = `_jsxs("div", { children: ["Go ", "&rarr;", " &lt;next&gt;"] })`;
  const jsBad3 = `React.createElement("a", null, "A &gt; B")`;
  const jsBad4 = `_jsx("span", { children: "&amp;" })`;
  const jsGood = `function escapeHtml(s){ if (c === "&") out += "&amp;"; else if (c === "<") out += "&lt;"; return out; }`;
  const jsGoodText = `_jsx("span", { children: "Tabs & Splits → <next>" })`;

  assert(findLiteralEntitiesInJs(jsBad1).length === 1, "must catch &amp; in children");
  assert(findLiteralEntitiesInJs(jsBad2).length === 2, "must catch &rarr; and &lt; in children array");
  assert(findLiteralEntitiesInJs(jsBad3).length === 1, "must catch &gt; in createElement");
  assert(findLiteralEntitiesInJs(jsBad4).length === 1, "must catch bare &amp; in JSX children");
  assert(findLiteralEntitiesInJs(jsGood).length === 0, "must allow escapeHtml encoder");
  assert(findLiteralEntitiesInJs(jsGoodText).length === 0, "must allow plain UTF-8 text");

  // 3. Source .upx literal entities
  assert(findLiteralEntitiesInUpx(`<span>Tabs &amp; Splits</span>`).length === 1, "must catch entity in .upx");
  assert(findLiteralEntitiesInUpx(`// comment &amp; ok\n<span>Tabs & Splits</span>`).length === 0, "clean .upx should pass");

  console.log("[verify] self-test PASS: HTML double-escape guard, JS text-node guard, and .upx guard verified.");
}

async function main() {
  runGuardSelfTest();
  if (process.argv.includes("--self-test")) {
    return;
  }
  verifyDistAssets();
  await verifyPrerenderRoutesAndSnippets();

  if (errors.length > 0) {
    console.error(`[verify] FAILED with ${errors.length} error(s).`);
    process.exit(1);
  }
  console.log(
    `[verify] PASS: ${checkedAssets} local HTML asset refs, ${checkedJsFiles} built JS files, ${checkedUpxFiles} .upx files, ${checkedJsonSnippets} JSON snippets, ${checkedUpSnippets} .up sandbox snippets verified with 0 errors.`
  );
}

main().catch((err) => {
  console.error("[verify] fatal:", err);
  process.exit(1);
});
