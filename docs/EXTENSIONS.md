# upterm Extensions Guide

`upterm` executes native `.up` extensions inside the sandboxed `upx` runtime (`upx run --sandbox --max-steps 50000`) and maintains backward compatibility for legacy `.js` extensions via `upkit`'s embedded JS runtime (in-process JavaScriptCore FTL JIT on Linux and macOS, with V8 worker fallback on Windows).

## 1. Extension Structure

Each extension lives in its own directory containing `manifest.json` and an entry file (`index.up` for sandboxed `upx` extensions, or `index.js` for legacy JavaScript extensions).

```json
{
  "id": "youtube-preview",
  "name": "YouTube Inline Preview",
  "version": "1.0.0",
  "description": "Detects YouTube URLs in terminal output or pasted text and renders an expandable inline player card.",
  "runtime": "upx",
  "entry": "index.up",
  "hooks": ["onOutput", "onPaste"],
  "permissions": ["render.inline", "terminal.read", "commands"]
}
```

When `"runtime"` is omitted, `ExtensionHost` infers `"upx"` for `.up` entry files and `"js"` for `.js` entry files.

## 2. Built-In Extensions

All four built-in extensions are written in pure `up` and run inside the `upx` sandbox:

- `extensions/youtube-preview/index.up`: Parses `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`, and `youtube.com/live/...` URLs with timestamp parameters (`t=1m30s`, `t=90`), deduplicates video IDs, and returns expandable inline player blocks.
- `extensions/json-inspector/index.up`: Recognizes JSON object lines in terminal output and surfaces key-count summaries.
- `extensions/git-status/index.up`: Extracts branch and dirty-state badges from `git status` output.
- `extensions/sysinfo-command/index.up`: Built-in `@` command plugin registering `@sysinfo` and `@calc`.

## 3. Sandbox and Fault Isolation

`.up` extensions execute under `upx --sandbox --max-steps 50000`, which blocks privileged host imports (`os`, `file`, `process`, `c`) and enforces an instruction step budget to stop infinite loops. Runtime errors thrown inside any `.up` or legacy `.js` extension hook or command handler are caught by `ExtensionHost` and stored in `ExtensionHost.lastError` so the host terminal session stays responsive. See [Plugin Developer Guidelines](./PLUGIN_GUIDELINES.md) for custom `@` command registration and installation instructions.
