<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="64" alt="upterm icon" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="64" alt="upterm icon" />
</p>

<h1 align="center">upterm</h1>

<p align="center">
  A minimalist cross-platform terminal with nested splits, 88 live themes, inline media, a local LLM agent, and native IME support.
</p>

<p align="center">
  <a href="https://github.com/KennethanCeyer/upterm/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/KennethanCeyer/upterm/ci.yml?branch=main&style=flat&label=CI&labelColor=222222" alt="CI" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/releases"><img src="https://img.shields.io/github/v/release/KennethanCeyer/upterm?style=flat&label=release&labelColor=222222&color=555555" alt="Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/KennethanCeyer/upterm?style=flat&label=license&labelColor=222222&color=555555" alt="License" /></a>
  <a href="https://github.com/KennethanCeyer/up"><img src="https://img.shields.io/badge/built%20with-up-555555?style=flat&labelColor=222222" alt="Built with up" /></a>
</p>

<p align="center">
  <img src="./docs/assets/hero_dark.webp#gh-dark-mode-only" width="760" alt="upterm native desktop window demo" />
  <img src="./docs/assets/hero_light.webp#gh-light-mode-only" width="760" alt="upterm native desktop window demo" />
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

Build manually from source alongside [`upkit`](https://github.com/KennethanCeyer/upkit) (requires [`up`](https://github.com/KennethanCeyer/up), [Zig](https://github.com/ziglang/zig), and `git`):

```bash
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
cd upterm
up test tests/
up lint src/ tests/
up build -O2 -o upterm src/main.up
```

</details>

For platform-specific security verification, Authenticode code signing, SmartScreen handling, SHA-256 checksums, and user-scoped Windows/Linux installers, see the [Installation and Security Guide](./docs/INSTALL.md).

## Quick Start

Launch the native desktop window directly, or list detected shells and themes from your shell:

```bash
upterm
upterm --profiles
upterm --themes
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
<summary>Tabs, nested split panes, and drag-to-split</summary>

Open multiple shell profiles (`zsh`, `bash`, `fish`, [PowerShell](https://github.com/PowerShell/PowerShell), [WSL](https://github.com/microsoft/WSL)), switch tabs with `Alt+1..9`, and drag any tab or split header to arrange horizontal and vertical panes with inactive-pane dimming.

<img src="./docs/assets/feat_split_dark.webp#gh-dark-mode-only" width="760" alt="Tabs and nested split panes" />
<img src="./docs/assets/feat_split_light.webp#gh-light-mode-only" width="760" alt="Tabs and nested split panes" />

</details>

<details>
<summary>88 built-in themes and live Settings drawer</summary>

Open the right Settings drawer (`...`) to preview 88 built-in palettes including `mono-dark`, `mono-light`, `brogrammer`, `dracula`, `tokyo-night`, `nord`, `catppuccin`, and `gruvbox`, or load custom `.colortheme` files.

<img src="./docs/assets/feat_themes_dark.webp#gh-dark-mode-only" width="760" alt="88 built-in themes and live Settings drawer" />
<img src="./docs/assets/feat_themes_light.webp#gh-light-mode-only" width="760" alt="88 built-in themes and live Settings drawer" />

</details>

<details>
<summary>Inline @ commands, local LLM agent, and safety guardrail</summary>

Type `@` for inline command autocomplete or ask a local model ([Gemma 3](https://en.wikipedia.org/wiki/Gemma_(language_model)), [Phi-4 Mini](https://en.wikipedia.org/wiki/Phi_(language_model)), or [Llama 3.2](https://en.wikipedia.org/wiki/Llama_(language_model))). The floating Agent HUD and aura highlight active runs while the guardrail blocks destructive commands such as `rm -rf`.

<img src="./docs/assets/feat_agent_dark.webp#gh-dark-mode-only" width="760" alt="Inline @ commands, local LLM agent, and safety guardrail" />
<img src="./docs/assets/feat_agent_light.webp#gh-light-mode-only" width="760" alt="Inline @ commands, local LLM agent, and safety guardrail" />

</details>

<details>
<summary>Inline media preview, smart image links, and command search</summary>

Pure local image path lines (single or comma/space-separated paths) render inline directly in the terminal, while image paths mixed with text stay clickable without shifting lines, showing a floating hover preview above the cursor and opening a zoomable overlay lightbox on click. Open the bottom-docked command history search with `Ctrl+Shift+F`.

<img src="./docs/assets/feat_media_dark.webp#gh-dark-mode-only" width="760" alt="Inline media preview and fuzzy command search" />
<img src="./docs/assets/feat_media_light.webp#gh-light-mode-only" width="760" alt="Inline media preview and fuzzy command search" />

</details>

<details>
<summary>Native IME composition and Unicode search</summary>

Type multibyte [IME](https://en.wikipedia.org/wiki/Input_method) scripts such as Korean, Japanese, and Chinese with inline preedit underlines directly at the cursor, and search terminal history with `Ctrl+F` match highlighting.

<img src="./docs/assets/feat_ime_dark.webp#gh-dark-mode-only" width="760" alt="Native IME composition and Unicode search" />
<img src="./docs/assets/feat_ime_light.webp#gh-light-mode-only" width="760" alt="Native IME composition and Unicode search" />

</details>

## Guides

- [User & Architecture Guide](./docs/GUIDE.md): shells, split views, inline media lightbox, and settings
- [Extensions Guide](./docs/EXTENSIONS.md): sandboxed `.up` (`upx`) & JS extension hooks and built-in previews
- [Plugin Developer Guidelines](./docs/PLUGIN_GUIDELINES.md): building and installing sandboxed `.up` (`upx`) & JS `@` command plugins
- [Keyboard Shortcuts](./docs/SHORTCUTS.md): default shortcuts for macOS, Windows, and Linux

> [!WARNING]
> **Review agent commands and third-party plugins before running them.** Local LLM suggestions and heuristic safety guardrails are best-effort and cannot guarantee blocking every destructive command. Avoid invoking `@` on panes containing secrets or credentials, and inspect third-party plugins before installation.

## Code signing policy

Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

- **Committers and reviewers**: [@KennethanCeyer](https://github.com/KennethanCeyer)
- **Approvers**: [@KennethanCeyer](https://github.com/KennethanCeyer)
- **Privacy policy**: This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.

## License

Released under the [Apache License 2.0](LICENSE).
