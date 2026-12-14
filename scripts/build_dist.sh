#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

mkdir -p "$ROOT/dist/linux-x64" "$ROOT/dist/windows-x64"

echo "[1/4] Building pure-up Linux single-binary upterm (GTK3+Cairo+POSIX PTY)..."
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

echo "[2/4] Building pure-up Windows single-binary upterm.exe (Win32+DWM+ConPTY + embedded .ico/.manifest)..."
WIN_OUT="$ROOT/dist/windows-x64/upterm.exe"
TMP_WIN_EXE="$(mktemp /tmp/upterm_win.XXXXXX.exe)"
up build --target x86_64-windows-gnu -O2 -o "$TMP_WIN_EXE" "$ROOT/src/main.up"
if [ -f "$ROOT/docs/assets/upterm.ico" ] && [ -f "$ROOT/scripts/embed_win_icon.c" ]; then
  EMBED_EXE="$(mktemp /tmp/embed_win_icon.XXXXXX.exe)"
  zig cc -O2 -target x86_64-windows-gnu "$ROOT/scripts/embed_win_icon.c" -o "$EMBED_EXE" -lkernel32 -luser32 -lshell32
  W_EXE="$TMP_WIN_EXE"
  W_ICO="$ROOT/docs/assets/upterm.ico"
  W_MAN="$ROOT/scripts/upterm.manifest"
  if command -v wslpath >/dev/null 2>&1; then
    W_EXE="$(wslpath -w "$TMP_WIN_EXE")"
    W_ICO="$(wslpath -w "$W_ICO")"
    W_MAN="$(wslpath -w "$W_MAN")"
  fi
  if "$EMBED_EXE" "$W_EXE" "$W_ICO" "$W_MAN" 2>/dev/null; then
    "$EMBED_EXE" --check "$W_EXE"
  else
    echo "NOTE: skipping Win32 PE icon/manifest update (non-Windows host without Win32 interop)"
  fi
  rm -f "$EMBED_EXE"
fi
mv -f "$TMP_WIN_EXE" "$WIN_OUT"
cp -r "$ROOT/themes" "$ROOT/dist/windows-x64/"
cp -r "$ROOT/extensions" "$ROOT/dist/windows-x64/"
if [ -f "$ROOT/docs/assets/upterm.ico" ]; then
  cp "$ROOT/docs/assets/upterm.ico" "$ROOT/dist/windows-x64/upterm.ico"
fi

if command -v sha256sum >/dev/null 2>&1; then
  (cd "$ROOT/dist" && sha256sum linux-x64/upterm windows-x64/upterm.exe > SHA256SUMS.txt)
  echo "Generated $ROOT/dist/SHA256SUMS.txt"
fi

echo "[3/4] Linux dist artifacts:"
ls -lh "$ROOT/dist/linux-x64/upterm"
echo "[4/4] Windows dist artifacts:"
ls -lh "$ROOT/dist/windows-x64/upterm.exe"
