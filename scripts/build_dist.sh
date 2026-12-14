#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
UPKIT_ROOT="$(cd "$ROOT/../upkit" && pwd)"

mkdir -p "$ROOT/dist/linux-x64" "$ROOT/dist/windows-x64"

echo "[1/4] Building Linux native GUI + PTY library + upterm binary..."
zig cc -O2 -shared -fPIC "$UPKIT_ROOT/native/upkit_native.c" -o "$ROOT/dist/linux-x64/libupkit_native.so" -ldl -lutil -lpthread -lm
up build -O2 -o "$ROOT/dist/linux-x64/upterm" "$ROOT/src/main.up"
cp -r "$ROOT/themes" "$ROOT/dist/linux-x64/"
cp -r "$ROOT/extensions" "$ROOT/dist/linux-x64/"

echo "[2/4] Building Windows native Win32+DWM+ConPTY library + upterm.exe..."
zig cc -O2 -shared -target x86_64-windows-gnu "$UPKIT_ROOT/native/upkit_native.c" -o "$ROOT/dist/windows-x64/upkit_native.dll" -luser32 -lgdi32 -ldwmapi -lmsimg32 -lcomdlg32 -lshell32 -lkernel32
up build --target x86_64-windows-gnu -O2 -o "$ROOT/dist/windows-x64/upterm.exe" "$ROOT/src/main.up"
cp -r "$ROOT/themes" "$ROOT/dist/windows-x64/"
cp -r "$ROOT/extensions" "$ROOT/dist/windows-x64/"

echo "[3/4] Linux dist artifacts:"
ls -lh "$ROOT/dist/linux-x64/upterm" "$ROOT/dist/linux-x64/libupkit_native.so"
echo "[4/4] Windows dist artifacts:"
ls -lh "$ROOT/dist/windows-x64/upterm.exe" "$ROOT/dist/windows-x64/upkit_native.dll"
