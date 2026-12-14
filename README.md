<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="360" alt="upterm logo" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="360" alt="upterm logo" />
</p>

<h1 align="center">upterm</h1>

<p align="center">
  A cross-platform terminal built with <code>upkit</code>, supporting multi-tab split views, inline media, <code>.colortheme</code> palettes, <code>@</code> commands, a local LLM agent, and JavaScript plugins.
</p>

`upterm` delivers multi-tab workspaces, recursive split views, interactive PTY shells across Windows, Linux, and macOS, 45 built-in themes plus `.colortheme` support, inline clipboard image/audio/video rendering with click-to-zoom lightbox, `@` special commands, an opt-in local lightweight LLM terminal agent with ephemeral in-memory session context (5-second time hinting and automatic cutoff) and context-aware safety guardrails, and a JavaScript plugin and extension runtime powered by the fastest embedded JS engine.

## Features

- **Interactive PTY Shells & Cross-Platform Profiles**: Auto-discovers `zsh`, `bash`, `fish`, `sh`, `PowerShell 7`, `Windows PowerShell`, `cmd.exe`, and installed `WSL` distributions (`wsl.exe -l -q`) on Windows, Linux, and macOS.
- **Full VT100 / ANSI / TrueColor / OSC Emulator**: Handles 16-color, 256-color, and 24-bit RGB styles, cursor navigation, erase modes, alternate screen buffer (`?1049h`/`?1049l`), bracketed paste (`?2004h`), OSC `0`/`2` titles, OSC `7` working directories, OSC `8` hyperlinks, OSC `1337` inline media signals, configurable scrollback, and incremental search.
- **Multi-Tab & Recursive Split View**: Arbitrary nested horizontal and vertical splits, ratio resizing, active pane zoom, and tab-wide broadcast input.
- **Minimalist Design & 45 Built-In Themes + `.colortheme`**: Zero-shadow flat UI with Light and Dark monochrome themes (`Sungmin Dark/Light`, `Up Minimal Dark/Light`, `Monochrome Ink`, `Nord Slate`) alongside 39 developer classics (`Brogrammer`, `Dracula`, `Tokyo Night`, `One Dark/Light`, `Catppuccin`, `Solarized`, `Gruvbox`, `Monokai Pro`, `GitHub`, `Nord`, `Ayu`, `Rose Pine`, `Kanagawa`, `Everforest`, `Night Owl`, `Cobalt2`, `Vesper`, `SynthWave 84`, `Zenburn`, `Snazzy`, `Cyberpunk`, and more) plus custom `*.colortheme` file loading.
- **Inline Image, Audio, Video & Zoom Lightbox**: Pasting an image, audio clip, or video from the clipboard—or attaching a local file or OSC 1337 payload—renders the media inline inside the terminal scrollback. Clicking an inline image or video opens a 25%–400% zoomable flat lightbox.
- **`@` Special Commands & Local Lightweight LLM Agent**: Built-in `@config`, `@theme`, `@themes`, `@split`, `@tab`, `@attach`, `@ext`, `@plugin`, `@agent`, and `@help` commands plus plugin-registered `@` commands. Any `@ <question>` outside the registered command list offers to install a politically neutral lightweight open-weights local LLM (`gemma3:1b`, `phi4-mini`, or `llama3.2:1b`) after user consent. While active, each terminal session keeps an ephemeral in-memory activity timeline (user commands, keybindings, working directory changes, and 5-second `[TIME +MM:SS]` hints with automatic size cutoff) that is discarded when the session closes and passed to the agent for accurate inference. The agent operates behind a context-aware safety guardrail (blocking destructive `rm -rf`, `git push -f`, and SQL `DROP` while allowing `tail -f`, `docker logs -f`, and `tar -xf`), highlighted by a soft translucent blue pulsing gradient border around the viewport.
- **JavaScript Extensions & Drop-In `@` Command Plugins**: Runs JavaScript hooks and custom `@` commands on in-process JavaScriptCore FTL JIT (with V8 fallback). Ships with `youtube-preview`, `json-inspector`, `git-status`, and the sample `@sysinfo` / `@calc` command plugin.

## Quick Start

Build the native bridge, run all tests with coverage, lint the source tree, and build release binaries into `dist/`:

```bash
../upkit/native/build_native.sh
up test --coverage tests/
up lint src/ tests/
./scripts/build_dist.sh
```

Run the compiled Linux or Windows binary directly:

```bash
./dist/linux-x64/upterm --profiles
./dist/linux-x64/upterm --themes
./dist/linux-x64/upterm --load-colortheme themes/brogrammer.colortheme
./dist/linux-x64/upterm --at "@config"
./dist/linux-x64/upterm --at "@calc (12 + 8) * 3"
./dist/linux-x64/upterm --guardrail "rm -rf /tmp/x"
./dist/linux-x64/upterm --guardrail "tail -f /var/log/app.log"
./dist/linux-x64/upterm --eval-ext "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=90"
```

## Documentation

| Document | Contents |
| --- | --- |
| [User & Architecture Guide](./docs/GUIDE.md) | Module architecture, PTY shells, WSL/PowerShell integration, inline media, and persistent settings |
| [Extensions Guide](./docs/EXTENSIONS.md) | Extension manifest, hooks, YouTube preview architecture, and fault isolation |
| [Plugin Developer Guidelines](./docs/PLUGIN_GUIDELINES.md) | Building, scaffolding, installing, and testing third-party `@` command and hook plugins |
| [Keyboard Shortcuts](./docs/SHORTCUTS.md) | Default macOS, Windows, and Linux shortcut table |

## License

`upterm` is released under the Apache License 2.0.
