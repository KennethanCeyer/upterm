#!/bin/sh
# Build and install upterm, its native upkit bridge, themes, and extensions.
set -eu

INSTALL_DIR="${UPTERM_INSTALL_DIR:-$HOME/.local/bin}"
LIB_DIR="${UPTERM_LIB_DIR:-$HOME/.local/lib/upterm}"
SHARE_DIR="${UPTERM_SHARE_DIR:-$HOME/.local/share/upterm}"
BIN_PATH="$INSTALL_DIR/upterm"
REPO_URL="${UPTERM_REPO_URL:-https://github.com/KennethanCeyer/upterm.git}"
REPO_REF="${UPTERM_REF:-main}"
UPKIT_REPO_URL="${UPKIT_REPO_URL:-https://github.com/KennethanCeyer/upkit.git}"
UPKIT_REF="${UPKIT_REF:-v0.1.0}"

if ! command -v up >/dev/null 2>&1; then
    printf 'err  up compiler not found on PATH (install from https://github.com/KennethanCeyer/up)\n' >&2
    exit 1
fi
if ! command -v zig >/dev/null 2>&1; then
    printf 'err  zig compiler not found on PATH (required to build libupkit_native)\n' >&2
    exit 1
fi

mkdir -p "$INSTALL_DIR" "$LIB_DIR" "$SHARE_DIR"

BUILD_LOG=$(mktemp "${TMPDIR:-/tmp}/upterm-build.XXXXXX")
cleanup() {
    rm -f "$BUILD_LOG"
    if [ -n "${TMP_DIR:-}" ]; then rm -rf "$TMP_DIR"; fi
}
trap cleanup EXIT

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/upterm-install.XXXXXX")

if [ -f "src/main.up" ] && [ -f "upkg.toml" ] && grep -q 'name = "upterm"' upkg.toml 2>/dev/null; then
    SRC_DIR="$(pwd)"
else
    if ! command -v git >/dev/null 2>&1; then
        printf 'err  git is required to fetch %s\n' "$REPO_URL" >&2
        exit 1
    fi
    git clone -q --depth 1 --branch "$REPO_REF" "$REPO_URL" "$TMP_DIR/upterm"
    SRC_DIR="$TMP_DIR/upterm"
fi

UPKIT_SRC=""
if [ -d "$SRC_DIR/../upkit/native" ]; then
    UPKIT_SRC="$SRC_DIR/../upkit"
else
    if ! command -v git >/dev/null 2>&1; then
        printf 'err  git is required to fetch %s\n' "$UPKIT_REPO_URL" >&2
        exit 1
    fi
    git clone -q --depth 1 --branch "$UPKIT_REF" "$UPKIT_REPO_URL" "$SRC_DIR/../upkit"
    UPKIT_SRC="$SRC_DIR/../upkit"
fi

if ! (cd "$SRC_DIR" && up build -O2 -o "$BIN_PATH" src/main.up >"$BUILD_LOG" 2>&1); then
    cat "$BUILD_LOG" >&2
    exit 1
fi

OS="$(uname -s)"
case "$OS" in
    Darwin)
        zig cc -O2 -shared -fPIC "$UPKIT_SRC/native/upkit_native.c" -o "$LIB_DIR/libupkit_native.dylib" -ldl -lpthread -lm
        ;;
    MINGW*|MSYS*|CYGWIN*)
        zig cc -O2 -shared "$UPKIT_SRC/native/upkit_native.c" -o "$LIB_DIR/upkit_native.dll" -luser32 -lgdi32 -ldwmapi -lmsimg32 -lcomdlg32 -lshell32 -lkernel32
        ;;
    *)
        zig cc -O2 -shared -fPIC "$UPKIT_SRC/native/upkit_native.c" -o "$LIB_DIR/libupkit_native.so" -ldl -lutil -lpthread -lm
        ;;
esac

cp -R "$SRC_DIR/themes" "$SHARE_DIR/"
cp -R "$SRC_DIR/extensions" "$SHARE_DIR/"
chmod +x "$BIN_PATH"

printf 'ok   installed %s -> %s\n' "$("$BIN_PATH" --version)" "$BIN_PATH"
printf 'ok   native bridge -> %s | assets -> %s\n' "$LIB_DIR" "$SHARE_DIR"
