#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [ -n "${UPKIT_ROOT:-}" ]; then
  UPKIT_ROOT="$UPKIT_ROOT"
elif [ -d "$ROOT/../upkit" ]; then
  UPKIT_ROOT="$(cd "$ROOT/../upkit" && pwd)"
elif [ -d "$HOME/.up/pkg/github.com/KennethanCeyer/upkit" ]; then
  UPKIT_ROOT="$HOME/.up/pkg/github.com/KennethanCeyer/upkit"
else
  echo "err  upkit repository not found (set UPKIT_ROOT or run up pkg install)" >&2
  exit 1
fi

mkdir -p "$ROOT/dist/linux-x64" "$ROOT/dist/windows-x64"

echo "[1/4] Building Linux native GUI + PTY library + upterm binary..."
zig cc -O2 -shared -fPIC "$UPKIT_ROOT/native/upkit_native.c" -o "$ROOT/dist/linux-x64/libupkit_native.so" -ldl -lutil -lpthread -lm
up build -O2 -o "$ROOT/dist/linux-x64/upterm" "$ROOT/src/main.up"
cp -r "$ROOT/themes" "$ROOT/dist/linux-x64/"
cp -r "$ROOT/extensions" "$ROOT/dist/linux-x64/"
if [ -f "$ROOT/docs/assets/upterm.png" ]; then
  cp "$ROOT/docs/assets/upterm.png" "$ROOT/dist/linux-x64/upterm.png"
  cat > "$ROOT/dist/linux-x64/upterm.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=upterm
Comment=Universal Platform Terminal
Exec=upterm
Icon=upterm.png
Terminal=false
Categories=System;TerminalEmulator;
DESK
fi

echo "[2/4] Building Windows native Win32+DWM+ConPTY library + upterm.exe (with embedded .ico)..."
zig cc -O2 -shared -target x86_64-windows-gnu "$UPKIT_ROOT/native/upkit_native.c" -o "$ROOT/dist/windows-x64/upkit_native.dll" -luser32 -lgdi32 -ldwmapi -lmsimg32 -lcomdlg32 -lshell32 -lkernel32
up build --target x86_64-windows-gnu -O2 -o "$ROOT/dist/windows-x64/upterm.exe" "$ROOT/src/main.up"
if [ -f "$ROOT/docs/assets/upterm.ico" ] && [ -f "$ROOT/scripts/embed_win_icon.c" ]; then
  EMBED_EXE="$(mktemp /tmp/embed_win_icon.XXXXXX.exe)"
  zig cc -O2 -target x86_64-windows-gnu "$ROOT/scripts/embed_win_icon.c" -o "$EMBED_EXE" -lkernel32 -luser32 -lshell32
  if "$EMBED_EXE" "$ROOT/dist/windows-x64/upterm.exe" "$ROOT/docs/assets/upterm.ico" "$ROOT/scripts/upterm.manifest" 2>/dev/null; then
    "$EMBED_EXE" --check "$ROOT/dist/windows-x64/upterm.exe"
  else
    echo "NOTE: skipping Win32 PE icon/manifest update (non-Windows host without Win32 interop)"
  fi
  rm -f "$EMBED_EXE"
fi
cp -r "$ROOT/themes" "$ROOT/dist/windows-x64/"
cp -r "$ROOT/extensions" "$ROOT/dist/windows-x64/"
if [ -f "$ROOT/docs/assets/upterm.ico" ]; then
  cp "$ROOT/docs/assets/upterm.ico" "$ROOT/dist/windows-x64/upterm.ico"
fi

if command -v sha256sum >/dev/null 2>&1; then
  (cd "$ROOT/dist" && sha256sum \
    linux-x64/upterm linux-x64/libupkit_native.so \
    windows-x64/upterm.exe windows-x64/upkit_native.dll > SHA256SUMS.txt)
  echo "Generated $ROOT/dist/SHA256SUMS.txt"
fi

echo "[3/4] Linux dist artifacts:"
ls -lh "$ROOT/dist/linux-x64/upterm" "$ROOT/dist/linux-x64/libupkit_native.so"
echo "[4/4] Windows dist artifacts:"
ls -lh "$ROOT/dist/windows-x64/upterm.exe" "$ROOT/dist/windows-x64/upkit_native.dll"
