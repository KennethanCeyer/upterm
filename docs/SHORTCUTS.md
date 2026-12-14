# upterm Keyboard Shortcuts and Interactions

`upterm` binds tabs, split panes, selection, clipboard history, search, fuzzy command history, auto-suggestion, and inline `@` IntelliSense commands directly in the native Win32 and Linux GTK3+Cairo runtimes.

## Tabs and Split Panes

| Action | Shortcut | Notes |
| --- | --- | --- |
| New terminal tab | `Ctrl+T` | Opens the current default shell in your home directory |
| Reopen closed tab or split pane | `Ctrl+Shift+T` (`Cmd+Shift+T` on macOS) | Restores the most recently closed tab or split pane within the 5-second suspend grace period, keeping its live PTY, scrollback, and split layout intact |
| Jump to tab 1 through 9 | `Alt+1` through `Alt+9` | Holding `Alt` displays numbered hint badges (`1` through `9`) directly on each tab |
| Next or previous tab | `Ctrl+Tab` / `Ctrl+Shift+Tab` | Cycles forward or backward through open tabs |
| Close active pane or tab | `Ctrl+W` | Suspends the focused split pane (or the tab when only one pane remains) for 5 seconds before terminating its PTY and freeing session memory |
| Split pane right | `Ctrl+D` | Splits the active tab horizontally |
| Split pane down | `Ctrl+Shift+D` | Splits the active tab vertically |
| Move focus across split panes | `Alt+Arrow` | Moves keyboard focus between split panes in the active tab |
| Toggle split pane zoom | `Ctrl+Shift+Enter` | Maximizes the active split pane to fill the terminal viewport, or restores the split layout |
| Dock tab into horizontal or vertical split | Drag tab into pane Left, Right, Top, or Bottom edge | Displays a translucent blue drop-zone preview and docks the live PTY into a split view |
| Re-dock or promote split pane | Drag split pane top grip bar | Moves a pane to another side, swaps on center, or promotes it to a tab when dropped on the titlebar |
| Tear off tab or split pane into new window | Drag tab or split pane outside the window | Detaches the running PTY into a brand-new native window without restarting the shell |
| Merge tabs or panes across windows | Drag tab or split pane into another `upterm` window | Drops onto the target titlebar to merge tabs, or onto a pane edge to split across windows |
| Switch default shell | Right-click OS icon beside `+` | Opens the styled Default Shell menu and updates the default shell immediately |

## Selection, Copy, Paste, and Clipboard History

| Action | Shortcut | Notes |
| --- | --- | --- |
| Select text and inline images | Mouse drag or `Shift+Arrow` | Highlights both terminal cells and cursor-anchored inline images |
| Copy selection | `Alt+C`, `Ctrl+Insert`, or Right-click | Copies selected text and multiple inline images into the clipboard and history |
| Paste text or images | `Alt+V`, `Ctrl+V`, `Shift+Insert`, or Right-click | Pastes text or inserts rounded-box cropped images right at the cursor |
| Open Clipboard History | `Alt+Shift+V` | Displays recent text and multi-image entries with newest at the top |
| Remove inline image (WYSIWYG) | `Backspace` or `Delete` | Removes the cursor-adjacent inline rounded image cleanly |
| Zoom inline image | Click inline image | Opens the native Lightbox (`25%` to `400%` via scroll wheel, `Esc` to close) |

## Inline `@` IntelliSense and Local Agent

| Action | Shortcut | Notes |
| --- | --- | --- |
| Activate inline `@` mode | Type `@` as the first non-whitespace character | Runs as an overlay above the terminal without advancing the underlying shell line |
| Navigate `@` suggestions | `Up Arrow` / `Down Arrow` | Moves selection across `@agent`, `@agent config`, `@config`, `@theme <id>`, `@split`, `@tab`, and `@ <question>` |
| Accept `@` suggestion | `Tab` or `Right Arrow` | Completes the highlighted command or theme name inline at the cursor |
| Run `@` command | `Enter` | Executes the inline `@` command and clears `@...` cleanly without sending Enter to the shell |
| Activate Local LLM Agent | `@agent` or `@ <question>` | Opens the interactive model selector (`gemma3:1b`, `gemma3:4b`, `llama3.2:1b`, `llama3.2:3b`, `phi4-mini`) and responsibility terms |
| Configure Agent Guardrails | `@agent config` | Toggles force/recursive block, database drop block, external network block, and execution permissions |
| Cancel inline `@` or HUD | `Esc` or `Backspace` past `@` | Dismisses inline `@`, consent modal, config dialog, or streaming agent HUD |

## Search, Fuzzy History, Auto-Suggestion, and Links

| Action | Shortcut | Notes |
| --- | --- | --- |
| Find in terminal | `Ctrl+F` | Highlights all matches across the pane (`Enter` next, `Shift+Enter` previous) |
| Fuzzy command search (fzf style) | `Ctrl+Shift+F` | Ranks previous commands by subsequence fuzzy match (`Enter` runs selection) |
| Accept live auto-suggestion | `Right Arrow` or `End` | Accepts the ghost completion suffix shown after the cursor |
| Open URL or local file path | `Ctrl+Click` | Launches web URLs in the default browser and opens local paths with the OS handler |

## Appearance, Font Size, and Terminal Control

| Action | Shortcut | Notes |
| --- | --- | --- |
| Open Settings drawer | `Ctrl+,` or click `...` | Scrollable Theme dropdown (45 built-in + `.colortheme`), App Icon, font size, and shortcuts |
| Toggle Light and Dark mode | `Ctrl+Shift+L` | Switches between Mono Dark and Mono Light |
| Increase or decrease font size | `Ctrl+=` / `Ctrl+-` | Adjusts terminal font size between `10 px` and `28 px` |
| Reset font size | `Ctrl+0` | Resets terminal font size to the default `13 px` |
| Clear screen | `Ctrl+L` | Clears the active shell viewport |
| Dismiss active overlay | `Esc` | Closes inline `@`, Theme dropdown, Search, Clipboard History, fzf, Settings, or Lightbox |
