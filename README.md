<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="64" alt="upterm icon" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="64" alt="upterm icon" />
</p>

<h1 align="center">upterm</h1>

<p align="center">
  A minimalist cross-platform terminal with nested splits, 88 themes, inline media previews, a local LLM assistant, and system IME support.
</p>

<p align="center">
  <a href="https://upterm.uplang.dev"><img src="https://img.shields.io/badge/website-upterm.uplang.dev-555555?style=flat&labelColor=222222" alt="Website" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/KennethanCeyer/upterm/ci.yml?branch=main&style=flat&label=CI&labelColor=222222" alt="CI" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/releases"><img src="https://img.shields.io/github/v/release/KennethanCeyer/upterm?style=flat&label=release&labelColor=222222&color=555555" alt="Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/KennethanCeyer/upterm?style=flat&label=license&labelColor=222222&color=555555" alt="License" /></a>
  <a href="https://github.com/KennethanCeyer/up"><img src="https://img.shields.io/badge/built%20with-up-555555?style=flat&labelColor=222222" alt="Built with up" /></a>
</p>

<p align="center">
  <img src="./docs/assets/hero_dark.webp#gh-dark-mode-only" width="840" alt="upterm feature tour: nested splits, tabbed settings and themes, bottom agent split, and search with live telemetry (dark)" />
  <img src="./docs/assets/hero_light.webp#gh-light-mode-only" width="840" alt="upterm feature tour: nested splits, tabbed settings and themes, bottom agent split, and search with live telemetry (light)" />
</p>

## Install

Download an installer (`.dmg` for macOS Apple Silicon and Intel, `.msi` for Windows, `.deb` for Linux) or portable archive (`.tar.gz`, `.zip`) from [upterm.uplang.dev/downloads](https://upterm.uplang.dev/downloads) or [GitHub Releases](https://github.com/KennethanCeyer/upterm/releases), or run the install script:

macOS / Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.ps1 | iex
```

<details>
<summary>Other install options (wget, pin version, build from source)</summary>

With `wget`:

```bash
wget -qO- https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

Pin a release or choose another directory:

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | UPTERM_VERSION=latest UPTERM_INSTALL_DIR=~/.local/bin sh
```

Build manually from source alongside [`upkit`](https://github.com/KennethanCeyer/upkit) using the standalone [`up` v0.5.16](https://uplang.dev/install) toolchain (pinned via `[toolchain] up = "0.5.16"` in [`upkg.toml`](./upkg.toml); embedded LLVM 18 + LLD 18 requires zero external Zig or C compiler):

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/up/v0.5.16/install.sh | UP_VERSION=v0.5.16 sh
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
cd upterm
up build -O3 -o upterm src/main.up
```

</details>

For step-by-step macOS `.dmg` installation screenshots, Gatekeeper and SmartScreen handling, Authenticode signing, SHA-256 checksums, and user-scoped Windows/Linux installers, see the [Installation and Security Guide](./docs/INSTALL.md).

## Quick Start

Launch `upterm` directly, or update themes, fonts, preferences, and split layouts live from your shell:

```bash
upterm
upterm --profiles
upterm --themes

# Live shell control (updates running upterm window immediately via OSC 7773)
upterm color theme uplight-light
upterm font family "MesloLGS NF"
upterm font size 15
upterm pref opacity 95
upterm pref statusbar on
upterm pref settings open appearance
upterm layout split right
upterm layout agent open
```

## Theme Previews

Captured directly from `upterm` with the Settings drawer open across built-in themes.

| Mono Dark | Mono Light |
| --- | --- |
| ![upterm Mono Dark theme](./docs/assets/theme_mono_dark.webp) | ![upterm Mono Light theme](./docs/assets/theme_mono_light.webp) |

| Tokyo Night | Dracula |
| --- | --- |
| ![upterm Tokyo Night theme](./docs/assets/theme_tokyo_night.webp) | ![upterm Dracula theme](./docs/assets/theme_dracula.webp) |

| Catppuccin Mocha | Nord |
| --- | --- |
| ![upterm Catppuccin Mocha theme](./docs/assets/theme_catppuccin_mocha.webp) | ![upterm Nord theme](./docs/assets/theme_nord.webp) |

## Features

Expand any section below to view recordings captured directly from `upterm`.

<details>
<summary>Tabs, drag-to-reorder, nested split panes, and live telemetry status bar</summary>

Open multiple shell profiles (`zsh`, `bash`, `fish`, [PowerShell](https://github.com/PowerShell/PowerShell), [WSL](https://github.com/microsoft/WSL)), switch tabs with `Alt+1..9`, drag tabs to reorder without moving the window, split via `Cmd+D` / `Cmd+Shift+D`, and monitor live CPU, memory, battery, and agent activity in the bottom status bar.

<img src="./docs/assets/feat_split_dark.webp#gh-dark-mode-only" width="760" alt="Tabs and nested split panes" />
<img src="./docs/assets/feat_split_light.webp#gh-light-mode-only" width="760" alt="Tabs and nested split panes" />

</details>

<details>
<summary>88 built-in themes and tabbed Settings window</summary>

Open the **Settings** window (`Cmd+,` / `Ctrl+,` or gear button) with 5 tabs (**General**, **Appearance**, **Typography**, **Layout**, **Agent**), a searchable theme dropdown (including UpLight Dark/Light/Dusk/Paper, Mono Dark/Light, Brogrammer, Dracula, Tokyo Night, Nord, and Catppuccin), and slider plus numeric controls for font size, line height, opacity, padding, and scrollback.

<img src="./docs/assets/feat_themes_dark.webp#gh-dark-mode-only" width="760" alt="Tabbed Settings window with Theme dropdown and sliders" />
<img src="./docs/assets/feat_themes_light.webp#gh-light-mode-only" width="760" alt="Tabbed Settings window with Theme dropdown and sliders" />

</details>

<details>
<summary>Bottom Agent split, @ commands, and safety guardrail</summary>

Toggle the full-width bottom **Agent** split (`Cmd+Shift+A` / `Ctrl+Shift+A`, toolbar sparkle icon, or `upterm layout agent open`) with a draggable divider, inline prompt input, and a safety check that blocks destructive commands like `rm -rf` while allowing safe flags such as `tail -f`.

<img src="./docs/assets/feat_agent_dark.webp#gh-dark-mode-only" width="760" alt="Full-width bottom Agent split and safety guardrail" />
<img src="./docs/assets/feat_agent_light.webp#gh-light-mode-only" width="760" alt="Full-width bottom Agent split and safety guardrail" />

</details>

<details>
<summary>Inline media preview, image links, and command search</summary>

Lines containing local image paths render inline in the terminal, while image paths mixed with text stay clickable without shifting layout, showing a hover preview above the cursor and opening a zoomable lightbox on click. Open command history search with `Ctrl+Shift+F`.

<img src="./docs/assets/feat_media_dark.webp#gh-dark-mode-only" width="760" alt="Inline media preview and fuzzy command search" />
<img src="./docs/assets/feat_media_light.webp#gh-light-mode-only" width="760" alt="Inline media preview and fuzzy command search" />

</details>

<details>
<summary>Powerlevel10k Unicode, IME composition, and search bar</summary>

Render Powerlevel10k prompts on macOS, Linux, and Windows with CoreText Nerd Font / `MesloLGS NF` fallback, Powerline separators (``, ``, ``, ``), rounded box drawing (`╭─`, `╰─`), CJK IME composition, and a `Cmd+F` / `Ctrl+F` search bar with a visible text caret, match counter, Prev/Next controls, and close button.

<img src="./docs/assets/feat_ime_dark.webp#gh-dark-mode-only" width="760" alt="Powerlevel10k Unicode, IME composition, and search bar" />
<img src="./docs/assets/feat_ime_light.webp#gh-light-mode-only" width="760" alt="Powerlevel10k Unicode, IME composition, and search bar" />

</details>

## Guides

- [Installation & Verification Guide](./docs/INSTALL.md): step-by-step macOS `.dmg` walkthrough with captures, Windows `.msi`, Linux `.deb`, and SHA-256 verification
- [User & Architecture Guide](./docs/GUIDE.md): shells, split views, inline media lightbox, and settings
- [UpStudio ModuleBus Integration](./docs/UPSTUDIO_MODULE.md): mounting `builtin.upterm-pane` with multi-shell dock tabs and inline media preview
- [Extensions Guide](./docs/EXTENSIONS.md): sandboxed `.up` (`upx`) & JS extension hooks and built-in previews
- [Plugin Developer Guidelines](./docs/PLUGIN_GUIDELINES.md): building and installing sandboxed `.up` (`upx`) & JS `@` command plugins
- [Keyboard Shortcuts](./docs/SHORTCUTS.md): default shortcuts for macOS, Windows, and Linux

> [!WARNING]
> **Review agent commands and third-party plugins before running them.** Local LLM suggestions and heuristic safety guardrails are best-effort and cannot guarantee blocking every destructive command. Avoid invoking `@` on panes containing secrets or credentials, and inspect third-party plugins before installation.

## License

Released under the [Apache License 2.0](LICENSE).
