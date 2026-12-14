# upterm 자바스크립트 확장 개발 가이드

`upterm`은 터미널 출력 해석, 붙여넣기 감지, 커맨드 팔레트 명령 추가, 인라인 리치 카드 렌더링을 자바스크립트로 확장할 수 있는 공식 확장 규격을 제공합니다. 작성한 확장은 `upkit`의 `FastJsRuntime`을 통해 프로세스 내부 JavaScriptCore FTL JIT 엔진(또는 폴백 V8 워커)에서 실행됩니다.

## 1. 확장 디렉터리 구조와 `manifest.json`

하나의 확장은 독립 디렉터리에 `manifest.json`과 진입 스크립트(예: `index.js`)를 두어 구성합니다.

```json
{
  "id": "youtube-preview",
  "name": "YouTube Inline Preview",
  "version": "1.0.0",
  "description": "터미널 출력이나 붙여넣기에서 유튜브 링크를 감지해 인라인 플레이어 카드를 표시합니다.",
  "entry": "index.js",
  "hooks": ["onOutput", "onPaste"],
  "permissions": ["render.inline", "terminal.read", "commands"]
}
```

각 필드의 역할은 다음과 같습니다.

- `id`: 확장을 구분하는 고유 문자열입니다. 설정 파일의 `disabledExtensions` 목록에서 확장을 끌 때 이 값을 사용합니다.
- `entry`: `manifest.json` 기준 상대 경로로 지정하는 자바스크립트 진입 파일입니다.
- `hooks`: 확장이 구독할 이벤트 목록입니다. 현재 `onOutput`과 `onPaste`를 지원하며, 등록되지 않은 훅은 호출하지 않아 실행 비용을 줄입니다.
- `permissions`: 확장이 요구하는 권한 목록(`render.inline`, `terminal.read`, `commands`, `network.oembed`)을 명시합니다.

## 2. 런타임 전역 API (`upterm`)

확장 스크립트가 로드되면 전역 객체 `upterm`이 주입됩니다.

- `upterm.registerExtension(id, handlers)`: `onOutput(payload)` 또는 `onPaste(payload)` 핸들러를 등록합니다. `payload`에는 `{ paneId, text }` 객체가 전달됩니다.
- `upterm.registerCommand(extId, cmdId, title, fn)`: 커맨드 팔레트나 CLI에서 호출할 수 있는 확장 명령을 등록합니다.

핸들러가 반환하는 객체 또는 객체 배열은 `ExtensionBlock`으로 변환됩니다.

```javascript
{
  kind: 'youtube',      // 'youtube' | 'json' | 'badge' | 'card'
  title: '카드 제목',
  subtitle: '보조 설명',
  url: '원본 링크',
  videoId: 'dQw4w9WgXcQ',
  startSec: 90,
  embedUrl: 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?start=90',
  thumbnailUrl: 'https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg'
}
```

`kind`가 `youtube`이고 `embedUrl`이 비어 있지 않으면 `UptermApp`이 해당 패널의 `InlineMediaManager`에 임베드 카드를 자동 첨부합니다. 사용자는 카드를 클릭해 라이트박스 모달에서 크게 열 수 있습니다.

## 3. 기본 내장 확장

`extensions/` 디렉터리에는 세 가지 참조 확장이 포함되어 있습니다.

1. `extensions/youtube-preview`: `youtube.com/watch?v=...`, `youtu.be/...`, `youtube.com/shorts/...`, `youtube.com/live/...` URL과 `t=1m30s` 또는 `t=90` 타임스탬프를 파싱하고 중복 영상 ID를 제거한 뒤 인라인 유튜브 미리보기 카드를 반환합니다.
2. `extensions/json-inspector`: 터미널 출력에 구조화된 JSON 객체 줄이 나타나면 키 개수와 상위 키 목록을 요약 카드로 표시합니다.
3. `extensions/git-status`: `git status` 출력에서 브랜치 이름과 변경 여부를 추출해 상태 배지 블록을 생성합니다.

## 4. 오류 격리와 비활성화

확장 스크립트 내부에서 예외가 발생하더라도 `FastJsRuntime`이 예외를 문자열로 포착해 `ExtensionHost.lastError`에 기록하고 나머지 확장과 터미널 세션을 정상 유지합니다. 특정 확장을 끄고 싶을 때는 `ExtensionHost.setEnabled(id, false)`를 호출하거나 `config.json`의 `disabledExtensions` 배열에 해당 확장 `id`를 추가하면 됩니다.

기본 단축키 구성은 [단축키 레퍼런스](./SHORTCUTS.md)에서 확인할 수 있습니다.
