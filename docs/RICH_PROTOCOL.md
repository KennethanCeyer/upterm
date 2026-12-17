# Rich Output and Interactive Widget Bridge Protocol

`upterm` includes a generalized, Clean Architecture rich-output and widget bridge (`src/rich/`) that upgrades any console tool, REPL, or notebook (including `upnote`) to web-grade inline charts, tables, media, syntax-highlighted code, and controllable interactive widgets.

## Clean Architecture Layers

The bridge separates wire protocols, rendering policies, and terminal emulator adapters into 3 strict layers:

1. **Domain Layer (`src/rich/protocol.up`)**: Defines immutable protocol entities (`RichEnvelope`, `RichWidgetSpec`, `RichInteractionEvent`) and parsers for `OSC 7770`, `OSC 7771`, and `OSC 7772`. It has zero UI or PTY dependencies.
2. **Application Layer (`src/rich/registry.up`)**: Manages `RichRendererRegistry`, priority-based MIME resolution (exact match and `prefix/*` wildcards), dual HTML and ANSI output adapters, and built-in syntax highlighting (`highlightCodeHtml`, `highlightCodeAnsi`).
3. **Interface Adapter Layer (`src/rich/bridge.up` + `src/vt/emulator.up`)**: Connects `VtEmulator` OSC signals and stdout `UPNOTE_MIME:` streams to `RichBridge`, maintains live widget state, renders pane HTML overlays, and queues `OSC 7772` feedback frames for child PTY stdin.

## Wire Specification

Any child process written in `up`, Python, Rust, Go, or shell can emit rich views and receive user interactions over standard terminal I/O:

| Channel | Direction | Sequence Format | Purpose |
| --- | --- | --- | --- |
| `OSC 7770` | Process -> `upterm` | `\x1b]7770;<json>\x07` | Emit a rich MIME output (`up.plot`, `up.data`, `up.num`, `up.audio`, `up.image`, `up.ml`, code, HTML, SVG) |
| `OSC 7771` | Process -> `upterm` | `\x1b]7771;<json>\x07` | Declare an interactive control (`slider`, `range`, `select`, `checkbox`, `toggle`, `text`, `number`, `button`, `tabs`) |
| `OSC 7772` | `upterm` -> Process | `\x1b]7772;<json>\x07\n` | Deliver user interaction events (`widget_change`, `button_click`, `cell_run`, `table_sort`) back to child stdin |

### Built-In Ecosystem MIME Types

| MIME Type | Producer | Rendered Capability |
| --- | --- | --- |
| `application/vnd.up.plot+json` | `up.plot` | Interactive vector SVG with hover series metadata |
| `application/vnd.up.table+json` | `up.data` | Structured DataFrame table with typed columns |
| `application/vnd.up.tensor+json` | `up.num` | Array shape, dtype, summary stats, and matrix view |
| `application/vnd.up.audio+json` | `up.audio` | Waveform SVG, sample rate metadata, and playback |
| `application/vnd.up.image+json` | `up.image` | Zoomable raster preview and channel histogram |
| `application/vnd.up.ml+json` | `up.ml` | Loss/accuracy curves, confusion matrix, and layer telemetry |
| `application/vnd.up.code+json` | `upnote` / CLIs | Syntax-highlighted code cards (`up`, `python`, `rust`, `sql`, `js`, `ts`) |

## Extending with Custom Renderers and Widgets

### 1. Emitting a Custom Rich Output from Any CLI

Print an `OSC 7770` frame to stdout with a custom MIME type:

```bash
printf '\033]7770;{"mime":"application/vnd.up.code+json","title":"Query","lang":"sql","code":"SELECT region, SUM(rev) FROM sales GROUP BY region"}\007'
```

### 2. Emitting an Interactive Widget and Handling Feedback

Declare a slider with `OSC 7771`:

```bash
printf '\033]7771;{"widgetId":"alpha","kind":"slider","label":"Smoothing","value":"0.35","min":0.05,"max":0.95,"step":0.05,"cellId":"c1"}\007'
```

When a user drags the slider in `upterm`, `upterm` writes a line back to your process stdin:

```text
\x1b]7772;{"type":"widget_change","targetId":"alpha","value":"0.50","cellId":"c1"}\x07
```

### 3. Registering a Custom MIME Renderer Plugin in `upterm`

Register a custom MIME handler or prefix wildcard on `RichBridge` or `RichRendererRegistry` with a higher priority integer:

```up
import { RichBridge } from rich.bridge

func registerCustomPlugins(bridge: RichBridge) {
    bridge.registerRenderer("application/vnd.acme.molecule+json", "3D Molecule Viewer", 200, true)
    bridge.registerRenderer("application/vnd.acme.*", "Acme Fallback Viewer", 60, false)
}
```
