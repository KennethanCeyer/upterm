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
| Find in terminal | `Cmd+F` / `Ctrl+F` | Floating search bar with visible 1px cursor, match counter, Prev/Next (`Shift+Enter` / `Enter`), and explicit Close (`×`) button |
| Toggle Full-Width Bottom Agent Split | `Cmd+Shift+A` / `Ctrl+Shift+A` | Opens or closes the spacious full-width bottom Agent split with a draggable 1px top divider |
| Fuzzy command search (fzf style) | `Ctrl+Shift+F` | Ranks previous commands by subsequence fuzzy match (`Enter` runs selection) |
| Accept live auto-suggestion | `Right Arrow` or `End` | Accepts the ghost completion suffix shown after the cursor |
| Open URL or local file path | `Ctrl+Click` | Launches web URLs in the default browser and opens local paths with the OS handler |

## Appearance, Settings Window, and Live Shell Control

| Action | Shortcut / Command | Notes |
| --- | --- | --- |
| Open Tabbed Settings Window | `Cmd+,` / `Ctrl+,` or Settings icon | Centered 5-tab Settings window (General, Appearance, Typography, Layout, Agent) with Theme Dropdown and synchronized Slider + Numeric Input controls |
| Toggle Light and Dark mode | `Cmd+Shift+L` / `Ctrl+Shift+L` | Switches between UpLight/Mono Dark and Light pairs |
| Increase or decrease font size | `Cmd+=` / `Cmd+-` (`Ctrl+=` / `Ctrl+-`) | Adjusts terminal font size between `9 px` and `36 px` |
| Reset font size | `Cmd+0` / `Ctrl+0` | Resets terminal font size to the default `14 px` |
| Live shell control (Theme / Color) | `upterm color theme <id>` / `bg <#hex>` / `fg <#hex>` | Changes active palette or colors live in the running terminal via OSC 7773 |
| Live shell control (Font) | `upterm font family "<name>"` / `size <px>` / `line-height <1.4>` | Changes font family, size, or line height live from your shell |
| Live shell control (Preferences) | `upterm pref cursor <bar\|block\|underline>` / `opacity <40..100>` / `padding <4..28>` | Updates preferences, opens a Settings tab (`pref settings open appearance`), or triggers search live |
| Live shell control (Layout) | `upterm layout split <right\|down>` / `tab new` / `agent <open\|close\|height>` | Controls split panes, tabs, and bottom Agent split directly from the shell |
| Clear screen | `Cmd+K` / `Ctrl+L` | Clears the active shell viewport |
| Dismiss active overlay | `Esc` | Closes open Dropdown, Settings Window, Search Bar, Agent focus, Clipboard History, or Lightbox |
