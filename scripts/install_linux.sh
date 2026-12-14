#!/usr/bin/env bash
# User-scoped installer for upterm on Linux (no root/sudo required).
# Verifies SHA-256 checksums, installs binary/library/assets under ~/.local,
# registers desktop entry + 256x256 icon, and refreshes SELinux labels when present.
set -euo pipefail

PREFIX="${UPTERM_PREFIX:-$HOME/.local}"
BIN_DIR="$PREFIX/bin"
LIB_DIR="$PREFIX/lib/upterm"
SHARE_DIR="$PREFIX/share/upterm"
ICON_DIR="$PREFIX/share/icons/hicolor/256x256/apps"
APP_DIR="$PREFIX/share/applications"

if [ "${1:-}" = "--uninstall" ]; then
  rm -f "$BIN_DIR/upterm" "$ICON_DIR/upterm.png" "$APP_DIR/upterm.desktop"
  rm -rf "$LIB_DIR" "$SHARE_DIR"
  command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
  echo "Uninstalled upterm from $PREFIX"
  exit 0
fi

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC_DIR="${1:-$ROOT/dist/linux-x64}"
SUMS_FILE="${2:-$ROOT/dist/SHA256SUMS.txt}"

if [ ! -f "$SRC_DIR/upterm" ] || [ ! -f "$SRC_DIR/libupkit_native.so" ]; then
  echo "err  expected $SRC_DIR/upterm and $SRC_DIR/libupkit_native.so" >&2
  exit 1
fi

# 1. Verify SHA-256 checksums when SHA256SUMS.txt is present
if [ -f "$SUMS_FILE" ] && command -v sha256sum >/dev/null 2>&1; then
  echo "Verifying SHA-256 checksums against $SUMS_FILE ..."
  for rel in "linux-x64/upterm" "linux-x64/libupkit_native.so"; do
    expected="$(grep -E "  ${rel}$" "$SUMS_FILE" | awk '{print $1}' | head -n1 || true)"
    if [ -n "$expected" ]; then
      base="$(basename "$rel")"
      actual="$(sha256sum "$SRC_DIR/$base" | awk '{print $1}')"
      if [ "$actual" != "$expected" ]; then
        echo "err  SHA-256 mismatch for $rel (expected $expected, got $actual)" >&2
        exit 1
      fi
      echo "  OK  $rel ($actual)"
    fi
  done
fi

# 2. Install into user-local XDG directories (zero root privileges required)
mkdir -p "$BIN_DIR" "$LIB_DIR" "$SHARE_DIR" "$ICON_DIR" "$APP_DIR"
install -m 0755 "$SRC_DIR/upterm" "$BIN_DIR/upterm"
install -m 0755 "$SRC_DIR/libupkit_native.so" "$LIB_DIR/libupkit_native.so"
[ -d "$SRC_DIR/themes" ] && cp -r "$SRC_DIR/themes" "$SHARE_DIR/"
[ -d "$SRC_DIR/extensions" ] && cp -r "$SRC_DIR/extensions" "$SHARE_DIR/"

if [ -f "$SRC_DIR/upterm.png" ]; then
  install -m 0644 "$SRC_DIR/upterm.png" "$ICON_DIR/upterm.png"
  install -m 0644 "$SRC_DIR/upterm.png" "$SHARE_DIR/upterm.png"
fi

cat > "$APP_DIR/upterm.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=upterm
Comment=Universal Platform Terminal
Exec=$BIN_DIR/upterm
Icon=upterm
Terminal=false
Categories=System;TerminalEmulator;
StartupWMClass=upterm
DESK
chmod 0644 "$APP_DIR/upterm.desktop"

# 3. Restore SELinux contexts on Fedora/RHEL if restorecon is installed
if command -v restorecon >/dev/null 2>&1; then
  restorecon -RF "$BIN_DIR/upterm" "$LIB_DIR" "$APP_DIR/upterm.desktop" >/dev/null 2>&1 || true
fi
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f "$PREFIX/share/icons/hicolor" >/dev/null 2>&1 || true

echo "Installed upterm cleanly to $BIN_DIR/upterm"
case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "Note: add $BIN_DIR to your PATH (for example: export PATH=\"\$HOME/.local/bin:\$PATH\")" ;;
esac
