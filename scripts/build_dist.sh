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
  if [ -d "/mnt/c/Users/Public" ] && command -v wslpath >/dev/null 2>&1; then
    STAGE="/mnt/c/Users/Public/upterm_stage_$$"
    mkdir -p "$STAGE"
    trap 'rm -rf "$STAGE"' EXIT
    cp "$TMP_WIN_EXE" "$STAGE/upterm.exe"
    cp "$ROOT/docs/assets/upterm.ico" "$STAGE/upterm.ico"
    cp "$ROOT/scripts/upterm.manifest" "$STAGE/upterm.manifest"
    zig cc -O2 -target x86_64-windows-gnu "$ROOT/scripts/embed_win_icon.c" -o "$STAGE/embed_win_icon.exe" -lkernel32 -luser32 -lshell32
    W_EXE="$(wslpath -w "$STAGE/upterm.exe")"
    W_ICO="$(wslpath -w "$STAGE/upterm.ico")"
    W_MAN="$(wslpath -w "$STAGE/upterm.manifest")"
    timeout 20 "$STAGE/embed_win_icon.exe" "$W_EXE" "$W_ICO" "$W_MAN"
    timeout 20 "$STAGE/embed_win_icon.exe" --check "$W_EXE"
    mv -f "$STAGE/upterm.exe" "$TMP_WIN_EXE"
    rm -rf "$STAGE"
    trap - EXIT
  else
    echo "NOTE: skipping Win32 PE icon/manifest update (non-WSL Linux host)"
  fi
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
