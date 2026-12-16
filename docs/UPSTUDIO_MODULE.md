# Mounting upterm into UpStudio (`builtin.upterm-pane`)

`upterm` exposes an in-process `ModuleBus` adapter in [`src/module/upstudio_adapter.up`](../src/module/upstudio_adapter.up) so [`upstudio`](https://github.com/KennethanCeyer/upstudio) can mount `upterm`'s PTY (`TerminalSession`), VT100/ANSI/OSC emulator (`VtEmulator`), multi-shell profile discovery (`ShellProfileManager`), inline media preview engine (`InlineMediaManager`), and context-aware safety guardrail (`guardrailEvaluate`) directly as `builtin.upterm-pane`.

Because both `upterm` and `upstudio` compile into the same native LLVM binary via `upkg.toml`, there is no IPC pipe, JSON serialization hop, or sidecar process between the IDE dock and the terminal engine.

## 1. Dependency and Zero-Copy Host Mounting

Add `upterm` as a sibling package dependency in `upstudio/upkg.toml`:

```toml
[dependencies]
upkit = "../upkit"
upterm = "../upterm"
```

Mount the module inside `upstudio`'s `ModuleBus` and pass the IDE's existing `NativeHost` instance so PTY handles are managed without allocating a second host:

```up
import NativeHost from upkit.platform.native_host
import UptermPaneModule, createUptermPaneModuleWithHost from upterm.module.upstudio_adapter

func mountEmbeddedTerminal(host: NativeHost, workspaceDir: str) -> UptermPaneModule {
    pane = createUptermPaneModuleWithHost(host, workspaceDir, 120, 24)
    pane.openTab("", workspaceDir, true)
    return pane
}
```

If a host wants to swap the `NativeHost` later, call `pane.attachHost(host)`. Always call `pane.shutdown()` when closing the workspace so every live PTY and inline media item is cleaned up.

## 2. Bottom-Dock Multi-Shell Tabs and Direct Render API

On each frame of `upstudio`'s bottom dock (`paintBottomDock` in `ide_scene.up`), avoid string roundtrips by reading typed state directly from `UptermPaneModule`:

| Method | Purpose | Overhead |
| --- | --- | --- |
| `pollAllTabs() -> int` | Non-blocking read of all live PTYs, feeding `VtEmulator`, draining OSC 1337 media, and marking background tabs `unread` | O(bytes read) |
| `consumeDirty() -> bool` | Returns `true` only when PTY output, tab selection, resize, or media changed (enables frame skipping) | O(1) |
| `tabSummaries() -> List<DockTabSummary>` | Lightweight tab strip metadata (`tabId`, `shellId`, `title`, `icon`, `active`, `running`, `mediaCount`, `unread`) | O(tabs) |
| `visibleLines(maxRows: int) -> List<str>` | Direct slice of the active tab's trailing VT100 rows bounded to the dock height | O(visibleRows) |
| `activeMediaPreviews() -> List<DockMediaPreview>` | Typed inline image/audio/video/embed cards attached to the active dock tab | O(media items) |
| `dockRenderHtmlFragment(themeMode: str, maxRows: int) -> str` | Flat-monochrome HTML fragment (Light/Dark, Remix Icons, `tabular-nums`, zero shadows) for web or HTML preview | O(visibleRows + media) |

### Incremental Inline Media Scanning

Every tab tracks `lastScannedLineIdx` so `syncTabMediaAndMeta` scans only newly produced terminal rows instead of rescanning scrollback:

- **OSC 1337 (`\x1b]1337;File=name=...;mime=...:<base64>\x07`)**: Drained directly from `VtEmulator.drainMediaSignals()` and attached to the active dock tab.
- **Standalone local image paths**: Lines containing only valid local image paths (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.gif`, `.ico`) attach inline preview cards automatically.
- **Mixed text + image paths**: Recorded in `tab.linkPreviewPaths` as hoverable link previews without injecting inline blocks or shifting terminal lines.
- **Clipboard / file attachments & lightbox**: Use `attachMediaPayload(dataUriOrPath, title)` or `media.attach` / `media.lightbox` to inspect previews at 25%–400% zoom.

## 3. `ModuleBus` Command Reference (`builtin.upterm-pane`)

`pane.invoke(command, payload, arg)` returns `UptermModuleResponse(ok, moduleId, command, output, error, elapsedUs)`, matching `upstudio`'s `ModuleResponse` layout:

| Command | `payload` | `arg` | Behavior |
| --- | --- | --- | --- |
| `exec` | Shell command | `""` | Runs command through `guardrailEvaluate`, captures output, feeds active tab's `VtEmulator`, and scans inline media |
| `guard` | Shell command | `""` | Evaluates context-aware guardrail (`allowed`, `risk`, `context`, `reason`); blocks `rm -rf`/`git push -f` while allowing `tail -f`/`tar -xf` |
| `tab.open` | `shellId` (or `""` default) | `""`, `"live"`, `"live:<cwd>"`, or `"<cwd>"` | Opens a new bottom-dock shell tab and returns its `tabId` |
| `tab.select` | `tabId` or 0-based index | `""` | Activates the target tab and clears its `unread` indicator |
| `tab.cycle` | `""` (`+1`) or `"prev"` (`-1`) | `""` | Cycles active dock shell tab |
| `tab.rename` | `tabId` (or `""` active) | New title (blank resets) | Sets or clears custom tab title |
| `tab.close` | `tabId` (or `""` active) | `""` | Closes tab, terminates its PTY, and purges its inline media items |
| `tab.list` | `""` | `""` | Lists dock shell tabs with active/running/media/unread flags |
| `pty.spawn` | `tabId` (or `""` active) | `""` | Starts a live OS PTY on an existing dock tab |
| `pty.write` | Input text | `""`, `"line"`, `"safe-line"`, `"paste"` | Writes raw bytes, newline, guardrail-checked line, or bracketed paste to the active PTY |
| `pty.poll` | `tabId`, `""`, or `"all"` | `""` | Polls live PTY output into `VtEmulator` and syncs media/title/CWD |
| `pty.resize` | `"COLSxROWS"` (e.g. `"120x24"`) | `""` or `"all"` | Resizes active tab or all tabs (both PTY and VT100 grid) |
| `vt.feed` | Raw ANSI/VT100/OSC bytes | `""` | Feeds terminal bytes directly in-process and syncs OSC 0/2/7/1337 + inline media |
| `vt.snapshot` | `""` | Optional `maxRows` | Returns full VT100 text snapshot or last `N` visible lines |
| `vt.search` | Query string | `""` or `"case"` | Searches scrollback + screen and returns `line:col:len` matches |
| `media.attach` | `data:` URI or local file path | Optional title | Attaches an inline image/audio/video preview card to the active tab |
| `media.list` | `tabId` (or `""` active) | `""` | Lists inline media items attached to the tab |
| `media.lightbox` | `open:<id>`, `zoomIn`, `zoomOut`, `reset`, `state`, `close` | `""` | Controls the inline media zoom lightbox |
| `shells` | `""` | `""` | Lists discovered OS shell profiles (`zsh`, `bash`, `fish`, `pwsh`, `cmd`, `wsl-*`, `sh`) |
| `status` | `""` | `""` | Returns compact telemetry (`tabs`, `active`, `running`, `media`, `invocations`, `dirty`) |

## 4. CLI Probing and Integration Tests

Inspect the descriptor or invoke commands directly from the compiled `upterm` binary:

```bash
upterm --module-info
upterm --module-invoke status
upterm --module-invoke guard "tail -f /var/log/app.log"
upterm --module-invoke exec "echo upstudio_pane_ok"
```

Run the dedicated ModuleBus, multi-shell live PTY, and inline media integration test suite:

```bash
up test --coverage --no-cache tests/upstudio_module_adapter_test.up
```
