# upterm JavaScript Extensions Guide

`upterm` executes JavaScript extensions on `upkit`'s embedded JS runtime (in-process JavaScriptCore FTL JIT on Linux and macOS, with V8 worker fallback on Windows).

## 1. Extension Structure

Each extension lives in its own directory containing `manifest.json` and a JavaScript entry file.

```json
{
  "id": "youtube-preview",
  "name": "YouTube Inline Preview",
  "version": "1.0.0",
  "description": "Detects YouTube URLs in terminal output or pasted text and renders an expandable inline player card.",
  "entry": "index.js",
  "hooks": ["onOutput", "onPaste"],
  "permissions": ["render.inline", "terminal.read", "commands"]
}
```

## 2. Built-In Extensions

- `extensions/youtube-preview`: Parses `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`, and `youtube.com/live/...` URLs with timestamp parameters (`t=1m30s`, `t=90`), deduplicates video IDs, and returns expandable inline player blocks.
- `extensions/json-inspector`: Recognizes JSON object lines in terminal output and surfaces key-count summaries.
- `extensions/git-status`: Extracts branch and dirty-state badges from `git status` output.
- `extensions/sysinfo-command`: Sample third-party `@` command plugin registering `@sysinfo` and `@calc`.

## 3. Fault Isolation

Exceptions thrown inside any extension hook or command handler are caught by `FastJsRuntime` and stored in `ExtensionHost.lastError` so the host terminal session stays responsive. See [Plugin Developer Guidelines](./PLUGIN_GUIDELINES.md) for custom `@` command registration and installation instructions.
