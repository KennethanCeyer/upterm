<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="360" alt="upterm logo" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="360" alt="upterm logo" />
</p>

<p align="center">
  A cross-platform terminal built with <a href="https://github.com/KennethanCeyer/upkit"><code>upkit</code></a>, supporting multi-tab split views, inline media, <code>.colortheme</code> palettes, <code>@</code> commands, a local LLM agent, and JavaScript plugins.
</p>

<p align="center">
  <a href="https://github.com/KennethanCeyer/upterm/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/KennethanCeyer/upterm/ci.yml?branch=main&style=flat&label=CI&labelColor=222222" alt="CI" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/releases"><img src="https://img.shields.io/github/v/release/KennethanCeyer/upterm?style=flat&label=release&labelColor=222222&color=555555" alt="Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/KennethanCeyer/upterm?style=flat&label=license&labelColor=222222&color=555555" alt="License" /></a>
  <a href="https://github.com/KennethanCeyer/up"><img src="https://img.shields.io/badge/built%20with-up-555555?style=flat&labelColor=222222" alt="Built with up" /></a>
</p>

`upterm` delivers multi-tab workspaces, recursive split views, interactive [PTY](https://en.wikipedia.org/wiki/Pseudoterminal) shells across Windows, Linux, and macOS, 88 built-in themes plus `.colortheme` support, inline clipboard image/audio/video rendering with click-to-zoom lightbox, `@` special commands, an opt-in local lightweight LLM terminal agent with ephemeral in-memory session context (5-second time hinting and automatic cutoff) and context-aware safety guardrails, and a JavaScript plugin and extension runtime built on [`upkit`](https://github.com/KennethanCeyer/upkit) and [`up`](https://github.com/KennethanCeyer/up).

## Features

- **Interactive PTY Shells & Cross-Platform Profiles**: Auto-discovers `zsh`, `bash`, `fish`, `sh`, [PowerShell](https://github.com/PowerShell/PowerShell) 7, Windows PowerShell, `cmd.exe`, and installed [WSL](https://github.com/microsoft/WSL) distributions (`wsl.exe -l -q`) on Windows, Linux, and macOS.
- **Full VT100 / ANSI / TrueColor / OSC Emulator**: Handles [VT100](https://en.wikipedia.org/wiki/VT100), [ANSI](https://en.wikipedia.org/wiki/ANSI_escape_code) 16-color, 256-color, and [24-bit TrueColor](https://en.wikipedia.org/wiki/ANSI_escape_code#24-bit) RGB styles, cursor navigation, erase modes, alternate screen buffer (`?1049h`/`?1049l`), [bracketed paste](https://en.wikipedia.org/wiki/Bracketed-paste) (`?2004h`), [OSC](https://en.wikipedia.org/wiki/ANSI_escape_code#OSC_(Operating_System_Command)_sequences) `0`/`2` titles, OSC `7` working directories, OSC `8` hyperlinks, OSC `1337` inline media signals, configurable scrollback, and incremental search.
- **Multi-Tab & Recursive Split View**: Arbitrary nested horizontal and vertical splits, ratio resizing, active pane zoom, and tab-wide broadcast input.
- **Minimalist Design & 88 Built-In Themes + `.colortheme`**: Zero-shadow flat UI with Light and Dark monochrome themes (`Mono Dark/Light`, `Up Minimal Dark/Light`, `Monochrome Ink`, `Nord Slate`) alongside 82 developer classics (`Brogrammer`, `Dracula`, `Tokyo Night`, `One Dark/Light`, `Catppuccin`, `Solarized`, `Gruvbox`, `Monokai Pro/Classic`, `GitHub`, `Nord`, `Ayu`, `Rose Pine`, `Kanagawa`, `Everforest`, `Night Owl`, `Cobalt2`, `Vesper`, `Oxocarbon`, `Poimandres`, `Flexoki`, `Alabaster`, `PaperColor`, `Cyberdream`, `Campbell`, `Ubuntu`, `SynthWave 84`, `Zenburn`, `Snazzy`, `Cyberpunk`, and more) plus custom `*.colortheme` file loading.
- **Inline Image, Audio, Video & Zoom Lightbox**: Pasting an image, audio clip, or video from the clipboard—or attaching a local file or OSC 1337 payload—renders the media inline inside the terminal scrollback. Clicking an inline image or video opens a 25%–400% zoomable flat lightbox.
- **`@` Special Commands & Local Lightweight LLM Agent**: Built-in `@config`, `@theme`, `@themes`, `@split`, `@tab`, `@attach`, `@ext`, `@plugin`, `@agent`, and `@help` commands plus plugin-registered `@` commands. Any `@ <question>` outside the registered command list offers to install a lightweight open-weights local LLM ([Gemma 3](https://en.wikipedia.org/wiki/Gemma_(language_model)) `gemma3:1b`, [Phi-4 Mini](https://en.wikipedia.org/wiki/Phi_(language_model)) `phi4-mini`, or [Llama 3.2](https://en.wikipedia.org/wiki/Llama_(language_model)) `llama3.2:1b`) after user consent. While active, each terminal session keeps an ephemeral in-memory activity timeline (user commands, keybindings, working directory changes, and 5-second `[TIME +MM:SS]` hints with automatic size cutoff) that is discarded when the session closes and passed to the agent for accurate inference. The agent operates behind a context-aware safety guardrail (blocking destructive `rm -rf`, `git push -f`, and SQL `DROP` while allowing `tail -f`, `docker logs -f`, and `tar -xf`), highlighted by a soft translucent blue pulsing gradient border around the viewport.
- **JavaScript Extensions & Drop-In `@` Command Plugins**: Runs JavaScript hooks and custom `@` commands on in-process [JavaScriptCore](https://en.wikipedia.org/wiki/WebKit#JavaScriptCore) FTL JIT (with [V8](https://github.com/v8/v8) fallback). Ships with `youtube-preview`, `json-inspector`, `git-status`, and the sample `@sysinfo` / `@calc` command plugin.

## Installation

Install `upterm`, its [`upkit`](https://github.com/KennethanCeyer/upkit) native runtime bridge, bundled themes, and extensions in one command with `curl` or `wget` (requires [`up`](https://github.com/KennethanCeyer/up), [Zig](https://github.com/ziglang/zig), and `git`):

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

With `wget`:

```bash
wget -qO- https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

To customize install paths or pin a tag, set `UPTERM_INSTALL_DIR` or `UPTERM_REF` (for example `curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | UPTERM_REF=v0.1.0 sh`).

## Quick Start

To build from source manually, clone `upkit` and `upterm` side by side, build the `upkit` native bridge, run the tests and linter, and compile `upterm`:

```bash
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
./upkit/native/build_native.sh
cd upterm
up test tests/
up lint src/ tests/
up build -O2 -o upterm src/main.up
```

Run the compiled binary directly:

```bash
./upterm --profiles
./upterm --themes
./upterm --load-colortheme themes/brogrammer.colortheme
./upterm --at "@config"
./upterm --at "@calc (12 + 8) * 3"
./upterm --guardrail "rm -rf /tmp/x"
./upterm --guardrail "tail -f /var/log/app.log"
./upterm --eval-ext "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=90"
```

## Documentation

| Document | Contents |
| --- | --- |
| [User & Architecture Guide](./docs/GUIDE.md) | Module architecture, PTY shells, WSL/PowerShell integration, inline media, and persistent settings |
| [Extensions Guide](./docs/EXTENSIONS.md) | Extension manifest, hooks, YouTube preview architecture, and fault isolation |
| [Plugin Developer Guidelines](./docs/PLUGIN_GUIDELINES.md) | Building, scaffolding, installing, and testing third-party `@` command and hook plugins |
| [Keyboard Shortcuts](./docs/SHORTCUTS.md) | Default macOS, Windows, and Linux shortcut table |

## Security and Limitations

> [!WARNING]
> **Local LLM agent execution and guardrails are best-effort and cannot be guaranteed.** Language models can misunderstand context, hallucinate flags, or produce incorrect shell commands. Always inspect proposed commands and maintain appropriate OS-level protections.

Keep the following boundaries in mind when using `upterm`:

- **Heuristic safety guardrails:** Built-in guardrails (`@agent config`, destructive-command detection) use pattern matching and command-context heuristics. They cannot guarantee blocking every destructive command, obfuscated shell sequence, privilege escalation, or unintended side effect.
- **Ephemeral session context:** While the local agent is enabled, recent pane commands and terminal output are buffered in memory to provide context to the local model. Avoid invoking `@` on panes containing credentials, API keys, or sensitive data.
- **Third-party plugins and extensions:** JavaScript extensions and `@` plugins run in-process with access to terminal output hooks and registered commands. Review third-party plugin sources before installing them.
- **Environment responsibility and liability:** Security depends on your host OS configuration, user permissions, local model setup, and operational discipline. `upterm` is built on the experimental `up` toolchain and is provided as-is without warranty or liability for unintended command execution, data loss, or system damage.

## License

`upterm` is released under the [Apache License 2.0](LICENSE).
