#!/bin/sh
# Install a prebuilt upterm release binary, themes, extensions, and desktop entry onto PATH.
set -eu

REPO="${UPTERM_REPO:-KennethanCeyer/upterm}"
INSTALL_DIR="${UPTERM_INSTALL_DIR:-$HOME/.local/bin}"
SHARE_DIR="${UPTERM_SHARE_DIR:-$HOME/.local/share/upterm}"
VERSION="${UPTERM_VERSION:-${UPTERM_REF:-latest}}"

fetch() {
    url="$1"
    dest="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url" -o "$dest"
    elif command -v wget >/dev/null 2>&1; then
        wget -qO "$dest" "$url"
    else
        printf 'err  curl or wget is required to download %s\n' "$url" >&2
        exit 1
    fi
}

fetch_text() {
    url="$1"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url"
    elif command -v wget >/dev/null 2>&1; then
        wget -qO- "$url"
    else
        printf 'err  curl or wget is required to fetch %s\n' "$url" >&2
        exit 1
    fi
}

OS=$(uname -s | tr '[:upper:]' '[:lower:]')
ARCH=$(uname -m)
case "$OS" in
    linux) OS="linux" ;;
    darwin) OS="darwin" ;;
    *)
        printf 'err  unsupported operating system: %s\n' "$OS" >&2
        exit 1
        ;;
esac
case "$ARCH" in
    x86_64|amd64) ARCH="x86_64" ;;
    aarch64|arm64)
        if [ "$OS" = "darwin" ]; then
            ARCH="arm64"
        else
            ARCH="aarch64"
        fi
        ;;
    *)
        printf 'err  unsupported architecture: %s\n' "$ARCH" >&2
        exit 1
        ;;
esac

resolve_latest_tag() {
    latest_url="https://github.com/$REPO/releases/latest"
    if command -v curl >/dev/null 2>&1; then
        eff=$(curl -fsSL -o /dev/null -w '%{url_effective}' "$latest_url" 2>/dev/null || true)
        case "$eff" in
            */releases/tag/*)
                printf '%s\n' "${eff##*/releases/tag/}"
                return 0
                ;;
        esac
    elif command -v wget >/dev/null 2>&1; then
        loc=$(wget --max-redirect=0 -S "$latest_url" 2>&1 | sed -n 's/^[[:space:]]*[Ll]ocation:[[:space:]]*\([^[:space:]]*\).*/\1/p' | head -n 1 || true)
        case "$loc" in
            */releases/tag/*)
                printf '%s\n' "${loc##*/releases/tag/}"
                return 0
                ;;
        esac
    fi
    api_url="https://api.github.com/repos/$REPO/releases/latest"
    fetch_text "$api_url" | sed -n 's/.*"tag_name"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1
}

if [ "$VERSION" = "latest" ] || [ "$VERSION" = "main" ]; then
    TAG=$(resolve_latest_tag)
    if [ -z "$TAG" ]; then
        printf 'err  could not resolve latest release tag for %s\n' "$REPO" >&2
        exit 1
    fi
else
    case "$VERSION" in
        v*) TAG="$VERSION" ;;
        *) TAG="v$VERSION" ;;
    esac
fi

ARCHIVE="upterm-${TAG}-${OS}-${ARCH}.tar.gz"
BASE_URL="https://github.com/$REPO/releases/download/$TAG"

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/upterm-install.XXXXXX")
cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

fetch "$BASE_URL/$ARCHIVE" "$TMP_DIR/$ARCHIVE"

if fetch "$BASE_URL/SHA256SUMS.txt" "$TMP_DIR/SHA256SUMS.txt" 2>/dev/null; then
    EXPECTED=$(awk -v f="$ARCHIVE" '$2 == f || $2 == ("*" f) { print $1; exit }' "$TMP_DIR/SHA256SUMS.txt")
    if [ -n "$EXPECTED" ]; then
        if command -v sha256sum >/dev/null 2>&1; then
            ACTUAL=$(sha256sum "$TMP_DIR/$ARCHIVE" | awk '{print $1}')
        elif command -v shasum >/dev/null 2>&1; then
            ACTUAL=$(shasum -a 256 "$TMP_DIR/$ARCHIVE" | awk '{print $1}')
        else
            ACTUAL=""
        fi
        if [ -n "$ACTUAL" ] && [ "$ACTUAL" != "$EXPECTED" ]; then
            printf 'err  checksum mismatch for %s\n' "$ARCHIVE" >&2
            printf '     expected %s\n' "$EXPECTED" >&2
            printf '     got      %s\n' "$ACTUAL" >&2
            exit 1
        fi
    fi
fi

mkdir -p "$TMP_DIR/extract" "$INSTALL_DIR" "$SHARE_DIR"
tar -xzf "$TMP_DIR/$ARCHIVE" -C "$TMP_DIR/extract"

SRC_BIN=""
if [ -f "$TMP_DIR/extract/bin/upterm" ]; then
    SRC_BIN="$TMP_DIR/extract/bin/upterm"
elif [ -f "$TMP_DIR/extract/upterm" ]; then
    SRC_BIN="$TMP_DIR/extract/upterm"
else
    printf 'err  unexpected archive layout in %s\n' "$ARCHIVE" >&2
    exit 1
fi

cp -f "$SRC_BIN" "$INSTALL_DIR/upterm"
chmod 0755 "$INSTALL_DIR/upterm"

if [ -d "$TMP_DIR/extract/themes" ]; then
    rm -rf "$SHARE_DIR/themes"
    cp -R "$TMP_DIR/extract/themes" "$SHARE_DIR/themes"
fi
if [ -d "$TMP_DIR/extract/extensions" ]; then
    rm -rf "$SHARE_DIR/extensions"
    cp -R "$TMP_DIR/extract/extensions" "$SHARE_DIR/extensions"
fi

if [ "$OS" = "linux" ]; then
    ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
    APP_DIR="$HOME/.local/share/applications"
    mkdir -p "$ICON_DIR" "$APP_DIR"
    if [ -f "$TMP_DIR/extract/upterm.png" ]; then
        cp -f "$TMP_DIR/extract/upterm.png" "$ICON_DIR/upterm.png"
        cp -f "$TMP_DIR/extract/upterm.png" "$SHARE_DIR/upterm.png"
    fi
    cat > "$APP_DIR/upterm.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=upterm
Comment=Universal Platform Terminal
Exec=$INSTALL_DIR/upterm
Icon=upterm
Terminal=false
Categories=System;TerminalEmulator;
StartupWMClass=upterm
DESK
    chmod 0644 "$APP_DIR/upterm.desktop"
    command -v restorecon >/dev/null 2>&1 && restorecon -RF "$INSTALL_DIR/upterm" "$APP_DIR/upterm.desktop" >/dev/null 2>&1 || true
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
    command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi

DISPLAY_BIN="$INSTALL_DIR/upterm"
DISPLAY_SHARE="$SHARE_DIR"
case "$DISPLAY_BIN" in
    "$HOME"/*) DISPLAY_BIN="~/${DISPLAY_BIN#"$HOME"/}" ;;
esac
case "$DISPLAY_SHARE" in
    "$HOME"/*) DISPLAY_SHARE="~/${DISPLAY_SHARE#"$HOME"/}" ;;
esac

VER_STR=$("$INSTALL_DIR/upterm" --version 2>/dev/null || printf 'upterm %s' "$TAG")
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
    printf '\033[1;32mok\033[0m   installed \033[1m%s\033[0m -> \033[36m%s\033[0m (assets: %s)\n' "$VER_STR" "$DISPLAY_BIN" "$DISPLAY_SHARE"
else
    printf 'ok   installed %s -> %s (assets: %s)\n' "$VER_STR" "$DISPLAY_BIN" "$DISPLAY_SHARE"
fi

case ":$PATH:" in
    *":$INSTALL_DIR:"*) ;;
    *)
        DIR_DISPLAY="$INSTALL_DIR"
        case "$DIR_DISPLAY" in
            "$HOME"/*) DIR_DISPLAY="~/${DIR_DISPLAY#"$HOME"/}" ;;
        esac
        printf 'info add %s to PATH to run upterm from any directory\n' "$DIR_DISPLAY"
        ;;
esac
