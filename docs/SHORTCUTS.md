# upterm 단축키 레퍼런스

`upterm`은 `upkit`의 `ShortcutRegistry`를 사용해 운영체제별 주 제어 키를 자동으로 맞춥니다. 내부 정의의 `Mod` 키는 macOS에서 `Cmd`, Windows와 Linux에서 `Ctrl`로 동작합니다.

| 기능 | 액션 식별자 | macOS | Windows / Linux | 스코프 |
| --- | --- | --- | --- | --- |
| 새 터미널 탭 열기 | `tab:new` | `Cmd+T` | `Ctrl+T` | `global` |
| 활성 패널 또는 탭 닫기 | `pane:close` | `Cmd+W` | `Ctrl+W` | `global` |
| 오른쪽으로 패널 분할 | `pane:splitRight` | `Cmd+D` | `Ctrl+D` | `terminal` |
| 아래쪽으로 패널 분할 | `pane:splitDown` | `Cmd+Shift+D` | `Ctrl+Shift+D` | `terminal` |
| 활성 패널 확대/복원 | `pane:zoom` | `Cmd+Shift+Enter` | `Ctrl+Shift+Enter` | `terminal` |
| 커맨드 팔레트 열기/닫기 | `palette:toggle` | `Cmd+K` | `Ctrl+K` | `global` |
| 설정 드로어 열기/닫기 | `settings:toggle` | `Cmd+,` | `Ctrl+,` | `global` |
| 터미널 내 텍스트 검색 | `search:toggle` | `Cmd+F` | `Ctrl+F` | `terminal` |
| 라이트/다크 테마 전환 | `theme:toggleMode` | `Cmd+Shift+L` | `Ctrl+Shift+L` | `global` |
| 브로드캐스트 입력 전환 | `broadcast:toggle` | `Cmd+Shift+B` | `Ctrl+Shift+B` | `terminal` |

단축키 해석은 현재 활성 스코프(`terminal`, `settings` 등)를 먼저 검사하고 일치하는 항목이 없을 때 `global` 스코프를 조회합니다.
