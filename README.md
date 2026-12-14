# upterm (Universal Platform Terminal)

`upterm`은 `upkit` 위에서 동작하는 크로스플랫폼 터미널 애플리케이션입니다. Windows, Linux, macOS에서 동일한 인터페이스로 멀티 탭, 재귀 분할 뷰, 대화형 PTY 셸, 라이트/다크 미니멀 테마, 인라인 미디어 렌더링과 확대 라이트박스, 그리고 자바스크립트 확장 런타임을 제공합니다.

`up` 언어로 네이티브 바이너리를 컴파일하며, `upkit`의 네이티브 브리지를 통해 OS별 가상 터미널(`forkpty`, Windows `ConPTY`)과 내장 고속 자바스크립트 엔진(JavaScriptCore FTL JIT, V8 폴백)을 직접 연동합니다.

## 주요 기능

- **대화형 셸과 크로스플랫폼 프로파일 자동 탐색**: `zsh`, `bash`, `fish`, `sh`, `PowerShell 7`, `Windows PowerShell`, `cmd.exe`, 그리고 설치된 `WSL` 배포판(`wsl.exe -l -q`)을 자동으로 탐색해 바로 새 탭이나 분할 패널로 열 수 있습니다.
- **VT100 / ANSI / TrueColor / OSC 에뮬레이터**: 16색, 256색, 24비트 RGB 색상, 커서 이동과 화면 지우기, 대체 화면 버퍼(`?1049h`/`?1049l`), 브래킷 붙여넣기(`?2004h`), OSC `0`/`2` 제목 갱신, OSC `7` 작업 디렉터리 추적, OSC `8` 하이퍼링크, OSC `1337` 인라인 미디어 프로토콜, 설정 가능한 스크롤백과 증분 검색을 지원합니다.
- **멀티 탭과 재귀 분할 뷰**: 수평 및 수직 중첩 분할, 분할 비율 조절, 활성 패널 전체 화면 확대, 브로드캐스트 입력(활성 탭의 모든 패널에 동시 명령 전송), 키보드 단축키 전환을 제공합니다.
- **미니멀 라이트/다크 테마와 영속 설정**: 그림자를 사용하지 않는 평면 무채색 디자인 시스템(`Sungmin Dark`, `Sungmin Light`, `Up Minimal Dark`, `Up Minimal Light`, `Monochrome Ink`, `Nord Slate`)을 기본 탑재하며, 글꼴 크기, 커서 모양, 스크롤백, 기본 셸, 확장 활성화 상태를 JSON 설정 파일로 저장하고 불러옵니다.
- **인라인 이미지, 오디오, 비디오 렌더링과 확대 라이트박스**: 클립보드에서 이미지나 오디오, 비디오를 붙여넣거나 로컬 미디어 파일을 첨부하면 터미널 스크롤백 내부에 바로 렌더링됩니다. 이미지를 클릭하면 25%에서 400%까지 배율을 조절할 수 있는 평면 라이트박스로 확대할 수 있습니다.
- **자바스크립트 확장 규격과 고속 내장 런타임**: `manifest.json`과 자바스크립트 진입점으로 확장을 작성하면 JavaScriptCore FTL JIT 엔진 위에서 밀리초 미만 지연으로 실행됩니다. 기본 내장된 `youtube-preview` 확장은 출력이나 붙여넣기에서 유튜브 링크를 감지해 시작 시간까지 반영된 인라인 재생 카드를 표시합니다.

## 빠른 시작

먼저 `upkit`의 네이티브 브리지가 빌드되어 있는지 확인한 뒤 `upterm` 테스트, 린트, 빌드를 실행합니다.

```bash
../upkit/native/build_native.sh
up test --coverage tests/
up lint src/ tests/
up build -O2 -o upterm src/main.up
```

빌드된 바이너리는 다음 옵션으로 즉시 확인할 수 있습니다.

```bash
./upterm --profiles
./upterm --check-design
./upterm --eval-ext "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=90"
```

## 문서 안내

| 문서 | 다루는 내용 |
| --- | --- |
| [사용자 및 아키텍처 가이드](./docs/GUIDE.md) | 셸 프로파일, VT100 에뮬레이터, 멀티 탭/분할 뷰, 설정, 인라인 미디어 동작 방식 |
| [자바스크립트 확장 개발 가이드](./docs/EXTENSIONS.md) | `manifest.json` 규격, 훅 목록, `youtube-preview` 구현 구조, 오류 격리 방식 |
| [단축키 레퍼런스](./docs/SHORTCUTS.md) | macOS, Windows, Linux 기본 단축키 매핑표 |

## 라이선스

`upterm`은 Apache License 2.0으로 배포됩니다.
