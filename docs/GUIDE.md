# upterm User and Architecture Guide

This guide explains how `upterm` connects interactive PTY shells, VT100 emulation, multi-tab split workspaces, `.colortheme` palettes, inline media, `@` commands, and the opt-in local LLM agent.

## 1. Module Layout

`upterm` pins the standalone `up v0.5.11` toolchain (`[toolchain] up = "0.5.11"`) and depends on `upkit` via `upkg.toml` (`upkit = "../upkit"`), separating its terminal logic into focused modules:

- `src/vt/emulator.up`: Byte-level ANSI, CSI, SGR (16, 256, and 24-bit RGB), alternate screen, bracketed paste, and OSC (`0`, `2`, `7`, `8`, `9`, `133`, `777`, `1337`, `7770`, `7771`) emulator with bounded scrollback and search.
- `src/shell/profiles.up`: Automatic discovery of `zsh`, `bash`, `fish`, `sh`, `PowerShell 7`, `Windows PowerShell`, `cmd.exe`, and `WSL` distributions.
- `src/pty/session.up`: Non-blocking PTY session wrapper connecting `upkit`'s `NativeHost` (`forkpty` and Windows `ConPTY`) with `VtEmulator`, including suspend support to pause active polling during the 5-second close grace period and OSC 133 command completion tracking.
- `src/workspace/manager.up`: Multi-tab and arbitrary recursive horizontal/vertical split-pane tree with zoom, broadcast input, and detach/restore helpers for Chrome-style tab and split-pane reopening (`Ctrl+Shift+T` / `Cmd+Shift+T`).
- `src/media/inline_media.up`: Clipboard image, audio, and video rendering, local file attachment, OSC 1337 inline media, YouTube embeds, and 25% to 400% zoom lightbox.
- `src/commands/at_commands.up`: `@` special command router (`@config`, `@theme`, `@themes`, `@split`, `@tab`, `@attach`, `@ext`, `@plugin`, `@agent`, `@update`, `@notify`, `@help`, plugin `@` commands, and `@ <question>` agent fallback).
- `src/agent/providers.up`, `src/agent/harness.up`, `src/agent/llm_agent.up`, `src/agent/guardrail.up`, `src/agent/session_memory.up`: Standalone multi-step agent harness (`harness:local`) and multi-provider individual model controller supporting Ollama (`gemma3:1b`, `gemma3:4b`, `phi4-mini`, `llama3.2:1b`, `llama3.2:3b`, `qwen2.5-coder:7b`), OpenAI (`gpt-4.1`, `gpt-4.1-mini`, `gpt-4o`, `gpt-4o-mini`, `o3-mini`, `o4-mini`), Anthropic (`claude-opus-4-1`, `claude-sonnet-4-5`, `claude-3-7-sonnet-latest`, `claude-3-5-haiku-latest`), and Google Gemini (`gemini-2.5-pro`, `gemini-2.5-flash`, `gemini-2.0-flash`), with ephemeral in-memory session context and context-aware safety guardrails.
- `src/app/updater.up`: Non-blocking startup update checker against GitHub Releases with SemVer comparison, skip-version persistence, and native/GUI update popup notifications.
- `src/app/notifier.up`: OS window focus detection (`lsappinfo` on macOS, `xdotool` on Linux, `GetForegroundWindow` on Windows), child-process completion watcher, desktop notifications, and notification sound playback when tasks finish while the window is unfocused.
- `src/extensions/host.up` and `src/extensions/plugin_manager.up`: Sandboxed `.up` (`upx`) and legacy embedded JS extension host with drop-in third-party plugin manager.
- `src/module/upstudio_adapter.up`: Zero-overhead `ModuleBus` adapter exposing `upterm`'s PTY, VT100 emulator, multi-shell dock tabs, inline media preview, and safety guardrails to `upstudio` as `builtin.upterm-pane` (see [UpStudio ModuleBus Integration](./UPSTUDIO_MODULE.md)).

## 2. Themes and `.colortheme` Support

`upterm` ships with 88 built-in themes covering flat monochrome themes (`mono-dark`, `mono-light`, `up-dark`, `up-light`, `monochrome-ink`, `nord-slate`) and widely used developer palettes (`brogrammer`, `dracula`, `tokyo-night`, `one-dark`, `catppuccin-mocha`, `solarized-dark`, `gruvbox-dark`, `monokai-pro`, `github-dark`, `nord`, `ayu-dark`, `rose-pine`, `kanagawa`, `everforest-dark`, `night-owl`, `vesper`, `oxocarbon-dark`, `poimandres`, `flexoki-dark`, `alabaster`, `papercolor-dark`, `cyberdream`, `campbell`, `ubuntu`, `zenburn`, `snazzy`, `cyberpunk`, and more).

You can switch themes with `@theme brogrammer` or load any custom `.colortheme` file with `@theme path/to/custom.colortheme`.

## 3. Local Lightweight LLM Agent, Session Context, and Guardrails

Typing `@ <question>` when the token is not a registered `@` command checks whether a local lightweight open-weights LLM (`gemma3:1b` by default) is installed. If not, `upterm` asks for explicit approval (`@agent approve` or `@agent decline`) before installing via Ollama.

While the LLM is enabled, each open terminal pane maintains an ephemeral in-memory `SessionContextMemory` buffer recording user commands, keybindings, directory changes, and compact output summaries. Every 5 seconds the memory inserts a `[TIME +MM:SS]` hint so the model can infer timing and sequence. When the buffer exceeds its byte budget, older entries are trimmed automatically with a cutoff header. Closing a tab or split pane suspends its PTY and session context for a 5-second grace window so `Ctrl+Shift+T` (`Cmd+Shift+T` on macOS) can reopen it in place with scrollback intact; once the 5-second window expires or the application exits, the suspended PTY is terminated and its in-memory context is cleared without writing anything to disk.

Whenever the agent operates the terminal (`cd`, `run`, or `keybind`), `upterm` displays a translucent blue pulsing gradient border around the viewport and checks every command against `guardrailEvaluate`. Destructive force commands (`rm -rf`, `rm -f`, `git push -f`, `git reset --hard`, `Remove-Item -Recurse -Force`, SQL `DROP TABLE`) are blocked, while safe `-f` contexts (`tail -f`, `docker logs -f`, `kubectl logs -f`, `journalctl -f`, `tar -xf`, `docker compose -f`) pass cleanly.

## 4. Multi-Provider Models, Standalone Agent Harness, Auto-Updates, and Unfocused Notifications

### Individual Models and Standalone Harness

Switch between local and cloud models directly inside the terminal or via CLI:

- `@agent models` or `upterm --agent-models`: List all built-in Ollama, OpenAI, Anthropic, Gemini, and standalone harness models plus any live Ollama tags detected locally.
- `@agent provider <ollama|openai|anthropic|gemini|harness>`: Switch active provider and select its default model.
- `@agent model <id>`: Select an individual model (for example `gpt-4.1`, `claude-sonnet-4-5`, `gemini-2.5-flash`, `qwen2.5-coder:7b`, `harness:local`, or prefixed custom IDs such as `openai:my-model`).
- `@agent harness <task>` or `upterm --agent-run "<task>" --harness-only`: Execute key workflows (workspace inspection, git diagnostics, file reading, project search, guardrail-checked shell runs) purely through the standalone agent harness without requiring an external API key.
- `@agent verify` or `upterm --agent-verify`: Run the built-in multi-stage harness and provider codec self-check.

### Startup Auto-Update Popup

On every launch (unless `autoCheckUpdates` is disabled or `UPTERM_NO_UPDATE_CHECK=1`), `upterm` checks GitHub Releases asynchronously in the background. When a newer SemVer release is published and has not been skipped, `upterm` notifies the user with a popup offering **Update Now**, **Later**, or **Skip Version**. Run `upterm --check-update` or `@update` to check on demand.

### Unfocused Window Task Completion Notifications and Sound

When a long-running terminal command (default `notifyMinDurationMs = 3000`) or an agent task completes while the `upterm` window is not focused, `upterm` sends an OS desktop notification and plays a notification sound (`Glass.aiff` via `afplay` + Notification Center on macOS, `notify-send` + `paplay`/`canberra-gtk-play` on Linux, and Windows balloon notification + `SystemSounds` on Windows). Notifications are suppressed whenever the window is already focused. Configure via `@notify [status|on|off|sound on|sound off|min <ms>|test]` or test directly with `upterm --notify-test`.

### Live Shell Control, Powerlevel10k Unicode, Tabbed Settings, Search Bar, and Bottom Agent Split

Control preferences, layout, color, and font dynamically from any running shell via CLI commands (which emit live `OSC 7773;upterm;...` control sequences) or `@` commands:

- **Color & Theme**: `upterm color theme uplight-dark`, `upterm color mode toggle`, `upterm color bg #101216`, `upterm color fg #F4F4F5`, `upterm color reset`.
- **Font & Typography**: `upterm font family "MesloLGS NF"`, `upterm font size 15`, `upterm font line-height 1.45`.
- **Preferences & Overlays**: `upterm pref cursor block`, `upterm pref blink off`, `upterm pref opacity 95`, `upterm pref padding 12`, `upterm pref settings open appearance`, `upterm pref search upterm`.
- **Layout & Bottom Agent Split**: `upterm layout split right`, `upterm layout split down`, `upterm layout tab new`, `upterm layout focus next`, `upterm layout agent open`, `upterm layout agent height 260`.
- **Powerlevel10k Unicode on macOS**: Automatic CoreText Nerd Font (`MesloLGS NF`, `JetBrainsMono NF`, `Hack NF`, `FiraCode NF`, `Symbols Nerd Font`) + `AppleSymbols` + system cascade fallback, pixel-exact procedural Powerline & Powerline Extra (`U+E0B0`..`U+E0BF`, `U+E0D2`, `U+E0D4`), smooth rounded box drawing (`╭─`, `╰─`), and built-in Remix Icon vector fallbacks for core PUA glyphs.
- **1px Hairline UI, Remix Icon Alignment & Live Telemetry Status Bar**: Centered 5-tab Settings window (Theme dropdown + synchronized Slider & Numeric Input controls), Search bar with pixel-accurate 1px caret and Remix Icon Prev/Next/Close buttons, full-width draggable bottom Agent split view, smooth **Tab Drag-to-Reorder** (without dragging the window), and a **26px Bottom Telemetry Status Bar** with live **CPU sparkline**, **MEM range mini-chart**, **Battery range gauge**, and clickable **Agent activity spark bars** (`upterm pref statusbar on|off|toggle`).

See [Plugin Developer Guidelines](./PLUGIN_GUIDELINES.md) to extend `@` commands and hooks, and [Keyboard Shortcuts](./SHORTCUTS.md) for the shortcut reference.
