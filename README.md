<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="64" alt="upterm icon" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="64" alt="upterm icon" />
</p>

<h1 align="center">upterm</h1>

<p align="center">
  A minimalist cross-platform terminal with nested splits, 88 live themes, inline media, a local LLM agent, and native IME support.
</p>

<p align="center">
  <a href="https://upterm.uplang.dev"><img src="https://img.shields.io/badge/website-upterm.uplang.dev-555555?style=flat&labelColor=222222" alt="Website" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/KennethanCeyer/upterm/ci.yml?branch=main&style=flat&label=CI&labelColor=222222" alt="CI" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/releases"><img src="https://img.shields.io/github/v/release/KennethanCeyer/upterm?style=flat&label=release&labelColor=222222&color=555555" alt="Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/KennethanCeyer/upterm?style=flat&label=license&labelColor=222222&color=555555" alt="License" /></a>
  <a href="https://github.com/KennethanCeyer/up"><img src="https://img.shields.io/badge/built%20with-up-555555?style=flat&labelColor=222222" alt="Built with up" /></a>
</p>

<p align="center">
  <img src="./docs/assets/hero_dark.webp#gh-dark-mode-only" width="840" alt="upterm live macOS Retina feature tour: nested splits, tabbed settings and themes, bottom agent split, and search with live telemetry (dark)" />
  <img src="./docs/assets/hero_light.webp#gh-light-mode-only" width="840" alt="upterm live macOS Retina feature tour: nested splits, tabbed settings and themes, bottom agent split, and search with live telemetry (light)" />
</p>

## Install

Download native installers (`.dmg` for macOS Apple Silicon & Intel, `.msi` & `.zip` for Windows, `.deb` & `.tar.gz` for Linux `x86_64` & `aarch64`) from [upterm.uplang.dev/downloads](https://upterm.uplang.dev/downloads) or [GitHub Releases](https://github.com/KennethanCeyer/upterm/releases), or install a prebuilt release binary directly:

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
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | UPTERM_VERSION=v0.1.0 UPTERM_INSTALL_DIR=~/.local/bin sh
```

Build manually from source alongside [`upkit`](https://github.com/KennethanCeyer/upkit) using the standalone [`up` v0.3.0](https://uplang.dev/install) toolchain (pinned via `[toolchain] up = "0.3.0"` in [`upkg.toml`](./upkg.toml); embedded LLVM 18 + LLD 18 requires zero external Zig or C compiler):

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/up/v0.3.0/install.sh | UP_VERSION=v0.3.0 sh
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
cd upterm
up build -O3 -o upterm src/main.up
```

</details>

For step-by-step macOS `.dmg` installation screenshots, Gatekeeper and SmartScreen handling, Authenticode signing, SHA-256 checksums, and user-scoped Windows/Linux installers, see the [Installation and Security Guide](./docs/INSTALL.md).

## Quick Start

Launch the native desktop window directly, or control themes, fonts, preferences, and split layouts live from your shell:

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

Each capture below is recorded directly from the native `upterm` desktop window with the live Settings drawer open across built-in themes.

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

Expand any section below to view a recording captured directly from the native `upterm` desktop window.

<details>
<summary>Tabs, drag-to-reorder, nested split panes, and live telemetry status bar</summary>

Open multiple shell profiles (`zsh`, `bash`, `fish`, [PowerShell](https://github.com/PowerShell/PowerShell), [WSL](https://github.com/microsoft/WSL)), switch tabs with `Alt+1..9`, **drag tabs smoothly to reorder** without moving the window, split via `Cmd+D` / `Cmd+Shift+D`, and monitor real-time **CPU sparkline**, **MEM range mini-chart**, **Battery gauge**, and clickable **Agent activity spark** in the 1px-hairline bottom status bar—with every UI icon aligned to **Remix Icon v4.6**.

<img src="./docs/assets/feat_split_dark.webp#gh-dark-mode-only" width="760" alt="Tabs and nested split panes" />
<img src="./docs/assets/feat_split_light.webp#gh-light-mode-only" width="760" alt="Tabs and nested split panes" />

</details>

<details>
<summary>88+ built-in themes and tabbed Settings window (Dropdown + Sliders)</summary>

Open the dedicated tabbed **Settings** window (`Cmd+,` / `Ctrl+,` or gear button) with five focused tabs (**General**, **Appearance**, **Typography**, **Layout**, **Agent**), a searchable **Theme dropdown** (including UpLight Dark/Light/Dusk/Paper, Mono Dark/Light, Brogrammer, Dracula, Tokyo Night, Nord, Catppuccin), and synchronized **Slider + Numeric Input** controls for font size, line height, opacity, padding, and scrollback.

<img src="./docs/assets/feat_themes_dark.webp#gh-dark-mode-only" width="760" alt="Tabbed Settings window with Theme dropdown and sliders" />
<img src="./docs/assets/feat_themes_light.webp#gh-light-mode-only" width="760" alt="Tabbed Settings window with Theme dropdown and sliders" />

</details>

<details>
<summary>Full-width bottom Agent split, @ commands, and safety guardrail</summary>

Toggle the spacious **full-width bottom Agent split** (`Cmd+Shift+A` / `Ctrl+Shift+A`, toolbar sparkle icon, or `upterm layout agent open`) with a draggable 1px split divider, inline prompt input, and context-aware safety guardrail blocking destructive commands like `rm -rf` while allowing safe flags such as `tail -f`.

<img src="./docs/assets/feat_agent_dark.webp#gh-dark-mode-only" width="760" alt="Full-width bottom Agent split and safety guardrail" />
<img src="./docs/assets/feat_agent_light.webp#gh-light-mode-only" width="760" alt="Full-width bottom Agent split and safety guardrail" />

</details>

<details>
<summary>Inline media preview, smart image links, and command search</summary>

Pure local image path lines (single or comma/space-separated paths) render inline directly in the terminal, while image paths mixed with text stay clickable without shifting lines, showing a floating hover preview above the cursor and opening a zoomable overlay lightbox on click. Open the bottom-docked command history search with `Ctrl+Shift+F`.

<img src="./docs/assets/feat_media_dark.webp#gh-dark-mode-only" width="760" alt="Inline media preview and fuzzy command search" />
<img src="./docs/assets/feat_media_light.webp#gh-light-mode-only" width="760" alt="Inline media preview and fuzzy command search" />

</details>

<details>
<summary>Powerlevel10k Unicode, Native IME, and Search bar with caret & close button</summary>

Render Powerlevel10k prompts seamlessly on macOS, Linux, and Windows with CoreText Nerd Font / `MesloLGS NF` fallback, pixel-exact Powerline & Powerline Extra separators (``, ``, ``, ``), rounded box drawing (`╭─`, `╰─`), CJK IME composition, and an upgraded `Cmd+F` / `Ctrl+F` search bar with a visible 1px text cursor, match counter, Prev/Next controls, and explicit close button.

<img src="./docs/assets/feat_ime_dark.webp#gh-dark-mode-only" width="760" alt="Powerlevel10k Unicode, native IME composition, and search bar" />
<img src="./docs/assets/feat_ime_light.webp#gh-light-mode-only" width="760" alt="Powerlevel10k Unicode, native IME composition, and search bar" />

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
