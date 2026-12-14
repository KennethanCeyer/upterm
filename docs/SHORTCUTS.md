# upterm Keyboard Shortcuts

`upterm` uses `upkit`'s `ShortcutRegistry` so the `Mod` modifier maps automatically to `Cmd` on macOS and `Ctrl` on Windows and Linux.

| Action | Action ID | macOS | Windows / Linux | Scope |
| --- | --- | --- | --- | --- |
| New terminal tab | `tab:new` | `Cmd+T` | `Ctrl+T` | `global` |
| Close active pane or tab | `pane:close` | `Cmd+W` | `Ctrl+W` | `global` |
| Split pane right | `pane:splitRight` | `Cmd+D` | `Ctrl+D` | `terminal` |
| Split pane down | `pane:splitDown` | `Cmd+Shift+D` | `Ctrl+Shift+D` | `terminal` |
| Toggle active pane zoom | `pane:zoom` | `Cmd+Shift+Enter` | `Ctrl+Shift+Enter` | `terminal` |
| Toggle command palette | `palette:toggle` | `Cmd+K` | `Ctrl+K` | `global` |
| Toggle settings drawer | `settings:toggle` | `Cmd+,` | `Ctrl+,` | `global` |
| Find in terminal | `search:toggle` | `Cmd+F` | `Ctrl+F` | `terminal` |
| Toggle Light/Dark theme | `theme:toggleMode` | `Cmd+Shift+L` | `Ctrl+Shift+L` | `global` |
| Toggle broadcast input | `broadcast:toggle` | `Cmd+Shift+B` | `Ctrl+Shift+B` | `terminal` |
