# upterm Plugin and `@` Command Extension Guidelines

This guide explains how third-party developers can create, scaffold, install, and test both event-driven extensions and custom `@` commands for `upterm`.

## 1. Extension Types and Installation Layout

`upterm` supports two extension capabilities inside a single plugin manifest.

- **Event hooks**: Subscribe to `onOutput` or `onPaste` to parse terminal streams and render inline media cards, YouTube embeds, JSON summaries, or status badges.
- **Custom `@` commands**: Register commands invoked directly from the terminal input line (for example `@calc (12 + 8) * 3` or `@sysinfo`).

Installed plugins live in one folder per plugin under the standard OS configuration directory:

- Linux: `~/.config/upterm/plugins/<plugin-id>/`
- macOS: `~/Library/Application Support/upterm/plugins/<plugin-id>/`
- Windows: `%APPDATA%\upterm\plugins\<plugin-id>\`

## 2. Manifest Schema (`manifest.json`)

Every plugin directory contains a `manifest.json` file alongside its `.up` entry point (legacy `.js` entry points remain supported).

```json
{
  "id": "my-team-tools",
  "name": "My Team Tools",
  "version": "1.0.0",
  "description": "Adds custom @deploycheck command and output cards.",
  "runtime": "upx",
  "entry": "index.up",
  "hooks": ["onOutput"],
  "commands": [
    {
      "name": "deploycheck",
      "usage": "@deploycheck <env>",
      "description": "Inspect deployment status for the target environment."
    }
  ],
  "permissions": ["commands", "render.inline"]
}
```

Follow three rules when authoring manifests:

1. Use lowercase ASCII letters, digits, and hyphens for `id`.
2. Choose lowercase single-word names for `commands[].name` that do not collide with built-in `@` commands (`config`, `theme`, `themes`, `split`, `tab`, `attach`, `ext`, `plugin`, `agent`, `help`).
3. Declare only the minimum permissions your plugin actually uses (`commands`, `render.inline`, `terminal.read`, `network.oembed`).

## 3. Sandboxed `.up` Entry Point (Recommended)

Native `.up` plugins execute inside `upx run --sandbox --max-steps 50000`, which isolates privileged OS/file imports and bounds execution steps. Implement hook functions (`onOutput(text: str) -> str`, `onPaste(text: str) -> str`) returning a JSON array string of blocks, and `onCommand(cmdId: str, argJson: str) -> str` returning a JSON response string:

```up
func onOutput(text: str) -> str {
    return "[]"
}

func onCommand(cmdId: str, argJson: str) -> str {
    if cmdId == "deploycheck" {
        return "{\"ok\":true,\"status\":\"healthy\"}"
    }
    return "{\"ok\":false,\"error\":\"command not found\"}"
}
```

### Legacy JavaScript Compatibility

Existing `.js` plugins (`"entry": "index.js"`) continue to run inside `upkit`'s embedded JavaScript runtime (in-process JavaScriptCore FTL JIT on Linux and macOS, with V8 worker fallback) using `upterm.registerExtension(...)` and `upterm.registerCommand(...)`.

In both runtimes, uncaught errors are isolated by `ExtensionHost` and recorded in `lastError` without interrupting the active terminal session.

## 4. Scaffolding, Installing, and Removing Plugins

You can generate a starter `.up` plugin template or install an existing plugin directory from the CLI or from inside the terminal:

```bash
# Scaffold a starter sandboxed .up @command plugin
./upterm --plugin-scaffold ./my-plugin my-plugin hello

# Static type-check your plugin before installing
upx check ./my-plugin/index.up

# Install a plugin directory into the user plugin store
./upterm --plugin-install ./my-plugin

# Install and invoke from the terminal prompt
@plugin install ./my-plugin
@hello world
```

To unload a plugin and unregister its `@` commands, call `PluginManager.removePlugin(id, extHost, atCommands)`.

## 5. Quality and Security Checklist

Before sharing a plugin with other developers, verify the following points:

- Run `upx check` on your `.up` entry file to verify strict static types.
- Validate command arguments before parsing or formatting output.
- Keep `onOutput` handlers fast and well within the `50000`-step sandbox budget since they execute on live terminal output chunks.
- Reference the built-in examples at [extensions/sysinfo-command/index.up](../extensions/sysinfo-command/index.up) and [extensions/youtube-preview/index.up](../extensions/youtube-preview/index.up) for tested patterns.
