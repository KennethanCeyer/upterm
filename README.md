<p align="center">
  <img src="./docs/assets/logo_dark.svg#gh-dark-mode-only" width="64" alt="upterm icon" />
  <img src="./docs/assets/logo_light.svg#gh-light-mode-only" width="64" alt="upterm icon" />
</p>

<h1 align="center">upterm</h1>

<p align="center">
  A minimalist cross-platform terminal with 88 themes, inline media, <code>@</code> commands, a local LLM agent, and JavaScript plugins.
</p>

<p align="center">
  <a href="https://github.com/KennethanCeyer/upterm/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/KennethanCeyer/upterm/ci.yml?branch=main&style=flat&label=CI&labelColor=222222" alt="CI" /></a>
  <a href="https://github.com/KennethanCeyer/upterm/releases"><img src="https://img.shields.io/github/v/release/KennethanCeyer/upterm?style=flat&label=release&labelColor=222222&color=555555" alt="Release" /></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/KennethanCeyer/upterm?style=flat&label=license&labelColor=222222&color=555555" alt="License" /></a>
  <a href="https://github.com/KennethanCeyer/up"><img src="https://img.shields.io/badge/built%20with-up-555555?style=flat&labelColor=222222" alt="Built with up" /></a>
</p>

<p align="center">
  <img src="./docs/assets/hero_dark.webp#gh-dark-mode-only" width="760" alt="upterm live demo" />
  <img src="./docs/assets/hero_light.webp#gh-light-mode-only" width="760" alt="upterm live demo" />
</p>

## Install

Requires [`up`](https://github.com/KennethanCeyer/up), [Zig](https://github.com/ziglang/zig), and `git`.

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

<details>
<summary>Other install options (wget, custom path, build from source)</summary>

With `wget`:

```bash
wget -qO- https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | sh
```

Pin a release or choose another directory:

```bash
curl -fsSL https://raw.githubusercontent.com/KennethanCeyer/upterm/main/install.sh | UPTERM_REF=v0.1.0 UPTERM_INSTALL_DIR=~/.local/bin sh
```

Build manually from source alongside [`upkit`](https://github.com/KennethanCeyer/upkit):

```bash
git clone https://github.com/KennethanCeyer/upkit.git
git clone https://github.com/KennethanCeyer/upterm.git
./upkit/native/build_native.sh
cd upterm
up test tests/
up lint src/ tests/
up build -O2 -o upterm src/main.up
```

</details>

## Quick Start

Launch the desktop terminal window directly, or run commands from your existing shell:

```bash
upterm
upterm --profiles
upterm --themes
```

## Features

Expand any section below to view the command and a live recording of `upterm`.

<details>
<summary>Cross-platform shell profiles</summary>

Automatically discovers installed shells across Linux, macOS, and Windows, including `zsh`, `bash`, `fish`, [PowerShell](https://github.com/PowerShell/PowerShell), `cmd.exe`, and [WSL](https://github.com/microsoft/WSL) distributions.

```bash
upterm --profiles
```

<img src="./docs/assets/feat_profiles_dark.webp#gh-dark-mode-only" width="760" alt="Cross-platform shell profiles" />
<img src="./docs/assets/feat_profiles_light.webp#gh-light-mode-only" width="760" alt="Cross-platform shell profiles" />

</details>

<details>
<summary>88 built-in themes and .colortheme palettes</summary>

Switch between flat monochrome palettes (`mono-dark`, `mono-light`, `up-dark`, `up-light`), 82 developer classics (`brogrammer`, `dracula`, `tokyo-night`, `nord`, `catppuccin`, `gruvbox`), or custom `.colortheme` files.

```bash
upterm --load-colortheme themes/brogrammer.colortheme
upterm --themes
```

<img src="./docs/assets/feat_themes_dark.webp#gh-dark-mode-only" width="760" alt="88 built-in themes and .colortheme palettes" />
<img src="./docs/assets/feat_themes_light.webp#gh-light-mode-only" width="760" alt="88 built-in themes and .colortheme palettes" />

</details>

<details>
<summary>@ special commands and JavaScript plugins</summary>

Use built-in `@` commands (`@config`, `@theme`, `@split`, `@tab`, `@attach`, `@ext`, `@plugin`, `@agent`) or drop in custom JavaScript commands such as `@sysinfo` and `@calc`.

```bash
upterm --at "@help"
upterm --at "@calc (12 + 8) * 3"
```

<img src="./docs/assets/feat_at_dark.webp#gh-dark-mode-only" width="760" alt="@ special commands and JavaScript plugins" />
<img src="./docs/assets/feat_at_light.webp#gh-light-mode-only" width="760" alt="@ special commands and JavaScript plugins" />

</details>

<details>
<summary>Local LLM agent and context-aware safety guardrail</summary>

Ask `@ <question>` with an opt-in local model ([Gemma 3](https://en.wikipedia.org/wiki/Gemma_(language_model)), [Phi-4 Mini](https://en.wikipedia.org/wiki/Phi_(language_model)), or [Llama 3.2](https://en.wikipedia.org/wiki/Llama_(language_model))). The guardrail blocks destructive commands such as `rm -rf` while allowing safe flags such as `tail -f`.

```bash
upterm --guardrail "rm -rf /tmp/x"
upterm --guardrail "tail -f /var/log/app.log"
```

<img src="./docs/assets/feat_guardrail_dark.webp#gh-dark-mode-only" width="760" alt="Local LLM agent and safety guardrail" />
<img src="./docs/assets/feat_guardrail_light.webp#gh-light-mode-only" width="760" alt="Local LLM agent and safety guardrail" />

</details>

<details>
<summary>JavaScript extensions and inline media preview</summary>

Run in-process JavaScript extensions (such as YouTube previews, JSON inspection, and Git status) and scaffold new `@` command plugins in one command.

```bash
upterm --eval-ext "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=90"
upterm --plugin-scaffold ./my-plugin hello @hello
```

<img src="./docs/assets/feat_ext_dark.webp#gh-dark-mode-only" width="760" alt="JavaScript extensions and plugin scaffolding" />
<img src="./docs/assets/feat_ext_light.webp#gh-light-mode-only" width="760" alt="JavaScript extensions and plugin scaffolding" />

</details>

## Guides

- [User & Architecture Guide](./docs/GUIDE.md): shells, split views, inline media lightbox, and settings
- [Extensions Guide](./docs/EXTENSIONS.md): extension hooks and built-in previews
- [Plugin Developer Guidelines](./docs/PLUGIN_GUIDELINES.md): building and installing `@` command plugins
- [Keyboard Shortcuts](./docs/SHORTCUTS.md): default shortcuts for macOS, Windows, and Linux

> [!WARNING]
> **Review agent commands and third-party plugins before running them.** Local LLM suggestions and heuristic safety guardrails are best-effort and cannot guarantee blocking every destructive command. Avoid invoking `@` on panes containing secrets or credentials, and inspect third-party JavaScript plugins before installation.

## License

Released under the [Apache License 2.0](LICENSE).
