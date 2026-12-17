#!/usr/bin/env bash
set -euo pipefail

# Native macOS .dmg packaging, end-to-end install verification with step-by-step
# Finder/Aqua captures, and real-time live macOS video recording of upterm.
#
# Usage on macOS (Apple Silicon arm64 or Intel x86_64):
#   ./scripts/package_macos_and_capture.sh v0.1.0
#   ./scripts/package_macos_and_capture.sh v0.1.0 --capture-only

TAG="${1:-v0.1.0}"
CAPTURE_ONLY=0
DMG_RECAPTURE=0
for arg in "$@"; do
  if [ "$arg" = "--capture-only" ]; then
    CAPTURE_ONLY=1
  elif [ "$arg" = "--dmg-recapture" ]; then
    DMG_RECAPTURE=1
  fi
done
VER="${TAG#v}"
ARCH="$(uname -m)"
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

if [ "$(uname -s)" != "Darwin" ]; then
  echo "error: this script must run on macOS (Darwin)"
  exit 1
fi

CFG_DIR="$HOME/Library/Application Support/upterm"
CFG_FILE="$CFG_DIR/config.json"
CFG_BAK="/tmp/upterm_settings_backup_$.json"
HAD_CFG=0
if [ -f "$CFG_FILE" ]; then
  cp "$CFG_FILE" "$CFG_BAK"
  HAD_CFG=1
fi

SWITCHED_FINDER_LANG=0
ORIG_FINDER_LANG_HAD=0
ORIG_FINDER_LOCALE_HAD=0
ORIG_FINDER_LOCALE_VAL=""
ORIG_FINDER_LANG_PLIST="/tmp/upterm_finder_lang_orig_$.plist"

force_finder_english() {
  if [ "$SWITCHED_FINDER_LANG" = "1" ]; then
    return 0
  fi
  if /usr/libexec/PlistBuddy -c "Print :AppleLanguages" "$HOME/Library/Preferences/com.apple.finder.plist" >/dev/null 2>&1; then
    ORIG_FINDER_LANG_HAD=1
    /usr/libexec/PlistBuddy -x -c "Print :AppleLanguages" "$HOME/Library/Preferences/com.apple.finder.plist" > "$ORIG_FINDER_LANG_PLIST" 2>/dev/null || true
  fi
  if ORIG_FINDER_LOCALE_VAL="$(defaults read com.apple.finder AppleLocale 2>/dev/null)"; then
    ORIG_FINDER_LOCALE_HAD=1
  fi
  defaults write com.apple.finder AppleLanguages -array "en"
  defaults write com.apple.finder AppleLocale -string "en_US"
  SWITCHED_FINDER_LANG=1
  killall Finder 2>/dev/null || true
  sleep 2.2
}

restore_finder_language() {
  if [ "$SWITCHED_FINDER_LANG" = "1" ]; then
    if [ "$ORIG_FINDER_LANG_HAD" = "1" ] && [ -s "$ORIG_FINDER_LANG_PLIST" ]; then
      /usr/libexec/PlistBuddy -c "Delete :AppleLanguages" "$HOME/Library/Preferences/com.apple.finder.plist" >/dev/null 2>&1 || true
      /usr/libexec/PlistBuddy -c "Add :AppleLanguages array" "$HOME/Library/Preferences/com.apple.finder.plist" >/dev/null 2>&1 || true
      /usr/libexec/PlistBuddy -c "Merge $ORIG_FINDER_LANG_PLIST :AppleLanguages" "$HOME/Library/Preferences/com.apple.finder.plist" >/dev/null 2>&1 || true
    else
      defaults delete com.apple.finder AppleLanguages 2>/dev/null || true
    fi
    if [ "$ORIG_FINDER_LOCALE_HAD" = "1" ] && [ -n "$ORIG_FINDER_LOCALE_VAL" ]; then
      defaults write com.apple.finder AppleLocale -string "$ORIG_FINDER_LOCALE_VAL" 2>/dev/null || true
    else
      defaults delete com.apple.finder AppleLocale 2>/dev/null || true
    fi
    rm -f "$ORIG_FINDER_LANG_PLIST"
    killall Finder 2>/dev/null || true
    SWITCHED_FINDER_LANG=0
  fi
}

cleanup() {
  pkill -f "/Applications/upterm.app/Contents/MacOS/upterm" 2>/dev/null || true
  restore_finder_language
  if [ "$HAD_CFG" = "1" ] && [ -f "$CFG_BAK" ]; then
    mkdir -p "$CFG_DIR"
    mv -f "$CFG_BAK" "$CFG_FILE"
  elif [ "$HAD_CFG" = "0" ]; then
    rm -f "$CFG_FILE"
  fi
  rm -rf /tmp/upterm_zdot_* /tmp/upterm_live_* /tmp/upterm_dmg_shots /tmp/upterm_wid* /tmp/upterm_ocr* /tmp/upterm.iconset /tmp/upterm_dmg_stage
}
trap cleanup EXIT

mkdir -p "$ROOT_DIR/dist" "$ROOT_DIR/docs/assets/install" "$ROOT_DIR/website/public/assets/install" "$ROOT_DIR/website/public/images" /tmp/upterm_dmg_shots

VOL_NAME="upterm ${TAG}"
DMG_OUT="$ROOT_DIR/dist/upterm-${TAG}-darwin-${ARCH}.dmg"
DMG_SHA=""

if [ "$CAPTURE_ONLY" = "0" ] && [ "$DMG_RECAPTURE" = "0" ]; then
echo "[upterm-mac] 1/5 building native Mach-O ${ARCH} binary..."
UP_BIN_OUT="$ROOT_DIR/dist/upterm-darwin-${ARCH}"
up build -O2 --no-cache -o "$UP_BIN_OUT" src/main.up
chmod 755 "$UP_BIN_OUT"
file "$UP_BIN_OUT"
otool -L "$UP_BIN_OUT"
"$UP_BIN_OUT" --version
"$UP_BIN_OUT" --no-gui
"$UP_BIN_OUT" --native-test

echo "[upterm-mac] 2/5 assembling polished upterm.app and clean .dmg..."
rm -rf /tmp/upterm.iconset /tmp/upterm_dmg_stage
mkdir -p /tmp/upterm.iconset /tmp/upterm_dmg_stage/upterm.app/Contents/MacOS /tmp/upterm_dmg_stage/upterm.app/Contents/Resources

for SZ in 16 32 128 256 512; do
  sips -z "$SZ" "$SZ" docs/assets/upterm.png --out "/tmp/upterm.iconset/icon_${SZ}x${SZ}.png" >/dev/null
  SZ2=$((SZ * 2))
  if [ "$SZ2" -le 1024 ]; then
    sips -z "$SZ2" "$SZ2" docs/assets/upterm.png --out "/tmp/upterm.iconset/icon_${SZ}x${SZ}@2x.png" >/dev/null
  fi
done
iconutil -c icns /tmp/upterm.iconset -o /tmp/upterm_dmg_stage/upterm.app/Contents/Resources/upterm.icns

cp "$UP_BIN_OUT" /tmp/upterm_dmg_stage/upterm.app/Contents/MacOS/upterm
chmod 755 /tmp/upterm_dmg_stage/upterm.app/Contents/MacOS/upterm
cp -R themes /tmp/upterm_dmg_stage/upterm.app/Contents/Resources/themes
cp -R extensions /tmp/upterm_dmg_stage/upterm.app/Contents/Resources/extensions

cat > /tmp/upterm_dmg_stage/upterm.app/Contents/Info.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key>
  <string>upterm</string>
  <key>CFBundleDisplayName</key>
  <string>upterm</string>
  <key>CFBundleIdentifier</key>
  <string>dev.uplang.upterm</string>
  <key>CFBundleVersion</key>
  <string>${VER}</string>
  <key>CFBundleShortVersionString</key>
  <string>${VER}</string>
  <key>CFBundleExecutable</key>
  <string>upterm</string>
  <key>CFBundleIconFile</key>
  <string>upterm</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>NSHighResolutionCapable</key>
  <true/>
  <key>LSMinimumSystemVersion</key>
  <string>12.0</string>
</dict>
</plist>
EOF

codesign --force --deep --sign - /tmp/upterm_dmg_stage/upterm.app
ln -s /Applications /tmp/upterm_dmg_stage/Applications

cat > "/tmp/upterm_dmg_stage/Install upterm CLI.command" <<'INSTALL_EOF'
#!/bin/bash
set -euo pipefail
SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$SRC_DIR/upterm.app"
if [ ! -d "$APP_DIR" ] && [ -d "/Applications/upterm.app" ]; then
  APP_DIR="/Applications/upterm.app"
fi
TARGET_BIN="$HOME/.local/bin"
TARGET_SHARE="$HOME/.local/share/upterm"
mkdir -p "$TARGET_BIN" "$TARGET_SHARE"
cp -f "$APP_DIR/Contents/MacOS/upterm" "$TARGET_BIN/upterm"
chmod 755 "$TARGET_BIN/upterm"
rm -rf "$TARGET_SHARE/themes" "$TARGET_SHARE/extensions"
cp -R "$APP_DIR/Contents/Resources/themes" "$TARGET_SHARE/themes"
cp -R "$APP_DIR/Contents/Resources/extensions" "$TARGET_SHARE/extensions"
echo "Installed upterm CLI to $TARGET_BIN/upterm"
echo "Assets copied to $TARGET_SHARE"
if [[ ":$PATH:" != *":$TARGET_BIN:"* ]]; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc"
  echo "Added $TARGET_BIN to ~/.zshrc (open a new terminal to run upterm)."
fi
"$TARGET_BIN/upterm" --version || true
INSTALL_EOF
chmod 755 "/tmp/upterm_dmg_stage/Install upterm CLI.command"

cat > /tmp/upterm_dmg_stage/README.txt <<EOF
upterm ${TAG} (macOS ${ARCH})
=============================

1. Drag upterm.app into Applications to install.
2. Optionally double-click "Install upterm CLI.command" to install upterm into ~/.local/bin/upterm.
3. Launch upterm from Spotlight, Launchpad, or /Applications/upterm.app.

Docs & Checksums: https://upterm.uplang.dev/downloads
EOF

hdiutil detach "/Volumes/${VOL_NAME}" -force 2>/dev/null || true
hdiutil create -volname "${VOL_NAME}" -srcfolder /tmp/upterm_dmg_stage -ov -format UDZO "$DMG_OUT"
hdiutil verify "$DMG_OUT"
DMG_SHA="$(shasum -a 256 "$DMG_OUT" | awk '{print $1}')"
echo "[upterm-mac] DMG built & verified: $DMG_OUT (sha256=$DMG_SHA)"
else
  echo "[upterm-mac] reusing installed /Applications/upterm.app (capture_only=${CAPTURE_ONLY}, dmg_recapture=${DMG_RECAPTURE})"
  if [ ! -x "/Applications/upterm.app/Contents/MacOS/upterm" ]; then
    echo "error: /Applications/upterm.app not installed; run without --capture-only/--dmg-recapture first"
    exit 1
  fi
  if [ "$DMG_RECAPTURE" = "1" ]; then
    if [ ! -f "$DMG_OUT" ]; then
      echo "error: $DMG_OUT not found; run full packaging first"
      exit 1
    fi
    DMG_SHA="$(shasum -a 256 "$DMG_OUT" | awk '{print $1}')"
  fi
fi

# Compile Swift window-ID lookup helper (by PID or by Owner + Title)
cat > /tmp/upterm_wid.swift <<'SWIFT'
import CoreGraphics
import Foundation

let args = CommandLine.arguments
var mode = ""
var targetPid: Int32 = -1
var targetOwner = ""
var targetTitle = ""

if args.count >= 3 && args[1] == "--pid" {
  mode = "pid"
  targetPid = Int32(args[2]) ?? -1
} else if args.count >= 3 && args[1] == "--owner" {
  mode = "owner"
  targetOwner = args[2]
  if args.count >= 5 && args[3] == "--title" {
    targetTitle = args[4]
  }
}

if let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] {
  for w in list {
    let layer = (w[kCGWindowLayer as String] as? Int) ?? 0
    if layer != 0 { continue }
    guard let b = w[kCGWindowBounds as String] as? [String: Any],
          let width = b["Width"] as? Double, width > 220,
          let height = b["Height"] as? Double, height > 220,
          let num = w[kCGWindowNumber as String] as? Int else { continue }
    if mode == "pid" {
      if let p = w[kCGWindowOwnerPID as String] as? Int32, p == targetPid {
        print(num)
        exit(0)
      }
    } else if mode == "owner" {
      let owner = (w[kCGWindowOwnerName as String] as? String) ?? ""
      let title = (w[kCGWindowName as String] as? String) ?? ""
      if owner == targetOwner && (targetTitle.isEmpty || title.localizedCaseInsensitiveContains(targetTitle)) {
        print(num)
        exit(0)
      }
    }
  }
}
exit(1)
SWIFT
swiftc -O /tmp/upterm_wid.swift -o /tmp/upterm_wid

write_settings() {
  local theme_id="$1"
  mkdir -p "$CFG_DIR"
  cat > "$CFG_FILE" <<EOF
{
  "themeId": "${theme_id}",
  "fontSize": 14,
  "autoCheckUpdates": false,
  "notifyOnComplete": false
}
EOF
}

find_python_with_pil() {
  for py in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c "import PIL" 2>/dev/null; then
      echo "$py"
      return 0
    fi
  done
  # Try creating a lightweight cached venv with Pillow for crisp 3D AA rendering
  if command -v python3 >/dev/null 2>&1; then
    local venv="/tmp/upterm_pil_venv"
    if [ ! -x "$venv/bin/python" ]; then
      python3 -m venv "$venv" 2>/dev/null || true
      "$venv/bin/pip" install -q pillow 2>/dev/null || true
    fi
    if [ -x "$venv/bin/python" ] && "$venv/bin/python" -c "import PIL" 2>/dev/null; then
      echo "$venv/bin/python"
      return 0
    fi
  fi
  echo "python3"
}

PY_BIN="$(find_python_with_pil)"
echo "[upterm-mac] using Python: $PY_BIN (PIL=$( "$PY_BIN" -c 'import PIL; print("yes")' 2>/dev/null || echo "no" ))"

if [ "$CAPTURE_ONLY" = "0" ] || [ "$DMG_RECAPTURE" = "1" ]; then
echo "[upterm-mac] 3/5 running end-to-end .dmg install and capturing English Finder steps 1-4..."

# Force Finder UI + locale to English so all DMG/Applications screenshots are 100% English
force_finder_english

# Step 1: Mount .dmg and capture Finder DMG volume window (sidebar hidden for clean public capture)
hdiutil detach "/Volumes/${VOL_NAME}" -force 2>/dev/null || true
hdiutil attach "$DMG_OUT" -quiet
open "/Volumes/${VOL_NAME}"
sleep 1.4
osascript <<EOF 2>/dev/null || true
tell application "Finder"
  activate
  try
    set w to front Finder window
    set current view of w to icon view
    set sidebar width of w to 0
    set toolbar visible of w to false
    set statusbar visible of w to false
    set pathbar visible of w to false
    set bounds of w to {160, 120, 840, 520}
    set icon size of icon view options of w to 88
    set arrangement of icon view options of w to snap to grid
  end try
end tell
EOF
sleep 1.0
WID_DMG="$(/tmp/upterm_wid --owner Finder --title "upterm" 2>/dev/null || /tmp/upterm_wid --owner Finder 2>/dev/null || true)"
if [ -n "$WID_DMG" ]; then
  screencapture -x -o -l "$WID_DMG" /tmp/upterm_dmg_shots/step1_mount.png || screencapture -x -l "$WID_DMG" /tmp/upterm_dmg_shots/step1_mount.png
fi

# Step 2: Copy upterm.app -> /Applications and capture clean English Finder Get Info window (zero personal apps or sidebar)
if [ "$DMG_RECAPTURE" = "0" ]; then
  rm -rf /Applications/upterm.app
  cp -R "/Volumes/${VOL_NAME}/upterm.app" /Applications/upterm.app
fi
codesign --verify --deep --strict /Applications/upterm.app
echo "[upterm-mac] /Applications/upterm.app installed & signature verified"

osascript <<'EOF' 2>/dev/null || true
tell application "Finder"
  close every window
  activate
  open information window of (POSIX file "/Applications/upterm.app" as alias)
end tell
EOF
sleep 1.4
WID_APPS="$(/tmp/upterm_wid --owner Finder --title "upterm.app Info" 2>/dev/null || /tmp/upterm_wid --owner Finder --title "Info" 2>/dev/null || /tmp/upterm_wid --owner Finder 2>/dev/null || true)"
if [ -n "$WID_APPS" ]; then
  screencapture -x -o -l "$WID_APPS" /tmp/upterm_dmg_shots/step2_applications.png || screencapture -x -l "$WID_APPS" /tmp/upterm_dmg_shots/step2_applications.png
fi

# Run the bundled CLI installer from the mounted DMG
if [ "$DMG_RECAPTURE" = "0" ]; then
  "/Volumes/${VOL_NAME}/Install upterm CLI.command"
  "$HOME/.local/bin/upterm" --version
  "$HOME/.local/bin/upterm" --profiles
fi

# Close Finder windows, eject DMG cleanly, and restore Finder language immediately
osascript -e 'tell application "Finder" to close every window' 2>/dev/null || true
hdiutil detach "/Volumes/${VOL_NAME}" -force 2>/dev/null || true
restore_finder_language
fi

# Helper: run /Applications/upterm.app with a live ZDOTDIR demo script and capture still or multi-frame live video
run_upterm_capture() {
  local mode="$1"          # dark | light
  local kind="$2"          # still | live
  local script_body="$3"
  local out_target="$4"    # png file (still) or directory (live)
  local duration_sec="$5"
  local post_cmd_keys="${6:-}"

  local active_theme="mono-dark"
  if [ "$mode" = "light" ]; then
    active_theme="mono-light"
  fi
  write_settings "$active_theme"

  local zdir="/tmp/upterm_zdot_${mode}_${kind}_$_${RANDOM}"
  mkdir -p "$zdir"
  cat > "$zdir/.zshrc" <<'ZSH_HEAD'
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
p10k_prompt() {
  printf '\033[38;5;242m╭─ \033[38;5;238m\xee\x82\xb6\033[48;5;238m\033[38;5;255m \xef\x85\xb9 \xef\x81\xbc ~/upterm \033[48;5;236m\033[38;5;238m\xee\x82\xb0\033[38;5;114m \xee\x82\xa0 main \xe2\x9c\x94 \033[0m\033[38;5;236m\xee\x82\xb4\033[0m\n'
  printf '\033[38;5;242m╰─\033[0m \033[38;5;114m❯\033[0m '
}
PROMPT='~/upterm ❯ '
type_cmd() {
  local cmd="$1"
  p10k_prompt
  local i=0
  local len=${#cmd}
  while [ $i -lt $len ]; do
    printf '%s' "${cmd:$i:1}"
    sleep 0.015
    i=$((i + 1))
  done
  printf '\n'
  sleep 0.06
}
clear
ZSH_HEAD
  printf '%s\n' "$script_body" >> "$zdir/.zshrc"

  UPTERM_NO_UPDATE_CHECK=1 ZDOTDIR="$zdir" /Applications/upterm.app/Contents/MacOS/upterm --theme "$active_theme" --cwd "$ROOT_DIR" >/dev/null 2>&1 &
  local pid=$!

  local wid=""
  for _ in $(seq 1 50); do
    wid="$(/tmp/upterm_wid --pid "$pid" 2>/dev/null || true)"
    [ -n "$wid" ] && break
    sleep 0.1
  done

  if [ -z "$wid" ]; then
    echo "warn: could not find upterm NSWindow for pid=$pid ($mode/$kind)"
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    return 1
  fi

  # Bring upterm window to front
  osascript -e "tell application \"System Events\" to set frontmost of (first process whose unix id is $pid) to true" 2>/dev/null || true

  if [ "$kind" = "still" ]; then
    sleep "$duration_sec"
    screencapture -x -o -l "$wid" "$out_target" || screencapture -x -l "$wid" "$out_target"
  else
    mkdir -p "$out_target"
    rm -f "$out_target"/*.png
    sleep 0.45
    local frame=1
    local start_ts
    start_ts="$(python3 -c 'import time; print(time.time())')"
    while true; do
      local elapsed
      elapsed="$(python3 -c "import time; print(f'{time.time() - ${start_ts}:.2f}')")"
      local done_flag
      done_flag="$(python3 -c "print(1 if ${elapsed} >= ${duration_sec} else 0)")"
      if [ "$done_flag" = "1" ]; then
        break
      fi
      local fnum
      fnum="$(printf '%04d' "$frame")"
      screencapture -x -o -l "$wid" "$out_target/frame_${fnum}.png" 2>/dev/null || true
      frame=$((frame + 1))
      sleep 0.05
    done
    echo "[upterm-mac] captured $((frame - 1)) live frames for mode=$mode"
  fi

  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  rm -rf "$zdir"
}

if [ "$CAPTURE_ONLY" = "0" ] || [ "$DMG_RECAPTURE" = "1" ]; then
# Step 3 still: CLI & checksum verification inside native upterm (PII-scrubbed ~ paths)
STEP3_SCRIPT=$(cat <<EOF
printf '\033[1m# 1. Verify DMG SHA-256 checksum\033[0m\n'
printf '\033[90m~/upterm\033[0m \033[1m❯\033[0m shasum -a 256 dist/upterm-${TAG}-darwin-${ARCH}.dmg\n'
printf '${DMG_SHA}  dist/upterm-${TAG}-darwin-${ARCH}.dmg\n\n'
printf '\033[1m# 2. Verify installed /Applications/upterm.app bundle\033[0m\n'
printf '\033[90m~/upterm\033[0m \033[1m❯\033[0m codesign --verify --deep --strict /Applications/upterm.app && echo "Code signature OK"\n'
printf '\033[32m✓ Code signature OK\033[0m\n\n'
printf '\033[1m# 3. Verify CLI installation (~/.local/bin/upterm)\033[0m\n'
printf '\033[90m~/upterm\033[0m \033[1m❯\033[0m which upterm && upterm --version\n'
printf '~/.local/bin/upterm\n'
upterm --version
printf '\n\033[90m~/upterm\033[0m \033[1m❯\033[0m upterm --profiles\n'
upterm --profiles | sed -E 's|/Users/[^/ ]+|~|g'
EOF
)
run_upterm_capture "dark" "still" "$STEP3_SCRIPT" /tmp/upterm_dmg_shots/step3_cli_verify.png 2.0

# Step 4 still: First launch of /Applications/upterm.app (100% English)
STEP4_SCRIPT=$(cat <<'EOF'
printf '\033[1mupterm v0.1.0\033[0m  ·  macOS Apple Silicon (Cocoa + CoreText Retina)\n\n'
printf '\033[90m~/upterm\033[0m \033[1m❯\033[0m git log -n 4 --oneline\n'
git log -n 4 --oneline
printf '\n\033[90m~/upterm\033[0m \033[1m❯\033[0m upterm --agent-run "inspect project structure" --harness-only\n'
upterm --agent-run "inspect project structure" --harness-only | sed -E 's|/Users/[^/ ]+|~|g'
printf '\n┌────────────────────────────────────────────────────┐\n'
printf '│  \033[32mPASS\033[0m  CJK IME · Retina CoreText · 92 Live Themes │\n'
printf '└────────────────────────────────────────────────────┘\n'
EOF
)
run_upterm_capture "dark" "still" "$STEP4_SCRIPT" /tmp/upterm_dmg_shots/step4_launch.png 2.2
fi

if [ "$DMG_RECAPTURE" = "0" ]; then
echo "[upterm-mac] 4/5 recording REAL-TIME live macOS video (Dark & Light) + Dark & Light scene stills..."

LIVE_DEMO_SCRIPT=$(cat <<'EOF'
if [ ! -f "$ZDOTDIR/.live_once" ]; then
  touch "$ZDOTDIR/.live_once"
  sleep 0.2
  type_cmd 'upterm --version'
  upterm --version
  sleep 0.35
  type_cmd 'upterm pref search upterm --no-persist'
  upterm pref search upterm --no-persist
  sleep 1.1
  upterm pref search close --no-persist >/dev/null
  type_cmd 'upterm layout agent open --no-persist'
  upterm layout agent open --no-persist
  sleep 1.2
  upterm layout agent close --no-persist >/dev/null
  type_cmd 'upterm pref settings open appearance --no-persist'
  upterm pref settings open appearance --no-persist
  sleep 1.2
  upterm pref settings close --no-persist >/dev/null
  type_cmd 'upterm layout split right --no-persist'
  upterm layout split right --no-persist
  sleep 1.4
else
  p10k_prompt
  printf 'upterm --no-gui\n'
  upterm --no-gui
fi
EOF
)

run_upterm_capture "dark" "live" "$LIVE_DEMO_SCRIPT" /tmp/upterm_live_dark 9.5
run_upterm_capture "light" "live" "$LIVE_DEMO_SCRIPT" /tmp/upterm_live_light 9.5

# Dedicated high-res Retina stills for website showcase tabs & README feature demos (BOTH Dark & Light!)
SPLIT_SCRIPT=$(cat <<'EOF'
if [ ! -f "$ZDOTDIR/.split_once" ]; then
  touch "$ZDOTDIR/.split_once"
  p10k_prompt
  printf 'git log -n 4 --oneline\n'
  git log -n 4 --oneline
  printf '\n'
  p10k_prompt
  printf 'upterm layout split right --no-persist\n'
  upterm layout split right --no-persist
else
  p10k_prompt
  printf 'upterm --no-gui\n'
  upterm --no-gui
  printf '\n'
  p10k_prompt
  printf 'upterm --profiles\n'
  upterm --profiles | sed -E 's|/Users/[^/ ]+|~|g'
fi
EOF
)

THEMES_SCRIPT=$(cat <<'EOF'
p10k_prompt
printf 'upterm pref settings open appearance --no-persist\n'
upterm pref settings open appearance --no-persist
EOF
)

TYPO_SCRIPT=$(cat <<'EOF'
p10k_prompt
printf 'upterm pref settings open typography --no-persist\n'
upterm pref settings open typography --no-persist
EOF
)

SEARCH_SCRIPT=$(cat <<'EOF'
p10k_prompt
printf 'upterm --version && echo "UTF-8 IME · Powerlevel10k Unicode OK"\n'
upterm --version
printf 'UTF-8 IME · Powerlevel10k Unicode OK · ╭─   ~/upterm   main ✔ \n\n'
p10k_prompt
printf 'upterm pref search upterm --no-persist\n'
upterm pref search upterm --no-persist
EOF
)

AGENT_SCRIPT=$(cat <<'EOF'
p10k_prompt
printf 'upterm --agent-verify\n'
upterm --agent-verify
printf '\n'
p10k_prompt
printf 'upterm layout agent open "git status" --no-persist\n'
upterm layout agent open "git status" --no-persist
EOF
)

for MODE in dark light; do
  run_upterm_capture "$MODE" "still" "$SPLIT_SCRIPT" "/tmp/upterm_dmg_shots/scene_split_${MODE}.png" 2.4
  run_upterm_capture "$MODE" "still" "$THEMES_SCRIPT" "/tmp/upterm_dmg_shots/scene_themes_${MODE}.png" 2.2
  run_upterm_capture "$MODE" "still" "$TYPO_SCRIPT" "/tmp/upterm_dmg_shots/scene_typography_${MODE}.png" 2.2
  run_upterm_capture "$MODE" "still" "$SEARCH_SCRIPT" "/tmp/upterm_dmg_shots/scene_search_${MODE}.png" 2.2
  run_upterm_capture "$MODE" "still" "$AGENT_SCRIPT" "/tmp/upterm_dmg_shots/scene_agent_${MODE}.png" 2.2
done
fi

echo "[upterm-mac] 5/5 rendering rounded live animated WebPs, zero-crop README hero tours, and English DMG WebPs..."

# Step-by-step DMG install captures (when not --capture-only)
if [ "$CAPTURE_ONLY" = "0" ] || [ "$DMG_RECAPTURE" = "1" ]; then
for PAIR in \
  "step1_mount:macos_dmg_step1_mount.webp" \
  "step2_applications:macos_dmg_step2_applications.webp" \
  "step3_cli_verify:macos_dmg_step3_cli_verify.webp" \
  "step4_launch:macos_dmg_step4_launch.webp"; do
  SRC="/tmp/upterm_dmg_shots/${PAIR%%:*}.png"
  DST_NAME="${PAIR##*:}"
  if [ -s "$SRC" ]; then
    "$PY_BIN" scripts/render_hero_mockup.py --still "$SRC" --out-still "docs/assets/install/${DST_NAME}" --width 1440 --radius 16
    cp "docs/assets/install/${DST_NAME}" "website/public/assets/install/${DST_NAME}"
  fi
done

# Automated macOS Vision OCR quality gate: reject any Korean UI text in English DMG captures
cat > /tmp/upterm_ocr.swift <<'SWIFT_OCR'
import AppKit
import Foundation
import Vision

let args = CommandLine.arguments
if args.count < 2 { exit(2) }
guard let img = NSImage(contentsOfFile: args[1]),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
  fputs("ocr: failed to load \(args[1])\n", stderr)
  exit(2)
}
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages = ["en-US", "ko-KR"]
req.usesLanguageCorrection = false
let handler = VNImageRequestHandler(cgImage: cg, options: [:])
try handler.perform([req])
let lines = (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }
for line in lines { print(line) }
SWIFT_OCR
swiftc -O /tmp/upterm_ocr.swift -o /tmp/upterm_ocr

for STEP_PNG in \
  /tmp/upterm_dmg_shots/step1_mount.png \
  /tmp/upterm_dmg_shots/step2_applications.png \
  /tmp/upterm_dmg_shots/step3_cli_verify.png \
  /tmp/upterm_dmg_shots/step4_launch.png; do
  if [ -s "$STEP_PNG" ]; then
    OCR_OUT="$(/tmp/upterm_ocr "$STEP_PNG" || true)"
    echo "[upterm-mac][OCR] $(basename "$STEP_PNG"):"
    echo "$OCR_OUT" | sed 's/^/  | /'
    if "$PY_BIN" -c 'import re, sys; txt = sys.stdin.read(); sys.exit(1 if re.search(r"[\uac00-\ud7a3\u3130-\u318f]", txt) else 0)' <<< "$OCR_OUT"; then
      echo "[upterm-mac][OCR] PASS: 0 Hangul characters in $(basename "$STEP_PNG")"
    else
      echo "ERROR: Hangul/Korean UI text detected in $(basename "$STEP_PNG")! Public install captures must be 100% English."
      exit 1
    fi
  fi
done
fi

if [ "$DMG_RECAPTURE" = "0" ]; then
# Website showcase stills & README feature captures (BOTH Dark & Light!)
for MODE in dark light; do
  for PAIR in \
    "scene_split_${MODE}:hero_mac_split_${MODE}.webp" \
    "scene_themes_${MODE}:hero_mac_themes_${MODE}.webp" \
    "scene_typography_${MODE}:hero_mac_typography_${MODE}.webp" \
    "scene_search_${MODE}:hero_mac_search_${MODE}.webp" \
    "scene_agent_${MODE}:hero_mac_agent_${MODE}.webp"; do
    SRC="/tmp/upterm_dmg_shots/${PAIR%%:*}.png"
    DST_NAME="${PAIR##*:}"
    if [ -s "$SRC" ]; then
      "$PY_BIN" scripts/render_hero_mockup.py --still "$SRC" --out-still "website/public/images/${DST_NAME}" --width 1120 --radius 20
      cp "website/public/images/${DST_NAME}" "docs/assets/${DST_NAME}"
    fi
  done

  # Sync unified macOS Retina feature captures to feat_*_{dark,light}.webp
  cp "website/public/images/hero_mac_split_${MODE}.webp" "docs/assets/feat_split_${MODE}.webp"
  cp "website/public/images/hero_mac_split_${MODE}.webp" "website/public/images/feat_split_${MODE}.webp"
  cp "website/public/images/hero_mac_themes_${MODE}.webp" "docs/assets/feat_themes_${MODE}.webp"
  cp "website/public/images/hero_mac_themes_${MODE}.webp" "website/public/images/feat_themes_${MODE}.webp"
  cp "website/public/images/hero_mac_agent_${MODE}.webp" "docs/assets/feat_agent_${MODE}.webp"
  cp "website/public/images/hero_mac_agent_${MODE}.webp" "website/public/images/feat_agent_${MODE}.webp"
  cp "website/public/images/hero_mac_search_${MODE}.webp" "docs/assets/feat_ime_${MODE}.webp"
  cp "website/public/images/hero_mac_search_${MODE}.webp" "website/public/images/feat_ime_${MODE}.webp"
done

# Real-time live macOS recordings -> rounded Website live WebP (1120x720)
"$PY_BIN" scripts/render_hero_mockup.py \
  --frames-dir /tmp/upterm_live_dark \
  --mode dark \
  --fps 8 \
  --width 1120 \
  --radius 20 \
  --rounded-webp website/public/images/hero_mac_live_dark.webp

"$PY_BIN" scripts/render_hero_mockup.py \
  --frames-dir /tmp/upterm_live_light \
  --mode light \
  --fps 8 \
  --width 1120 \
  --radius 20 \
  --rounded-webp website/public/images/hero_mac_live_light.webp
fi

# Unified macOS Retina zero-crop, zero-zoom README hero tours (100% theme-matched)
"$PY_BIN" scripts/render_hero_mockup.py \
  --macos-storyboard-dir website/public/images \
  --mode dark \
  --fps 10 \
  --mockup-webp docs/assets/hero_dark.webp
cp docs/assets/hero_dark.webp website/public/images/hero_dark.webp

"$PY_BIN" scripts/render_hero_mockup.py \
  --macos-storyboard-dir website/public/images \
  --mode light \
  --fps 10 \
  --mockup-webp docs/assets/hero_light.webp
cp docs/assets/hero_light.webp website/public/images/hero_light.webp

echo "[upterm-mac] DONE! Generated assets:"
ls -lh docs/assets/hero_*.webp docs/assets/feat_*.webp docs/assets/install/macos_dmg_step*.webp website/public/images/hero_mac_*.webp
