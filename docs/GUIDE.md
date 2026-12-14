# upterm 사용자 및 아키텍처 가이드

이 가이드는 `upterm`의 내부 구조와 주요 기능의 동작 방식을 모듈 단위로 설명합니다. 터미널 출력이 PTY에서 화면으로 전달되는 경로, Windows와 WSL 환경에서의 셸 통합, 인라인 미디어 처리, 설정 영속화 절차를 차례대로 확인할 수 있습니다.

## 1. 전체 모듈 구성

`upterm`은 `upkg.toml`에서 `upkit = "../upkit"`을 로컬 의존성으로 선언해 `upkit`의 레이아웃, 위젯, 테마, 네이티브 호스트 모듈을 직접 가져다 씁니다. 애플리케이션 내부는 여섯 개 영역으로 나뉩니다.

- `src/vt/emulator.up`: 바이트 단위 상태 머신으로 ANSI/CSI/OSC 시퀀스를 해석하고 화면 버퍼와 스크롤백을 갱신합니다.
- `src/shell/profiles.up`: 실행 중인 운영체제와 WSL 환경에 맞춰 설치된 셸 실행 파일과 배포판 목록을 수집합니다.
- `src/pty/session.up`: `upkit`의 `NativeHost` PTY 세션과 `VtEmulator`를 연결해 논블로킹 읽기, 쓰기, 브래킷 붙여넣기, 창 크기 동기화를 수행합니다.
- `src/workspace/manager.up`: 멀티 탭과 재귀 `SplitNode` 트리를 관리하며 패널 분할, 닫기, 확대, 브로드캐스트 대상을 계산합니다.
- `src/media/inline_media.up`: 클립보드 페이로드, 로컬 파일, OSC 1337 시퀀스, 확장 임베드 카드를 통합 관리하고 라이트박스 확대 상태를 제어합니다.
- `src/extensions/host.up`: 자바스크립트 확장 매니페스트를 로드하고 고속 내장 자바스크립트 런타임에서 훅과 명령을 실행합니다.

이 여섯 모듈은 `src/app/upterm_app.up`의 `UptermApp` 클래스에서 하나로 조합되어 `upkit` 위젯 트리로 렌더링됩니다.

## 2. 셸 프로파일과 WSL / PowerShell 통합

`ShellProfileManager.discover()`는 시작 시 시스템 경로를 검사해 사용 가능한 셸 프로파일을 자동으로 등록합니다.

- Linux와 macOS에서는 `zsh`, `bash`, `fish`, `pwsh`, `sh`를 순서대로 확인하며 현재 환경 변수 `SHELL`에 맞춰 기본 프로파일을 선택합니다.
- Windows와 WSL 환경에서는 `Windows PowerShell`, `PowerShell 7`, `cmd.exe`를 등록하고, `wsl.exe -l -q`의 UTF-16LE 출력을 정제해 설치된 모든 WSL 배포판을 `wsl-<배포판명>` 프로파일로 자동 생성합니다.

생성된 프로파일은 탭 생성이나 분할 창 생성 시 프로파일 식별자만 넘겨 바로 실행할 수 있습니다.

## 3. 멀티 탭, 재귀 분할 뷰, 브로드캐스트 입력

각 탭(`WorkspaceTab`)은 루트 `SplitNode`를 보유합니다. 활성 패널에서 수평(`SplitAxis.Horizontal`) 또는 수직(`SplitAxis.Vertical`) 분할을 호출하면 해당 단말 노드가 두 자식 노드를 가진 분기 노드로 교체됩니다. 분할 깊이에 제한이 없으며, 분할된 패널 중 하나를 닫으면 남은 형제 노드가 상위 분기를 자연스럽게 대체해 빈 영역이 남지 않습니다.

여러 서버나 셸에 동일한 명령을 동시에 보내야 할 때는 `broadcast:toggle`을 켭니다. 브로드캐스트가 켜지면 `WorkspaceManager.broadcastTargets()`가 현재 탭의 모든 패널 식별자를 반환하고, `UptermApp.sendInput()`이 각 PTY 세션에 입력을 동시에 전달합니다.

## 4. 인라인 이미지, 오디오, 비디오와 확대 라이트박스

`upterm`은 텍스트 붙여넣기와 미디어 붙여넣기를 MIME 타입 기준으로 분기합니다.

1. 클립보드에 이미지(`image/png`, `image/jpeg`, `image/webp`, `image/gif`, `image/svg+xml`)가 들어 있으면 `InlineMediaManager.attachFromClipboard`가 활성 패널의 현재 줄 위치에 `uiImageView` 카드를 등록합니다.
2. 오디오(`audio/wav`, `audio/mpeg`, `audio/ogg`, `audio/flac`)는 재생 컨트롤이 포함된 `uiAudioPlayer` 카드로, 비디오(`video/mp4`, `video/webm`, `video/quicktime`)는 `uiVideoPlayer` 카드로 렌더링됩니다.
3. 로컬 파일 경로를 직접 첨부할 때는 `attachMediaFile(path)`를 사용하며, 셸 스크립트나 외부 도구에서는 `OSC 1337;File=name=...;mime=...:<base64>` 시퀀스를 출력해 동일한 인라인 미디어 파이프라인을 호출할 수 있습니다.
4. 인라인 이미지나 비디오 카드를 클릭하면 `lightbox:open:<id>` 액션이 실행되어 전체 화면 평면 라이트박스가 열리고, `zoomIn`과 `zoomOut`으로 25% 단위 확대와 축소를 제어할 수 있습니다.

## 5. 테마와 영속 설정

설정은 플랫폼별 표준 설정 디렉터리(`~/.config/upterm/config.json`, `%APPDATA%\upterm\config.json`, `~/Library/Application Support/upterm/config.json`)에 JSON 형식으로 저장됩니다. 설정 파일을 불러올 때 `UptermSettings.normalize()`가 글꼴 크기(9~36), 투명도(0.4~1.0), 스크롤백 줄 수(200~100000), 커서 스타일(`block`, `bar`, `underline`), 테마 식별자를 검증하고 범위 밖의 값을 안전하게 보정합니다.

확장 기능 작성 방법과 유튜브 확장 구현 세부 사항은 [자바스크립트 확장 개발 가이드](./EXTENSIONS.md)에서 이어서 확인할 수 있습니다.
