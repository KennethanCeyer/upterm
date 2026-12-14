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

Every plugin directory contains a `manifest.json` file alongside its JavaScript entry point.

```json
{
  "id": "my-team-tools",
  "name": "My Team Tools",
  "version": "1.0.0",
  "description": "Adds custom @deploycheck command and output cards.",
  "entry": "index.js",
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

## 3. JavaScript Entry Point

Plugins run inside `upkit`'s embedded JavaScript runtime (in-process JavaScriptCore FTL JIT on Linux and macOS, with V8 worker fallback). The host injects the global `upterm` object before evaluating your script.

```javascript
upterm.registerExtension('my-team-tools', {
  onOutput(payload) {
    return [];
  }
});

upterm.registerCommand('my-team-tools', 'deploycheck', 'Check deployment', (ctx) => {
  const env = (ctx && ctx.args ? ctx.args : 'staging').trim();
  return { ok: true, env: env, status: 'healthy' };
});
```

Command handlers return a string or a JSON-serializable object. Any uncaught exception is isolated by `ExtensionHost` and recorded in `lastError` without interrupting the active terminal session.

## 4. Scaffolding, Installing, and Removing Plugins

You can generate a starter template or install an existing plugin directory from the CLI or from inside the terminal:

```bash
# Scaffold a starter @command plugin
./upterm --plugin-scaffold ./my-plugin my-plugin hello

# Install a plugin directory into the user plugin store
./upterm --plugin-install ./my-plugin

# Install and invoke from the terminal prompt
@plugin install ./my-plugin
@hello world
```

To unload a plugin and unregister its `@` commands, call `PluginManager.removePlugin(id, extHost, atCommands)`.

## 5. Quality and Security Checklist

Before sharing a plugin with other developers, verify the following points:

- Validate `ctx.args` before passing values to external commands or evaluators.
- Keep `onOutput` handlers fast (under 1 ms) since they execute on live terminal output chunks.
- Reference the built-in examples at [extensions/sysinfo-command/index.js](../extensions/sysinfo-command/index.js) and [extensions/youtube-preview/index.js](../extensions/youtube-preview/index.js) for tested patterns.
