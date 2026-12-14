# upterm User and Architecture Guide

This guide explains how `upterm` connects interactive PTY shells, VT100 emulation, multi-tab split workspaces, `.colortheme` palettes, inline media, `@` commands, and the opt-in local LLM agent.

## 1. Module Layout

`upterm` depends on `upkit` via `upkg.toml` (`upkit = "../upkit"`) and separates its terminal logic into focused modules:

- `src/vt/emulator.up`: Byte-level ANSI, CSI, SGR (16, 256, and 24-bit RGB), alternate screen, bracketed paste, and OSC (`0`, `2`, `7`, `8`, `1337`) emulator with bounded scrollback and search.
- `src/shell/profiles.up`: Automatic discovery of `zsh`, `bash`, `fish`, `sh`, `PowerShell 7`, `Windows PowerShell`, `cmd.exe`, and `WSL` distributions.
- `src/pty/session.up`: Non-blocking PTY session wrapper connecting `upkit`'s `NativeHost` (`forkpty` and Windows `ConPTY`) with `VtEmulator`.
- `src/workspace/manager.up`: Multi-tab and arbitrary recursive horizontal/vertical split-pane tree with zoom and broadcast input.
- `src/media/inline_media.up`: Clipboard image, audio, and video rendering, local file attachment, OSC 1337 inline media, YouTube embeds, and 25% to 400% zoom lightbox.
- `src/commands/at_commands.up`: `@` special command router (`@config`, `@theme`, `@themes`, `@split`, `@tab`, `@attach`, `@ext`, `@plugin`, `@agent`, `@help`, plugin `@` commands, and `@ <question>` agent fallback).
- `src/agent/guardrail.up`, `src/agent/session_memory.up`, `src/agent/llm_agent.up`: Opt-in politically neutral local lightweight LLM (`gemma3:1b`, `phi4-mini`, `llama3.2:1b`), ephemeral in-memory session timeline with 5-second `[TIME +MM:SS]` hints and automatic size cutoff, and context-aware safety guardrails.
- `src/extensions/host.up` and `src/extensions/plugin_manager.up`: Fast embedded JS extension host and drop-in third-party plugin manager.

## 2. Themes and `.colortheme` Support

`upterm` ships with 88 built-in themes covering flat monochrome themes (`mono-dark`, `mono-light`, `up-minimal-dark`, `up-minimal-light`, `monochrome-ink`, `nord-slate`) and widely used developer palettes (`brogrammer`, `dracula`, `tokyo-night`, `one-dark`, `catppuccin-mocha`, `solarized-dark`, `gruvbox-dark`, `monokai-pro`, `github-dark`, `nord`, `ayu-dark`, `rose-pine`, `kanagawa`, `everforest-dark`, `night-owl`, `vesper`, `oxocarbon-dark`, `poimandres`, `flexoki-dark`, `alabaster`, `papercolor-dark`, `cyberdream`, `campbell`, `ubuntu`, `zenburn`, `snazzy`, `cyberpunk`, and more).

You can switch themes with `@theme brogrammer` or load any custom `.colortheme` file with `@theme path/to/custom.colortheme`.

## 3. Local Lightweight LLM Agent, Session Context, and Guardrails

Typing `@ <question>` when the token is not a registered `@` command checks whether a local lightweight open-weights LLM (`gemma3:1b` by default) is installed. If not, `upterm` asks for explicit approval (`@agent approve` or `@agent decline`) before installing via Ollama.

While the LLM is enabled, each open terminal pane maintains an ephemeral in-memory `SessionContextMemory` buffer recording user commands, keybindings, directory changes, and compact output summaries. Every 5 seconds the memory inserts a `[TIME +MM:SS]` hint so the model can infer timing and sequence. When the buffer exceeds its byte budget, older entries are trimmed automatically with a cutoff header, and closing the pane immediately frees the buffer without writing anything to disk.

Whenever the agent operates the terminal (`cd`, `run`, or `keybind`), `upterm` displays a translucent blue pulsing gradient border around the viewport and checks every command against `guardrailEvaluate`. Destructive force commands (`rm -rf`, `rm -f`, `git push -f`, `git reset --hard`, `Remove-Item -Recurse -Force`, SQL `DROP TABLE`) are blocked, while safe `-f` contexts (`tail -f`, `docker logs -f`, `kubectl logs -f`, `journalctl -f`, `tar -xf`, `docker compose -f`) pass cleanly.

See [Plugin Developer Guidelines](./PLUGIN_GUIDELINES.md) to extend `@` commands and hooks, and [Keyboard Shortcuts](./SHORTCUTS.md) for the shortcut reference.
