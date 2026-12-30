#!/usr/bin/env node
// Exhaustive zero-skip `.up` snippet verification gate for `upterm`.
// Extracts 100% of `.up` snippets from:
//   - website/src/data/*.upx (via .ssr/data/docs.js when built, or direct source extraction)
//   - docs/**/*.md
//   - README.md
//   - extensions/**/*.up
// Every snippet is linted, type-checked with `up check`, and individually executed
// (via `up run` AND `upx run --sandbox` for sandboxed/standalone snippets) with zero skips.
// When a website doc snippet declares `codeOutput`, actual stdout is verified verbatim.

import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_DIR = path.resolve(__dirname, "..");
const WEBSITE_DIR = path.join(REPO_DIR, "website");
const UPKIT_DIR = path.resolve(REPO_DIR, "..", "upkit");

const isWin = process.platform === "win32";
const pathSep = isWin ? ";" : ":";

function resolveBin(envKey, names, extraPaths = []) {
  const candidates = [process.env[envKey], ...extraPaths].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  const finder = isWin ? "where" : "which";
  for (const name of names) {
    try {
      const out = execFileSync(finder, [name], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] })
        .split(/\r?\n/)[0]
        .trim();
      if (out && fs.existsSync(out)) return out;
    } catch {}
  }
  return null;
}

const upBin = resolveBin("UP_BIN", isWin ? ["up.exe", "up"] : ["up"], [
  path.join(os.homedir(), ".local", "bin", isWin ? "up.exe" : "up"),
  process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "up", "bin", "up.exe") : "",
]);

const upxBin = resolveBin("UPX_RUNTIME_BIN", isWin ? ["upx.exe", "upx"] : ["upx"], [
  path.join(os.homedir(), ".local", "bin", isWin ? "upx.exe" : "upx"),
  process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "up", "bin", "upx.exe") : "",
  "/usr/local/bin/upx",
]);

function isRealUpxRuntime(binPath) {
  if (!binPath) return false;
  try {
    const help = execFileSync(binPath, ["--help"], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });
    return help.includes("sandbox") || help.includes("check");
  } catch {
    return false;
  }
}

const realUpxBin = isRealUpxRuntime(upxBin) ? upxBin : null;

function walkFiles(dir, pred, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) walkFiles(full, pred, out);
    else if (pred(full)) out.push(full);
  }
  return out.sort();
}

function lintUpSnippet(code) {
  const errs = [];
  const lines = code.replace(/\r\n/g, "\n").split("\n");
  for (let idx = 0; idx < lines.length; idx++) {
    const stripped = lines[idx]
      .replace(/"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`|'(?:\\.|[^'\\])*'/g, '""')
      .replace(/#.*$/, "");
    if (/^\s*\/\//.test(stripped) || /\s\/\/\s+[A-Za-z]/.test(stripped)) {
      errs.push(`C/JS '//' comment at line ${idx + 1} (use '#'): ${lines[idx].trim()}`);
    }
  }
  return errs;
}

async function collectWebsiteSnippets() {
  const out = [];
  const ssrDocsPath = path.join(WEBSITE_DIR, ".ssr", "data", "docs.js");
  if (fs.existsSync(ssrDocsPath)) {
    const docsMod = await import(pathToFileURL(ssrDocsPath).href);
    for (const ch of docsMod.DOC_CHAPTERS) {
      for (const sec of ch.sections) {
        if (!sec.code) continue;
        if (String(sec.codeLang || "").toLowerCase() === "up") {
          out.push({
            id: `website/docs#${ch.slug}/${sec.id}`,
            code: sec.code,
            expectedOutput: typeof sec.codeOutput === "string" ? sec.codeOutput : null,
            runnableInBrowser: Boolean(sec.codeRunnable),
          });
        }
      }
    }
    return out;
  }

  // Fallback: directly extract codeLang: "up" blocks from website/src/data/docs_*.upx
  const dataFiles = walkFiles(path.join(WEBSITE_DIR, "src", "data"), (f) => f.endsWith(".upx"));
  for (const df of dataFiles) {
    const text = fs.readFileSync(df, "utf8");
    const rel = path.relative(REPO_DIR, df).replace(/\\/g, "/");
    const re = /codeLang:\s*"up"[\s\S]{0,600}?code:\s*"((?:\\.|[^"\\])*)"/g;
    let m;
    while ((m = re.exec(text)) !== null) {
      const before = text.slice(Math.max(0, m.index - 800), m.index);
      const idMatches = [...before.matchAll(/id:\s*"([^"]+)"/g)];
      const secId = idMatches.length > 0 ? idMatches[idMatches.length - 1][1] : `snip-${m.index}`;
      const decoded = JSON.parse(`"${m[1]}"`);
      let expectedOutput = null;
      const outMatch = m[0].match(/codeOutput:\s*"((?:\\.|[^"\\])*)"/);
      if (outMatch) expectedOutput = JSON.parse(`"${outMatch[1]}"`);
      out.push({
        id: `${rel}#${secId}`,
        code: decoded,
        expectedOutput,
        runnableInBrowser: /codeRunnable:\s*true/.test(m[0]),
      });
    }
  }
  return out;
}

function collectMarkdownSnippets() {
  const out = [];
  const mdFiles = [
    path.join(REPO_DIR, "README.md"),
    ...walkFiles(path.join(REPO_DIR, "docs"), (f) => f.endsWith(".md")),
  ].filter((f) => fs.existsSync(f));

  for (const f of mdFiles) {
    const rel = path.relative(REPO_DIR, f).replace(/\\/g, "/");
    const text = fs.readFileSync(f, "utf8").replace(/\r\n/g, "\n");
    const re = /```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g;
    let m;
    let idx = 0;
    while ((m = re.exec(text)) !== null) {
      idx++;
      if ((m[1] || "").toLowerCase() === "up") {
        out.push({
          id: `${rel}#fence-${idx}`,
          code: m[2],
          expectedOutput: null,
          runnableInBrowser: false,
        });
      }
    }
  }
  return out;
}

function collectExtensionSnippets() {
  const extFiles = walkFiles(path.join(REPO_DIR, "extensions"), (f) => f.endsWith(".up"));
  return extFiles.map((f) => ({
    id: path.relative(REPO_DIR, f).replace(/\\/g, "/"),
    code: fs.readFileSync(f, "utf8").replace(/\r\n/g, "\n"),
    filePath: f,
    expectedOutput: null,
    runnableInBrowser: false,
  }));
}

function buildDriverMain(item) {
  const code = item.code;
  if (/^\s*func\s+main\s*\(/m.test(code)) {
    return null;
  }
  if (/func\s+registerCustomPlugins\s*\(/.test(code)) {
    return `\nfunc main() {\n    bridge = RichBridge()\n    registerCustomPlugins(bridge)\n    print(bridge.registry.resolve("application/vnd.acme.molecule+json").name)\n    print(bridge.registry.resolve("application/vnd.acme.chart").name)\n}\n`;
  }
  if (/func\s+mountEmbeddedTerminal\s*\(/.test(code)) {
    const safeTmp = os.tmpdir().replace(/\\/g, "/");
    return `\nfunc main() {\n    host = NativeHost("")\n    pane = createUptermPaneModuleWithHost(host, "${safeTmp}", 120, 24)\n    pane.openTab("", "${safeTmp}", false)\n    print(pane.descriptor().id + " tabs=" + str(pane.tabCount()))\n    pane.shutdown()\n}\n`;
  }
  const hasOnOutput = /func\s+onOutput\s*\(/.test(code);
  const hasOnCommand = /func\s+onCommand\s*\(/.test(code);
  if (hasOnOutput || hasOnCommand) {
    const lines = ["", "func main() {"];
    if (hasOnOutput) {
      lines.push('    print(onOutput("On branch main\\nhttps://youtu.be/dQw4w9WgXcQ?t=42\\n{\\"ok\\":true}"))');
    }
    if (hasOnCommand) {
      lines.push('    print(onCommand("deploycheck", "{}"))');
      lines.push('    print(onCommand("sysinfo", "{}"))');
      lines.push('    print(onCommand("calc", "{\\"args\\":\\"2 + 3 * 4\\"}"))');
    }
    lines.push("}", "");
    return lines.join("\n");
  }
  return null;
}

async function main() {
  if (!upBin) {
    console.error("[verify-snippets] FAIL: `up` compiler binary not found (set UP_BIN or install up 0.5.16).");
    process.exit(1);
  }
  if (!fs.existsSync(UPKIT_DIR)) {
    console.error(`[verify-snippets] FAIL: sibling upkit dependency not found at ${UPKIT_DIR}`);
    process.exit(1);
  }

  const snippets = [
    ...(await collectWebsiteSnippets()),
    ...collectMarkdownSnippets(),
    ...collectExtensionSnippets(),
  ];

  if (snippets.length === 0) {
    console.error("[verify-snippets] FAIL: no .up snippets discovered.");
    process.exit(1);
  }

  // Create a synthetic sibling package directory next to `upterm` and `upkit`
  // so `upkg.toml` uses pure relative paths (`../upkit`, `../upterm`) across Linux, macOS, and Windows drives.
  const workspaceParent = path.resolve(REPO_DIR, "..");
  const tmpRoot = fs.mkdtempSync(path.join(workspaceParent, ".upterm-snippets-"));
  const cacheDir = path.join(tmpRoot, ".cache");
  fs.mkdirSync(cacheDir, { recursive: true });

  const upkitRel = path.relative(tmpRoot, UPKIT_DIR).replace(/\\/g, "/");
  const uptermRel = path.relative(tmpRoot, REPO_DIR).replace(/\\/g, "/");
  fs.writeFileSync(
    path.join(tmpRoot, "upkg.toml"),
    `[package]\nname = "upterm_snippet_verify"\nversion = "0.1.0"\n\n[dependencies]\nupkit = "${upkitRel}"\nupterm = "${uptermRel}"\n`,
    "utf8"
  );

  const upEnv = {
    ...process.env,
    UP_PATH: [path.join(REPO_DIR, "src"), path.join(UPKIT_DIR, "src")].join(pathSep),
    UP_CACHE_DIR: cacheDir,
  };

  let passed = 0;
  let upxVerified = 0;
  let outputMatched = 0;
  let failures = 0;
  let skipped = 0;

  try {
    for (let i = 0; i < snippets.length; i++) {
      const item = snippets[i];
      const lintErrs = lintUpSnippet(item.code);
      if (lintErrs.length > 0) {
        failures++;
        console.error(`FAIL ${item.id} [lint]:\n  - ${lintErrs.join("\n  - ")}`);
        continue;
      }

      const isNativeHostPkg = /\b(?:from|import)\s+(?:upkit|upterm|rich|module|app|vt|pty|agent|workspace)\./.test(item.code);
      const rawFile = path.join(tmpRoot, `snip_${i}_raw.up`);
      fs.writeFileSync(rawFile, item.code, "utf8");

      // 1. Type-check original unmodified snippet with real `up check`
      try {
        execFileSync(upBin, ["check", rawFile], {
          cwd: tmpRoot,
          env: upEnv,
          encoding: "utf8",
          stdio: ["ignore", "pipe", "pipe"],
        });
      } catch (err) {
        failures++;
        console.error(`FAIL ${item.id} [up check]:\n${String(err.stderr || err.stdout || err.message).trim()}`);
        continue;
      }

      // 2. Execute individually with real `up run` (using driver harness for non-main fragments)
      const driver = buildDriverMain(item);
      if (driver === null && !/^\s*func\s+main\s*\(/m.test(item.code)) {
        skipped++;
        failures++;
        console.error(`FAIL ${item.id}: no executable main() or driver harness defined (zero-skip gate)`);
        continue;
      }

      const runFile = driver ? path.join(tmpRoot, `snip_${i}_run.up`) : rawFile;
      if (driver) {
        fs.writeFileSync(runFile, item.code + "\n" + driver, "utf8");
      }

      let upStdout = "";
      try {
        upStdout = execFileSync(upBin, ["run", "-O0", runFile], {
          cwd: tmpRoot,
          env: upEnv,
          encoding: "utf8",
          timeout: 60000,
          stdio: ["ignore", "pipe", "pipe"],
        }).replace(/\r\n/g, "\n").trim();
      } catch (err) {
        failures++;
        console.error(`FAIL ${item.id} [up run]:\n${String(err.stderr || err.stdout || err.message).trim()}`);
        continue;
      }

      // 3. Verify exact expected output when declared by docs CodeBlock
      if (item.expectedOutput !== null) {
        const expected = item.expectedOutput.replace(/\r\n/g, "\n").trim();
        if (upStdout !== expected) {
          failures++;
          console.error(
            `FAIL ${item.id} [output mismatch]:\n  expected: ${JSON.stringify(expected)}\n  actual:   ${JSON.stringify(upStdout)}`
          );
          continue;
        }
        outputMatched++;
      }

      // 4. For standalone/sandboxed .up snippets, ALSO verify with `upx check` + `upx run --sandbox`
      const tags = ["up:check", "up:run"];
      if (item.expectedOutput !== null) tags.push("output:exact");
      if (!isNativeHostPkg) {
        if (!realUpxBin) {
          failures++;
          console.error(`FAIL ${item.id}: real 'upx' sandbox runtime is required to verify standalone snippet (zero-skip gate)`);
          continue;
        }
        try {
          execFileSync(realUpxBin, ["check", rawFile], {
            encoding: "utf8",
            stdio: ["ignore", "pipe", "pipe"],
          });
          const upxOut = execFileSync(realUpxBin, ["run", "--sandbox", "--max-steps", "50000", runFile], {
            encoding: "utf8",
            timeout: 30000,
            stdio: ["ignore", "pipe", "pipe"],
          }).replace(/\r\n/g, "\n").trim();
          if (item.expectedOutput !== null) {
            const expected = item.expectedOutput.replace(/\r\n/g, "\n").trim();
            if (upxOut !== expected) {
              failures++;
              console.error(
                `FAIL ${item.id} [upx output mismatch]:\n  expected: ${JSON.stringify(expected)}\n  actual:   ${JSON.stringify(upxOut)}`
              );
              continue;
            }
          }
          upxVerified++;
          tags.push("upx:sandbox");
        } catch (err) {
          failures++;
          console.error(`FAIL ${item.id} [upx sandbox]:\n${String(err.stderr || err.stdout || err.message).trim()}`);
          continue;
        }
      }

      passed++;
      console.log(`PASS ${item.id} [${tags.join(", ")}]`);
    }
  } finally {
    fs.rmSync(tmpRoot, { recursive: true, force: true });
  }

  console.log(
    `\n[verify-snippets] total=${snippets.length}, passed=${passed}, upx_sandbox=${upxVerified}, output_exact=${outputMatched}, skipped=${skipped}, failures=${failures}`
  );
  if (skipped > 0 || failures > 0 || passed !== snippets.length) {
    process.exit(1);
  }
}

main().catch((err) => {
  console.error("[verify-snippets] fatal:", err);
  process.exit(1);
});
